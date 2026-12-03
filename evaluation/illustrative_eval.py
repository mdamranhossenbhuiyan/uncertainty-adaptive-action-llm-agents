#!/usr/bin/env python3
"""Illustrative evaluation on logged agent runs (Section 6.3 of the survey and the section
"Illustrative Evaluation: Full Results" of its supplement).

Reads the public dataset `changdae/tau2-uq-artifacts` (556 logged tau2-bench runs with
token log-probabilities, MIT licence) at a pinned revision and reproduces every number,
table row and figure of the illustrative evaluation. No model is called and no code from
the dataset is executed: the script reads JSON and JSONL files only.

    python illustrative_eval.py fetch    --data DATA                  # download the pinned revision (needs huggingface_hub)
    python illustrative_eval.py manifest --data DATA --out OUT        # size and SHA-256 of every data file read
    python illustrative_eval.py extract  --data DATA --out OUT        # raw files -> runs.csv, prefix.csv, extraction_report.json
    python illustrative_eval.py analyze  --out OUT                    # runs.csv   -> results.json and the CSV tables
    python illustrative_eval.py figures  --out OUT --fig FIGDIR       # results    -> eval_*.pdf
    python illustrative_eval.py check    --out OUT                    # numbers stated in the article = results
    python illustrative_eval.py all      --data DATA --out OUT --fig FIGDIR   # manifest, extract, analyze, figures, check
    python illustrative_eval.py compare  --out OUT --ref results      # a rerun in OUT against the stored result files

DATA is a folder that holds `trajectories/*.json` and `logprobs/<config>/*.jsonl` exactly
as they are laid out in the dataset; it can also be given in the environment variable
TAU2_UQ_DATA. OUT defaults to the folder `results` beside this script and FIGDIR to the
folder `figures` beside it. Needs numpy; matplotlib only for `figures`; huggingface_hub
only for `fetch`.
"""
import argparse
import csv
import json
import os
import re
import sys
from collections import OrderedDict
from concurrent.futures import ProcessPoolExecutor

import numpy as np

CFGS = OrderedDict([("gpt41_kimik25", "GPT-4.1"), ("Kimi-K2.5", "Kimi-K2.5")])
DOMAINS = ["airline", "retail", "telecom"]
DATASET = "changdae/tau2-uq-artifacts"
REVISION = "824d9ec3b53067cb65153fed7c6bbc3815f7e2bb"   # pinned revision of the dataset

# Tools that change the database (state-changing calls), by domain. All other tools the
# agents called in these logs read data, calculate, or hand the conversation to a human.
WRITE = {
    "airline": {"book_reservation", "cancel_reservation", "send_certificate",
                "update_reservation_baggages", "update_reservation_flights",
                "update_reservation_passengers"},
    "retail": {"cancel_pending_order", "exchange_delivered_order_items",
               "modify_pending_order_address", "modify_pending_order_items",
               "modify_pending_order_payment", "modify_user_address",
               "return_delivered_order_items"},
    "telecom": {"suspend_line", "resume_line", "send_payment_request",
                "enable_roaming", "disable_roaming", "refuel_data"},
}

# Markers in the token stream of Kimi-K2.5 (reasoning, then text, then tool calls).
T_THINK_END = "</think>"
T_CALL = "<|tool_call_begin|>"
T_ARGS = "<|tool_call_argument_begin|>"
T_END = "<|tool_call_end|>"

# Rule for a run that the simulated customer ends in the message that confirms the action
# (text only, uses no outcome label): the last message is from the customer, contains the
# stop token and an affirmative word, and the agent message before it is plain text (no
# tool call) that asks for confirmation.
ASK = re.compile(r"confirm|\(yes/no\)|yes or no|proceed|go ahead|shall i|would you like me to", re.I)
AFF = re.compile(r"\b(yes|yep|yeah|confirm|confirmed|proceed|go ahead|please do|correct)\b", re.I)


def ended_at_confirmation(msgs):
    if len(msgs) < 2:
        return False
    last, prev = msgs[-1], msgs[-2]
    if last.get("role") != "user" or "###STOP###" not in (last.get("content") or ""):
        return False
    if prev.get("role") != "assistant" or prev.get("tool_calls"):
        return False
    return bool(ASK.search(prev.get("content") or "")) and bool(AFF.search(last.get("content") or ""))


def matches(gold, call):
    """Does a logged call equal an expected action of the task (same rule as the benchmark's
    action check: same name, and equal values for the compared arguments)?"""
    if gold["name"] != call["name"]:
        return False
    ca = gold.get("compare_args")
    keys = list(call["arguments"].keys()) if ca is None else ca
    if len(keys) == 0:
        return True
    a = {k: v for k, v in call["arguments"].items() if k in keys}
    g = {k: v for k, v in gold["arguments"].items() if k in keys}
    return a == g


# --------------------------------------------------------------------------------------
# Stage 1: extraction (raw files -> one row per run)
# --------------------------------------------------------------------------------------
def _seg(rows):
    """Summary of a list of token records (nll = -log p of the chosen token)."""
    if not rows:
        return {"n": 0, "nll": 0.0, "max": 0.0, "ent": 0.0}
    nll = [-r[1] for r in rows]
    return {"n": len(rows), "nll": float(sum(nll)), "max": float(max(nll)),
            "ent": float(sum(r[2] for r in rows))}


def _parse_generation(rows):
    """Split the tokens of one generation into reasoning, text and tool-call segments.
    rows: list of (token, chosen_logprob, topk_entropy)."""
    text, spans, pos = "", [], 0
    for r in rows:
        spans.append(pos)
        pos += len(r[0])
        text += r[0]

    def toks(a, b):  # tokens that start inside [a, b)
        return [r for r, s in zip(rows, spans) if a <= s < b]

    out = {"all": _seg(rows)}
    think_end = text.find(T_THINK_END)
    body = 0
    if think_end >= 0:
        out["reasoning"] = _seg(toks(0, think_end))
        body = think_end + len(T_THINK_END)
    calls, cursor = [], body
    first_call = text.find(T_CALL, body)
    while True:
        c = text.find(T_CALL, cursor)
        if c < 0:
            break
        a = text.find(T_ARGS, c)
        e = text.find(T_END, c)
        if a < 0 or e < 0 or a > e:
            break
        calls.append({"name_txt": text[c + len(T_CALL):a],
                      "name": _seg(toks(c + len(T_CALL), a)),
                      "args": _seg(toks(a + len(T_ARGS), e))})
        cursor = e + len(T_END)
    out["text"] = _seg(toks(body, first_call if first_call >= 0 else len(text)))
    out["calls"] = calls
    return out


def _uq(m):
    u = (m.get("raw_data") or {}).get("uq_logprobs")
    if isinstance(u, dict) and u.get("enabled") and (u.get("num_tokens") or 0) > 0:
        return u
    return None


def _one_run(job):
    """Align the token file of one run with its messages and compute the run's features."""
    cfg, dom, sim, gold_all, lp_dir = job
    msgs = sim["messages"]
    agent = CFGS[cfg]
    rep = {"aligned": False, "why": ""}
    # --- token groups, in file order, one per LLM call (README of the dataset, note 2)
    base = None
    for m in msgs:
        u = _uq(m)
        if u and u.get("path"):
            base = u["path"].split("/")[-1]
            break
    groups = None
    fn = os.path.join(lp_dir, cfg, base) if base else None
    if fn and os.path.exists(fn):
        groups = OrderedDict()
        with open(fn, encoding="utf-8") as fh:
            for line in fh:
                r = json.loads(line)
                key = (r["role"], r["message_timestamp"])
                groups.setdefault(key, []).append((r["token"], r["chosen_logprob"], r.get("topk_entropy") or 0.0))
        start = sim.get("start_time") or ""
        groups = [(k[0], v) for k, v in groups.items() if k[1] >= start]
    else:
        rep["why"] = "token file missing"
    carry = [(i, m["role"], _uq(m)["num_tokens"]) for i, m in enumerate(msgs)
             if m["role"] in ("assistant", "user") and _uq(m)]
    gens, user_n, user_nll = {}, 0, 0.0
    if groups is not None:
        if len(groups) != len(carry):
            rep["why"] = "number of generations differs (%d in the token file, %d in the run)" % (len(groups), len(carry))
        elif not all(g[0] == c[1] and len(g[1]) == c[2] for g, c in zip(groups, carry)):
            rep["why"] = "role or token count of a generation differs"
        else:
            rep["aligned"] = True
            for (role, rows), (i, _, _) in zip(groups, carry):
                if role == "assistant":
                    gens[i] = _parse_generation(rows)
                else:
                    user_n += len(rows)
                    user_nll += -sum(r[1] for r in rows)

    # --- counts that need no probabilities
    as_idx = [i for i, m in enumerate(msgs) if m["role"] == "assistant"]
    tool_err = {m["id"]: bool(m.get("error")) for m in msgs if m["role"] == "tool"}
    agent_calls = [(i, k, tc) for i in as_idx for k, tc in enumerate(msgs[i].get("tool_calls") or [])
                   if tc.get("requestor", "assistant") == "assistant"]
    gold = [a for a in gold_all if a.get("requestor", "assistant") == "assistant" and a["name"] in WRITE[dom]]
    uqs = (sim.get("uq_summary") or {})
    row = OrderedDict()
    row["agent"], row["domain"], row["task_id"], row["sim_id"] = agent, dom, str(sim["task_id"]), sim["id"]
    row["success"] = int(float(sim["reward_info"]["reward"]) >= 1.0)
    row["ended_at_confirmation"] = int(ended_at_confirmation(msgs))
    row["termination"] = sim.get("termination_reason")
    row["aligned"] = int(rep["aligned"])
    row["n_messages"] = len(msgs)
    row["n_turns"] = len(as_idx)
    row["n_tokens"] = sum((msgs[i].get("usage") or {}).get("completion_tokens") or 0 for i in as_idx)
    row["n_tool_calls"] = len(agent_calls)
    row["n_tool_errors"] = sum(1 for _, _, tc in agent_calls if tool_err.get(tc["id"], False))
    row["n_write_calls"] = sum(1 for _, _, tc in agent_calls if tc["name"] in WRITE[dom])
    row["n_toolcall_msgs"] = sum(1 for i in as_idx if msgs[i].get("tool_calls"))
    row["n_toolcall_msgs_with_probs"] = sum(1 for i in as_idx if msgs[i].get("tool_calls") and _uq(msgs[i]))
    row["n_gens_with_probs"] = len(gens)
    # turns without probabilities: those that only call a tool, and the opening message of the
    # benchmark (fixed text, not generated: no probabilities and no generated tokens)
    row["n_toolcall_msgs_without_probs"] = sum(1 for i in as_idx if msgs[i].get("tool_calls") and not _uq(msgs[i]))
    row["n_text_msgs_without_probs"] = sum(1 for i in as_idx if not msgs[i].get("tool_calls") and not _uq(msgs[i]))
    row["n_toolcall_only_msgs"] = sum(1 for i in as_idx if msgs[i].get("tool_calls") and not (msgs[i].get("content") or "").strip())
    first = msgs[as_idx[0]]
    row["first_turn_fixed"] = int(not _uq(first) and not first.get("tool_calls")
                                  and not (first.get("usage") or {}).get("completion_tokens"))
    row["last_turn_has_probs"] = int(bool(_uq(msgs[as_idx[-1]])))
    row["last_turn_has_toolcall"] = int(bool(msgs[as_idx[-1]].get("tool_calls")))

    # --- likelihood scores of the run (tokens that carry probabilities)
    order = sorted(gens)
    A = [gens[i]["all"] for i in order]
    N = sum(a["n"] for a in A)
    S = sum(a["nll"] for a in A)
    row["n_prob_tokens"] = N
    row["sum_nll"] = S if N else ""
    row["mean_nll"] = S / N if N else ""
    row["max_step_nll"] = max(a["nll"] / a["n"] for a in A) if A else ""
    row["last_step_nll"] = (A[-1]["nll"] / A[-1]["n"]) if A else ""
    row["mean_step_nll"] = (sum(a["nll"] / a["n"] for a in A) / len(A)) if A else ""
    row["max_token_nll"] = max(a["max"] for a in A) if A else ""
    row["mean_entropy"] = (sum(a["ent"] for a in A) / N) if N else ""
    for seg in ("reasoning", "text"):
        n = sum(gens[i].get(seg, {"n": 0})["n"] for i in order)
        s = sum(gens[i].get(seg, {"nll": 0.0})["nll"] for i in order)
        row["%s_n" % seg] = n
        row["%s_sum_nll" % seg] = s if n else ""
        row["%s_mean_nll" % seg] = s / n if n else ""
    cn = sum(c[p]["n"] for i in order for c in gens[i]["calls"] for p in ("name", "args"))
    cs = sum(c[p]["nll"] for i in order for c in gens[i]["calls"] for p in ("name", "args"))
    cm = [c[p]["max"] for i in order for c in gens[i]["calls"] for p in ("name", "args") if c[p]["n"]]
    row["action_n"] = cn
    row["action_sum_nll"] = cs if cn else ""
    row["action_mean_nll"] = cs / cn if cn else ""
    row["action_max_token_nll"] = max(cm) if cm else ""
    # the simulated customer's own tokens (a control: not a signal of the agent)
    row["user_n"] = user_n
    row["user_sum_nll"] = user_nll if user_n else ""
    row["user_mean_nll"] = user_nll / user_n if user_n else ""
    # summaries shipped with the dataset, kept for cross-checks
    for who in ("assistant", "user"):
        u = uqs.get(who) or {}
        for k in ("total_tokens", "trajectory_nll", "avg_token_nll", "mean_topk_entropy", "min_chosen_prob"):
            row["shipped_%s_%s" % (who, k)] = u.get(k, "")

    # --- the first state-changing call of the agent (what the agent holds before sending it)
    pre = None
    cum_tok = cum_nll = cum_n = 0.0
    for t, i in enumerate(as_idx):
        m = msgs[i]
        cum_tok += (m.get("usage") or {}).get("completion_tokens") or 0
        g = gens.get(i)
        if g:
            cum_nll += g["all"]["nll"]
            cum_n += g["all"]["n"]
        hit = [(k, tc) for k, tc in enumerate(m.get("tool_calls") or [])
               if tc.get("requestor", "assistant") == "assistant" and tc["name"] in WRITE[dom]]
        if not hit:
            continue
        k, tc = hit[0]
        pre = OrderedDict()
        pre["agent"], pre["domain"], pre["task_id"], pre["sim_id"] = agent, dom, str(sim["task_id"]), sim["id"]
        pre["success"] = row["success"]
        pre["ended_at_confirmation"] = row["ended_at_confirmation"]
        pre["call_name"] = tc["name"]
        pre["call_in_expected_actions"] = int(any(matches(a, tc) for a in gold))
        pre["call_returned_error"] = int(tool_err.get(tc["id"], False))
        pre["msg_index"] = i
        pre["frac_of_messages"] = i / len(msgs)
        pre["turns_so_far"] = t + 1
        pre["tokens_so_far"] = cum_tok
        pre["prefix_sum_nll"] = cum_nll
        pre["prefix_prob_tokens"] = cum_n
        pre["prefix_mean_nll"] = cum_nll / cum_n if cum_n else ""
        pre["step_mean_nll"] = pre["step_reasoning_mean_nll"] = ""
        pre["call_arg_sum_nll"] = pre["call_arg_mean_nll"] = pre["call_arg_max_nll"] = pre["call_arg_n"] = ""
        if g:
            pre["step_mean_nll"] = g["all"]["nll"] / g["all"]["n"]
            if g.get("reasoning", {}).get("n"):
                pre["step_reasoning_mean_nll"] = g["reasoning"]["nll"] / g["reasoning"]["n"]
            if k < len(g["calls"]) and tc["name"] in g["calls"][k]["name_txt"] and g["calls"][k]["args"]["n"]:
                a = g["calls"][k]["args"]
                pre["call_arg_sum_nll"], pre["call_arg_mean_nll"] = a["nll"], a["nll"] / a["n"]
                pre["call_arg_max_nll"], pre["call_arg_n"] = a["max"], a["n"]
        break
    rep.update({"agent": agent, "domain": dom, "sim_id": sim["id"]})
    return row, pre, rep


def stage_extract(data, out, workers):
    jobs = []
    lp_dir = os.path.join(data, "logprobs")
    for cfg in CFGS:
        for dom in DOMAINS:
            d = json.load(open(os.path.join(data, "trajectories", "%s_%s.json" % (cfg, dom)), encoding="utf-8"))
            tasks = {str(t["id"]): t for t in d["tasks"]}
            for sim in d["simulations"]:
                crit = tasks[str(sim["task_id"])].get("evaluation_criteria") or {}
                jobs.append((cfg, dom, sim, crit.get("actions") or [], lp_dir))
    with ProcessPoolExecutor(max_workers=workers) as ex:
        res = list(ex.map(_one_run, jobs, chunksize=4))
    rows = [r[0] for r in res]
    pres = [r[1] for r in res if r[1] is not None]
    reps = [r[2] for r in res]
    os.makedirs(out, exist_ok=True)
    for name, rr in (("runs.csv", rows), ("prefix.csv", pres)):
        with open(os.path.join(out, name), "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rr[0].keys()))
            w.writeheader()
            w.writerows(rr)
    report = {"dataset": DATASET, "runs": len(rows),
              "aligned_runs": sum(r["aligned"] for r in reps),
              "not_aligned": [r for r in reps if not r["aligned"]]}
    cov = OrderedDict()
    for cfg, agent in CFGS.items():
        for dom in DOMAINS:
            rs = [r for r in rows if r["agent"] == agent and r["domain"] == dom]
            cov["%s/%s" % (agent, dom)] = {
                "runs": len(rs), "failed": sum(1 - r["success"] for r in rs),
                "agent_messages": sum(r["n_turns"] for r in rs),
                "agent_messages_with_probabilities": sum(r["n_gens_with_probs"] for r in rs),
                "toolcall_messages": sum(r["n_toolcall_msgs"] for r in rs),
                "toolcall_messages_with_probabilities": sum(r["n_toolcall_msgs_with_probs"] for r in rs),
                "action_tokens_with_probabilities": sum(r["action_n"] for r in rs),
                "generated_tokens": sum(r["n_tokens"] for r in rs),
                "tokens_with_probabilities": sum(r["n_prob_tokens"] for r in rs),
            }
    report["coverage"] = cov
    json.dump(report, open(os.path.join(out, "extraction_report.json"), "w"), indent=1)
    print("extract: %d runs, %d aligned with their token file; %d runs have a state-changing call"
          % (len(rows), report["aligned_runs"], len(pres)))
    for c, v in cov.items():
        print("  %-18s %s" % (c, v))



# --------------------------------------------------------------------------------------
# Stage 2: metrics
# --------------------------------------------------------------------------------------
# key in runs.csv, short name, class shown in legends, agents whose logs carry it
SCORES = [
    ("sum_nll", "Sum-NLL", "logit", "both"),
    ("mean_nll", "Mean-NLL", "logit", "both"),
    ("max_step_nll", "Max-step-NLL", "logit", "both"),
    ("last_step_nll", "Last-step-NLL", "logit", "both"),
    ("max_token_nll", "Max-token-NLL", "logit", "both"),
    ("mean_entropy", "Mean-entropy", "logit", "both"),
    ("action_sum_nll", "Action-NLL", "logit", "Kimi-K2.5"),
    ("action_mean_nll", "Action-Mean-NLL", "logit", "Kimi-K2.5"),
    ("reasoning_sum_nll", "Reasoning-NLL", "logit", "Kimi-K2.5"),
    ("reasoning_mean_nll", "Reasoning-Mean-NLL", "logit", "Kimi-K2.5"),
    ("text_sum_nll", "Text-NLL", "logit", "both"),
    ("text_mean_nll", "Text-Mean-NLL", "logit", "both"),
    ("n_turns", "Turns", "count", "both"),
    ("n_tokens", "Tokens", "count", "both"),
    # GPT-4.1 only: the tokens that carry a probability (for Kimi-K2.5 this equals Tokens)
    ("n_prob_tokens", "Tokens-with-probability", "count", "GPT-4.1"),
    ("n_tool_calls", "Tool-calls", "count", "both"),
    ("n_tool_errors", "Tool-errors", "count", "both"),
    ("user_sum_nll", "Customer-NLL", "control", "both"),
    ("user_mean_nll", "Customer-Mean-NLL", "control", "both"),
    ("other_agent_failed", "Other-agent-failed", "control", "both"),
    ("cell_failure_rate", "Domain-only", "control", "both"),
]
AVAIL = {k: a for k, _, _, a in SCORES}
SCORE_NAME = {k: n for k, n, _, _ in SCORES}
SCORE_CLASS = {k: c for k, _, c, _ in SCORES}
SETTINGS = OrderedDict([("all", "all runs"), ("clean", "runs ended at the confirmation removed")])
CELLS = ["%s/%s" % (a, d) for a in CFGS.values() for d in DOMAINS]
PAIRS = [("sum_nll", "n_tokens"), ("sum_nll", "n_turns"), ("mean_nll", "n_turns"), ("sum_nll", "mean_nll"),
         ("n_tokens", "n_turns"), ("action_sum_nll", "n_turns"), ("reasoning_sum_nll", "n_turns"),
         ("max_step_nll", "n_tokens"), ("sum_nll", "n_prob_tokens"), ("n_prob_tokens", "n_tokens")]


# Figures drawn as a ROC panel and an accuracy-rejection panel: file name, setting, group,
# scores, and the numbered marks (number, panel, score, position) that the text discusses.
FIGURES = [
    ("eval_main", "all", "GPT-4.1, pooled",
     ["sum_nll", "mean_nll", "max_step_nll", "last_step_nll", "n_turns", "n_tokens"],
     [(1, "roc", "n_tokens", 0.30), (2, "arc", "n_tokens", 0.50), (3, "arc", "mean_nll", 0.50)]),
    ("eval_supp_kimi", "all", "Kimi-K2.5, pooled",
     ["sum_nll", "mean_nll", "max_step_nll", "last_step_nll", "mean_entropy", "action_sum_nll", "reasoning_sum_nll",
      "n_turns", "n_tokens", "user_sum_nll", "cell_failure_rate"], []),
    ("eval_supp_gpt_clean", "clean", "GPT-4.1, pooled",
     ["sum_nll", "mean_nll", "max_step_nll", "last_step_nll", "mean_entropy", "n_turns", "n_tokens", "user_sum_nll"], []),
]


def auroc(u, fail):
    """Probability that a failed run has a larger score than a successful run; ties count half."""
    u = np.asarray(u, float)
    fail = np.asarray(fail, bool)
    n1 = int(fail.sum())
    n0 = len(fail) - n1
    if n1 == 0 or n0 == 0:
        return float("nan")
    _, inv, cnt = np.unique(u, return_inverse=True, return_counts=True)
    cum = np.cumsum(cnt)
    rank = (cum - (cnt - 1) / 2.0)[inv]
    return float((rank[fail].sum() - n1 * (n1 + 1) / 2.0) / (n1 * n0))


def arc(u, success):
    """Accuracy-rejection curve. Runs are kept from the most confident (smallest score) on.
    Returns the rejection rates and the success rate of the runs kept; within a group of
    tied scores the expected value under a random order is used."""
    u = np.asarray(u, float)
    success = np.asarray(success, float)
    n = len(u)
    _, inv, cnt = np.unique(u, return_inverse=True, return_counts=True)
    s_per = np.bincount(inv, weights=success, minlength=len(cnt))
    cum_n, cum_s = np.cumsum(cnt), np.cumsum(s_per)
    prev_n, prev_s = cum_n - cnt, cum_s - s_per
    k = np.arange(1, n + 1)
    g = np.searchsorted(cum_n, k)
    acc = (prev_s[g] + (k - prev_n[g]) * (s_per[g] / cnt[g])) / k
    return 1.0 - k / n, acc


def auarc(u, success):
    """Area under the accuracy-rejection curve: mean success rate of the runs kept, over all
    numbers of runs kept from 1 to n. A random score gives the success rate of the group."""
    if len(u) == 0:
        return float("nan")
    return float(arc(u, success)[1].mean())


def roc(u, fail):
    """ROC points: a run is flagged when its score exceeds a threshold. x = share of successful
    runs flagged, y = share of failed runs flagged."""
    u = np.asarray(u, float)
    fail = np.asarray(fail, bool)
    vals = np.unique(u)[::-1]
    n1, n0 = fail.sum(), (~fail).sum()
    x, y = [0.0], [0.0]
    for v in vals:
        flagged = u >= v
        y.append(float((flagged & fail).sum() / n1))
        x.append(float((flagged & ~fail).sum() / n0))
    return x, y


def spearman(a, b):
    def rk(v):
        _, inv, cnt = np.unique(v, return_inverse=True, return_counts=True)
        cum = np.cumsum(cnt)
        return (cum - (cnt - 1) / 2.0)[inv]
    a, b = np.asarray(a, float), np.asarray(b, float)
    ok = ~(np.isnan(a) | np.isnan(b))
    if ok.sum() < 3:
        return float("nan")
    ra, rb = rk(a[ok]), rk(b[ok])
    return float(np.corrcoef(ra, rb)[0, 1])


def _pct(v):
    v = np.asarray(v, float)
    v = v[~np.isnan(v)]
    if len(v) == 0:
        return [float("nan"), float("nan")]
    return [float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))]


def load_runs(out):
    rows = list(csv.DictReader(open(os.path.join(out, "runs.csv"), encoding="utf-8")))
    num = lambda x: float(x) if x not in ("", None) else float("nan")
    R = {"agent": np.array([r["agent"] for r in rows]), "domain": np.array([r["domain"] for r in rows]),
         "task_id": np.array([r["task_id"] for r in rows]), "sim_id": np.array([r["sim_id"] for r in rows])}
    R["cell"] = np.array(["%s/%s" % (a, d) for a, d in zip(R["agent"], R["domain"])])
    for k in rows[0]:
        if k not in R and k != "termination":
            R[k] = np.array([num(r[k]) for r in rows])
    R["fail"] = R["success"] == 0
    R["cut"] = R["ended_at_confirmation"] == 1
    # controls that use no signal of the run itself
    out_by = {(a, d, t): f for a, d, t, f in zip(R["agent"], R["domain"], R["task_id"], R["fail"])}
    other = {"GPT-4.1": "Kimi-K2.5", "Kimi-K2.5": "GPT-4.1"}
    R["other_agent_failed"] = np.array([float(out_by[(other[a], d, t)]) if (other[a], d, t) in out_by else float("nan")
                                        for a, d, t in zip(R["agent"], R["domain"], R["task_id"])])
    return R


def _groups():
    g = OrderedDict()
    g["all agents and domains"] = CELLS
    for a in CFGS.values():
        g["%s, pooled" % a] = [c for c in CELLS if c.startswith(a + "/")]
    for c in CELLS:
        g[c] = [c]
    return g


def stage_analyze(out, B, seed):
    R = load_runs(out)
    n_all = len(R["fail"])
    rng = np.random.default_rng(seed)
    groups = _groups()
    res = OrderedDict()
    res["meta"] = {"dataset": DATASET, "runs": int(n_all), "bootstrap_resamples": B, "seed": seed,
                   "python": sys.version.split()[0], "numpy": np.__version__,
                   "interval": "percentile 2.5 to 97.5 over resamples of runs, drawn within each agent-domain cell",
                   "auroc": "P(score of a failed run > score of a successful run), ties count half",
                   "auarc": "mean success rate of the runs kept, most confident first, over 1..n runs kept",
                   "score_names": SCORE_NAME, "score_classes": SCORE_CLASS}

    # ---- counts
    counts = OrderedDict()
    for c in CELLS + ["total"]:
        m = np.ones(n_all, bool) if c == "total" else R["cell"] == c
        counts[c] = {"runs": int(m.sum()), "failed": int((m & R["fail"]).sum()),
                     "failed_ended_at_confirmation": int((m & R["fail"] & R["cut"]).sum()),
                     "successful_ended_at_confirmation": int((m & ~R["fail"] & R["cut"]).sum()),
                     "runs_after_removal": int((m & ~R["cut"]).sum()),
                     "failed_after_removal": int((m & ~R["cut"] & R["fail"]).sum()),
                     "success_rate": float(1 - R["fail"][m].mean()),
                     "success_rate_after_removal": float(1 - R["fail"][m & ~R["cut"]].mean()),
                     "runs_with_state_changing_call": int((m & (R["n_write_calls"] > 0)).sum()),
                     "median_turns": float(np.median(R["n_turns"][m])),
                     "median_tokens": float(np.median(R["n_tokens"][m])),
                     "tokens_generated": int(R["n_tokens"][m].sum()),
                     "tokens_with_probabilities": int(R["n_prob_tokens"][m].sum()),
                     "toolcall_messages": int(R["n_toolcall_msgs"][m].sum()),
                     "toolcall_messages_with_probabilities": int(R["n_toolcall_msgs_with_probs"][m].sum()),
                     "action_tokens_with_probabilities": int(R["action_n"][m].sum())}
    res["counts"] = counts
    # the runs ended at the confirmation, against the other failed runs of the same cell
    res["confirmation_ended"] = OrderedDict()
    for c in CELLS:
        m = R["cell"] == c
        cut, other = m & R["cut"], m & ~R["cut"] & R["fail"]
        if cut.sum() == 0:
            continue
        res["confirmation_ended"][c] = {
            "runs": int(cut.sum()), "without_state_changing_call": int((cut & (R["n_write_calls"] == 0)).sum()),
            "median_turns": float(np.median(R["n_turns"][cut])), "median_tokens": float(np.median(R["n_tokens"][cut])),
            "other_failed_runs": int(other.sum()),
            "other_failed_median_turns": float(np.median(R["n_turns"][other])),
            "other_failed_median_tokens": float(np.median(R["n_tokens"][other]))}
    res["counts_by_agent"] = OrderedDict()
    for a in CFGS.values():
        m = R["agent"] == a
        res["counts_by_agent"][a] = {
            "runs": int(m.sum()), "failed": int((m & R["fail"]).sum()),
            "toolcall_messages": int(R["n_toolcall_msgs"][m].sum()),
            "toolcall_messages_with_probabilities": int(R["n_toolcall_msgs_with_probs"][m].sum()),
            "action_tokens_with_probabilities": int(R["action_n"][m].sum()),
            "tokens_generated": int(R["n_tokens"][m].sum()),
            "tokens_with_probabilities": int(R["n_prob_tokens"][m].sum()),
            "share_of_generated_tokens_with_probabilities": float(R["n_prob_tokens"][m].sum() / R["n_tokens"][m].sum()),
            "turns": int(R["n_turns"][m].sum()),
            "fixed_opening_turns": int(R["first_turn_fixed"][m].sum()),
            "generated_turns": int(R["n_turns"][m].sum() - R["first_turn_fixed"][m].sum()),
            "turns_with_probabilities": int(R["n_gens_with_probs"][m].sum()),
            "toolcall_turns_without_probabilities": int(R["n_toolcall_msgs_without_probs"][m].sum()),
            "toolcall_only_turns": int(R["n_toolcall_only_msgs"][m].sum()),
            "text_turns_without_probabilities": int(R["n_text_msgs_without_probs"][m].sum()),
            "runs_whose_last_turn_has_probabilities": int(R["last_turn_has_probs"][m].sum()),
            "runs_whose_last_turn_calls_a_tool": int(R["last_turn_has_toolcall"][m].sum()),
            "share_of_generated_turns_with_probabilities": float(
                R["n_gens_with_probs"][m].sum() / (R["n_turns"][m].sum() - R["first_turn_fixed"][m].sum()))}

    # ---- main metrics with a bootstrap that resamples runs within each cell
    keys = [k for k, _, _, _ in SCORES]
    main = OrderedDict()
    for st in SETTINGS:
        keep = np.ones(n_all, bool) if st == "all" else ~R["cut"]
        # control: the in-sample failure rate of the run's agent-domain cell (knows no run)
        cfr = np.zeros(n_all)
        for c in CELLS:
            m = (R["cell"] == c) & keep
            cfr[R["cell"] == c] = R["fail"][m].mean() if m.any() else float("nan")
        R["cell_failure_rate"] = cfr
        cell_idx = {c: np.where((R["cell"] == c) & keep)[0] for c in CELLS}
        # the same resamples serve the cells, the pooled groups and the macro average
        draws = {c: rng.integers(0, len(ix), size=(B, len(ix))) for c, ix in cell_idx.items()}
        main[st] = OrderedDict()
        boot_store, gain_store = {}, {}
        for gname, cells in groups.items():
            idx = np.concatenate([cell_idx[c] for c in cells])
            fail = R["fail"][idx]
            G = OrderedDict()
            G["n"], G["failed"] = int(len(idx)), int(fail.sum())
            G["success_rate"] = float(1 - fail.mean())
            G["auarc_random"] = G["success_rate"]
            G["auarc_oracle"] = auarc(fail.astype(float), ~fail)
            G["scores"] = OrderedDict()
            bidx = [np.concatenate([cell_idx[c][draws[c][b]] for c in cells]) for b in range(B)]
            for k in keys:
                u = R[k][idx]
                ok = ~np.isnan(u)
                if ok.sum() == 0 or fail[ok].sum() == 0 or (~fail[ok]).sum() == 0:
                    continue
                if len(cells) == 1 and k == "cell_failure_rate":
                    continue
                if AVAIL[k] != "both" and not all(c.startswith(AVAIL[k] + "/") for c in cells):
                    continue
                e = OrderedDict()
                e["n"], e["failed"] = int(ok.sum()), int(fail[ok].sum())
                e["auroc"] = auroc(u[ok], fail[ok])
                e["auarc"] = auarc(u[ok], ~fail[ok])
                ba, bc, bg = np.full(B, np.nan), np.full(B, np.nan), np.full(B, np.nan)
                for b in range(B):
                    j = bidx[b]
                    ub, fb = R[k][j], R["fail"][j]
                    o = ~np.isnan(ub)
                    ba[b] = auroc(ub[o], fb[o])
                    bc[b] = auarc(ub[o], ~fb[o])
                    bg[b] = bc[b] - (1 - fb[o].mean())
                e["auroc_ci"], e["auarc_ci"] = _pct(ba), _pct(bc)
                e["resamples_without_both_classes"] = int(np.isnan(ba).sum())
                e["auarc_minus_random"] = e["auarc"] - float(1 - fail[ok].mean())
                e["auarc_minus_random_ci"] = _pct(bg)
                boot_store[(gname, k)] = ba
                gain_store[(gname, k)] = bg
                G["scores"][k] = e
            G["differences"] = OrderedDict()
            for a, b_ in PAIRS:
                if a in G["scores"] and b_ in G["scores"]:
                    d = boot_store[(gname, a)] - boot_store[(gname, b_)]
                    G["differences"]["%s - %s" % (a, b_)] = {
                        "auroc_difference": G["scores"][a]["auroc"] - G["scores"][b_]["auroc"], "ci": _pct(d)}
            G["spearman"] = OrderedDict()
            for a, b_ in [("sum_nll", "n_tokens"), ("sum_nll", "n_prob_tokens"), ("sum_nll", "n_turns"),
                          ("mean_nll", "n_tokens"), ("mean_nll", "n_turns"), ("n_tokens", "n_turns"),
                          ("action_sum_nll", "n_tool_calls"), ("reasoning_sum_nll", "n_tokens")]:
                G["spearman"]["%s ~ %s" % (a, b_)] = spearman(R[a][idx], R[b_][idx])
            main[st][gname] = G
        # macro average over the six cells, and over the cells with at least ten failed runs
        for label, cells in (("macro, six cells", CELLS),
                             ("macro, cells with at least 10 failed runs",
                              [c for c in CELLS if main[st][c]["failed"] >= 10])):
            M = OrderedDict()
            M["cells"] = cells
            M["scores"] = OrderedDict()
            for k in keys:
                if not all(k in main[st][c]["scores"] for c in cells):
                    have = [c for c in cells if k in main[st][c]["scores"]]
                    if AVAIL[k] == "both" or not have:
                        continue
                    use = have
                else:
                    use = cells
                e = OrderedDict()
                e["cells"] = use
                e["auroc"] = float(np.mean([main[st][c]["scores"][k]["auroc"] for c in use]))
                e["auarc"] = float(np.mean([main[st][c]["scores"][k]["auarc"] for c in use]))
                e["auarc_minus_random"] = float(np.mean([main[st][c]["scores"][k]["auarc_minus_random"] for c in use]))
                bm = np.nanmean(np.vstack([boot_store[(c, k)] for c in use]), axis=0)
                e["auroc_ci"] = _pct(bm)
                e["auarc_minus_random_ci"] = _pct(np.nanmean(np.vstack([gain_store[(c, k)] for c in use]), axis=0))
                boot_store[(label, k)] = bm
                M["scores"][k] = e
            M["differences"] = OrderedDict()
            for a, b_ in PAIRS:
                if a in M["scores"] and b_ in M["scores"] and M["scores"][a]["cells"] == M["scores"][b_]["cells"]:
                    d = boot_store[(label, a)] - boot_store[(label, b_)]
                    M["differences"]["%s - %s" % (a, b_)] = {
                        "auroc_difference": M["scores"][a]["auroc"] - M["scores"][b_]["auroc"], "ci": _pct(d)}
            main[st][label] = M
    res["main"] = main

    # ---- the first state-changing call
    P = list(csv.DictReader(open(os.path.join(out, "prefix.csv"), encoding="utf-8")))
    num = lambda x: float(x) if x not in ("", None) else float("nan")
    pk = ["turns_so_far", "tokens_so_far", "prefix_sum_nll", "prefix_mean_nll", "step_mean_nll",
          "step_reasoning_mean_nll", "call_arg_sum_nll", "call_arg_mean_nll", "call_arg_max_nll", "call_arg_n"]
    Pc = np.array(["%s/%s" % (r["agent"], r["domain"]) for r in P])
    Pf = np.array([r["success"] == "0" for r in P])
    Pcut = np.array([r["ended_at_confirmation"] == "1" for r in P])
    Pwrong = np.array([r["call_in_expected_actions"] == "0" for r in P])
    Pv = {k: np.array([num(r[k]) for r in P]) for k in pk}
    Pv["call_not_expected"] = Pwrong.astype(float)
    prefix = OrderedDict()
    prefix["note"] = ("Scores use only what the agent holds when it has written its first state-changing call and has "
                      "not yet received the result. Targets: the run fails; the call is not among the expected actions "
                      "of the task (airline and retail only, where the final database is compared).")
    prefix["position"] = {c: float(np.mean([num(r["frac_of_messages"]) for r, cc in zip(P, Pc) if cc == c])) for c in CELLS}
    # a correct call can precede a later failure: outcome by the evaluator's label of the call
    # (airline and retail, where the expected actions are compared)
    ar = np.array(["telecom" not in c for c in Pc])
    prefix["outcome_by_label_of_the_call"] = {
        "runs": int(ar.sum()),
        "call_expected": int((ar & ~Pwrong).sum()), "call_expected_and_run_failed": int((ar & ~Pwrong & Pf).sum()),
        "call_not_expected": int((ar & Pwrong).sum()), "call_not_expected_and_run_failed": int((ar & Pwrong & Pf).sum())}
    for st in SETTINGS:
        keep = np.ones(len(P), bool) if st == "all" else ~Pcut
        prefix[st] = OrderedDict()
        for tname, target, cells in (("run fails", Pf, CELLS),
                                     ("call not among the expected actions", Pwrong, [c for c in CELLS if "telecom" not in c])):
            T = OrderedDict()
            cidx = {c: np.where((Pc == c) & keep)[0] for c in cells}
            T["cells"] = {c: {"n": int(len(ix)), "positives": int(target[ix].sum())} for c, ix in cidx.items()}
            use = [c for c in cells if min(target[cidx[c]].sum(), (~target[cidx[c]]).sum()) >= 5]
            T["cells_in_macro"] = use
            T["n_in_macro"] = int(sum(len(cidx[c]) for c in use))
            T["positives_in_macro"] = int(sum(target[cidx[c]].sum() for c in use))
            draws = {c: rng.integers(0, len(cidx[c]), size=(B, len(cidx[c]))) for c in use}
            T["scores"] = OrderedDict()
            for k in pk + (["call_not_expected"] if tname == "run fails" else []):
                has = [c for c in use if (~np.isnan(Pv[k][cidx[c]])).sum() >= 0.9 * len(cidx[c])
                       and "telecom" not in (c if k == "call_not_expected" else "")]
                if not has:
                    continue
                e = OrderedDict()
                e["per_cell"] = OrderedDict()
                bm = []
                for c in has:
                    ix = cidx[c]
                    u, y = Pv[k][ix], target[ix]
                    o = ~np.isnan(u)
                    e["per_cell"][c] = {"auroc": auroc(u[o], y[o]), "n": int(o.sum()), "positives": int(y[o].sum())}
                    bb = np.full(B, np.nan)
                    for b in range(B):
                        j = ix[draws[c][b]]
                        ub, yb = Pv[k][j], target[j]
                        ob = ~np.isnan(ub)
                        bb[b] = auroc(ub[ob], yb[ob])
                    e["per_cell"][c]["ci"] = _pct(bb)
                    bm.append(bb)
                e["macro_auroc"] = float(np.mean([v["auroc"] for v in e["per_cell"].values()]))
                e["macro_ci"] = _pct(np.nanmean(np.vstack(bm), axis=0))
                e["cells"] = has
                T["scores"][k] = e
            prefix[st][tname] = T
    res["first_state_changing_call"] = prefix

    # ---- curves and marked points of the figures
    res["figures"] = OrderedDict()
    for fname, st, gname, keys_f, marks in FIGURES:
        keep = np.ones(n_all, bool) if st == "all" else ~R["cut"]
        cfr = np.zeros(n_all)
        for c in CELLS:
            m = (R["cell"] == c) & keep
            cfr[R["cell"] == c] = R["fail"][m].mean()
        R["cell_failure_rate"] = cfr
        idx = np.where(np.isin(R["cell"], groups[gname]) & keep)[0]
        fail = R["fail"][idx]
        F = OrderedDict()
        F["setting"], F["group"], F["n"], F["failed"] = SETTINGS[st], gname, int(len(idx)), int(fail.sum())
        F["success_rate"] = float(1 - fail.mean())
        F["curves"] = OrderedDict()
        for k in keys_f:
            u = R[k][idx]
            x, y = roc(u, fail)
            rr, acc = arc(u, ~fail)
            e = main[st][gname]["scores"][k]
            F["curves"][k] = {"name": SCORE_NAME[k], "class": SCORE_CLASS[k], "auroc": e["auroc"], "auarc": e["auarc"],
                              "roc_x": x, "roc_y": y, "arc_rejection": [float(v) for v in rr], "arc_success": [float(v) for v in acc]}
        F["marks"] = []
        for num_, panel, k, at in marks:
            c = F["curves"][k]
            if panel == "roc":      # the threshold that flags the share `at` of all runs
                u = R[k][idx]
                thr = np.sort(u)[::-1][int(round(at * len(u))) - 1]
                flagged = u >= thr
                mk = {"x": float((flagged & ~fail).sum() / (~fail).sum()), "y": float((flagged & fail).sum() / fail.sum()),
                      "share_of_runs_flagged": float(flagged.mean()),
                      "failure_rate_among_flagged": float(fail[flagged].mean())}
            else:                   # the success rate of the runs kept at rejection rate `at`
                rr, acc = np.array(c["arc_rejection"]), np.array(c["arc_success"])
                j = int(np.argmin(np.abs(rr - at)))
                mk = {"x": float(rr[j]), "y": float(acc[j]), "runs_kept": int(round((1 - rr[j]) * len(idx)))}
            mk.update({"number": num_, "panel": panel, "score": k, "name": SCORE_NAME[k]})
            F["marks"].append(mk)
        res["figures"][fname] = F

    json.dump(res, open(os.path.join(out, "results.json"), "w"), indent=1)
    print("analyze: wrote results.json")
    return res


# --------------------------------------------------------------------------------------
# Stage 3: figures
# --------------------------------------------------------------------------------------
INK, INK2, MUTED, GRID, AXIS = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7"
GOOD_BG, BAD_BG = "#d5efd5", "#f9d6d5"
# line style of every score: a hue for each likelihood score, neutral ink for counts and controls
STYLE = {
    "sum_nll": ("#2a78d6", "-"), "mean_nll": ("#eb6834", "-"), "max_step_nll": ("#1baf7a", "-"),
    "last_step_nll": ("#eda100", "-"), "mean_entropy": ("#e87ba4", "-"),
    "action_sum_nll": ("#008300", "-"), "reasoning_sum_nll": ("#6250d6", "-"),
    "n_tokens": (INK, (0, (5, 1.6))), "n_turns": (INK2, (0, (2.2, 1.2))),
    "user_sum_nll": (MUTED, (0, (0.9, 1.0))), "cell_failure_rate": (MUTED, (0, (4, 1.2, 0.9, 1.2))),
}
FS = 7.0
ARC_SHOWN = 0.95     # accuracy-rejection curves are drawn up to this rejection rate (the areas use all of it)


def _setup():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({
        "pdf.fonttype": 42, "ps.fonttype": 42, "font.family": "DejaVu Sans", "font.size": FS,
        "axes.labelsize": FS, "xtick.labelsize": FS, "ytick.labelsize": FS, "axes.titlesize": FS,
        "axes.edgecolor": AXIS, "axes.linewidth": 0.6, "axes.labelcolor": INK, "text.color": INK,
        "xtick.color": INK2, "ytick.color": INK2, "xtick.major.width": 0.5, "ytick.major.width": 0.5,
        "xtick.major.size": 2.2, "ytick.major.size": 2.2, "axes.grid": True, "grid.color": GRID,
        "grid.linewidth": 0.4, "axes.axisbelow": True, "axes.spines.top": False, "axes.spines.right": False,
        "figure.dpi": 200, "savefig.pad_inches": 0.01,
    })
    return plt


def _legend(ax, fig, rows, title, y_top, lead=1.3):
    """Legend with one row per score, `value: name (class)`, sorted by value; the best three rows
    are shaded green and the worst three red. Drawn in the (invisible) axes `ax` from its top
    edge fraction `y_top` downward, over the full width of `ax`. Returns the bottom edge.
    A row may carry a fifth element, the text to print instead of `value: name (class)`."""
    from matplotlib.lines import Line2D
    from matplotlib.patches import Rectangle
    rows = sorted(rows, key=lambda r: -r[0])
    rend = fig.canvas.get_renderer()
    box = ax.get_window_extent(rend)
    rh = (FS * lead) * fig.dpi / 72.0 / box.height           # row height, axes fraction
    px = lambda pts: pts * fig.dpi / 72.0 / box.width        # points -> axes fraction (x)
    py = lambda pts: pts * fig.dpi / 72.0 / box.height
    texts = [title] + [r[4] if len(r) > 4 else "%.2f: %s (%s)" % (r[0], r[1], r[2]) for r in rows]
    samp, pad = px(10), px(2.5)
    h = rh * len(texts) + py(3)
    ax.add_patch(Rectangle((0, y_top - h), 1, h, transform=ax.transAxes, facecolor="white", edgecolor=AXIS,
                           linewidth=0.5, zorder=5, clip_on=False))
    for j, t in enumerate(texts):
        yc = y_top - rh * (j + 0.5) - py(1.5)
        if j == 0:
            ax.text(pad, yc, t, fontsize=FS, transform=ax.transAxes, va="center", ha="left", zorder=7, fontweight="bold")
            continue
        r = j - 1
        bg = GOOD_BG if r < 3 else (BAD_BG if r >= len(rows) - 3 else None)
        if bg:
            ax.add_patch(Rectangle((px(0.8), yc - rh / 2), 1 - px(1.6), rh, transform=ax.transAxes,
                                   facecolor=bg, edgecolor="none", zorder=6, clip_on=False))
        col, ls = STYLE[rows[r][3]]
        ax.add_line(Line2D([pad, pad + samp], [yc, yc], transform=ax.transAxes, color=col, linestyle=ls,
                           linewidth=1.3, zorder=7, clip_on=False))
        ax.text(pad + samp + pad, yc, t, fontsize=FS, transform=ax.transAxes, va="center", ha="left", zorder=7)
    return y_top - h


def _mark(ax, x, y, n):
    ax.plot([x], [y], marker="o", markersize=7.4, markerfacecolor="black", markeredgecolor="white",
            markeredgewidth=0.7, zorder=9, clip_on=False)
    ax.text(x, y, str(n), color="white", fontsize=5.6, fontweight="bold", ha="center", va="center_baseline", zorder=10)


def fig_roc_arc(F, path, ylim=None, lead=1.3, merged_height=None):
    """ROC curves (left) and accuracy-rejection curves (right) of one group of runs, with the two
    legends stacked at the right. Width 13.9 cm; the height follows the number of scores.
    With `merged_height` (cm) the two legends become one, `AUROC / AUARC: name (class)`, the
    panels are narrower and the figure has that height (the short figure of the article)."""
    plt = _setup()
    n = len(F["curves"])
    W = 13.9
    H = 2 * ((n + 1) * FS * lead + 3) * 2.54 / 72 + 0.27                # cm: two legends and a gap
    pw, bot, top, l1, l2, lw_ = 3.66, 0.76, 0.08, 0.93, 0.93, 4.22
    if merged_height:
        H, pw, top = merged_height, 3.3, 0.12
        lw_ = W - 0.03 - 0.22 - (l1 + pw + 0.25 + l2 + pw)
    fig = plt.figure(figsize=(W / 2.54, H / 2.54))
    a = fig.add_axes([l1 / W, bot / H, pw / W, (H - bot - top) / H])
    b = fig.add_axes([(l1 + pw + 0.25 + l2) / W, bot / H, pw / W, (H - bot - top) / H])
    lg = fig.add_axes([(W - lw_ - 0.03) / W, 0.06 / H, lw_ / W, (H - 0.12) / H])
    lg.set_axis_off()
    a.plot([0, 1], [0, 1], color=AXIS, linewidth=0.7, zorder=1)
    b.axhline(F["success_rate"], color=AXIS, linewidth=0.7, zorder=1)
    for k in sorted(F["curves"], key=lambda k: F["curves"][k]["auroc"]):
        c = F["curves"][k]
        col, ls = STYLE[k]
        a.plot(c["roc_x"], c["roc_y"], color=col, linestyle=ls, linewidth=1.1, zorder=3, solid_joinstyle="round")
        rr, acc = np.array(c["arc_rejection"]), np.array(c["arc_success"])
        b.plot(rr[::-1], acc[::-1], color=col, linestyle=ls, linewidth=1.1, zorder=3, solid_joinstyle="round")
    a.set_xlim(0, 1), a.set_ylim(0, 1)
    a.set_xlabel("False positive rate")
    a.set_ylabel("True positive rate")
    b.set_xlim(0, ARC_SHOWN)
    lo, hi = ylim or (max(0.0, round(F["success_rate"] - 0.2, 1)), 1.0)
    b.set_ylim(lo, hi)
    b.set_xlabel("Rejection rate")
    b.set_ylabel("Success rate" if merged_height else "Success rate of runs kept")
    if merged_height:                       # short panels: fewer ticks on the vertical axes
        a.set_yticks([0, 0.5, 1.0])
        b.set_yticks([v for v in (0.2, 0.4, 0.6, 0.8, 1.0) if lo <= v <= hi])
    for ax, tag in ((a, "(a) ROC"), (b, "(b) Accuracy-rejection")):
        ax.tick_params(pad=1.5)
        ax.xaxis.labelpad = 2
        ax.yaxis.labelpad = 2
        ax.set_xticks([0, 0.2, 0.4, 0.6, 0.8] + ([1.0] if ax is a else []))
        ax.text(0.035, 0.965, tag, transform=ax.transAxes, ha="left", va="top", fontsize=FS, fontweight="bold",
                bbox=dict(facecolor="white", edgecolor="none", pad=1.0), zorder=8)
    fig.canvas.draw()
    if merged_height:
        # one legend for both panels; the shading (best three, worst three) needs one order
        by_roc = sorted(F["curves"], key=lambda k: -F["curves"][k]["auroc"])
        by_arc = sorted(F["curves"], key=lambda k: -F["curves"][k]["auarc"])
        if by_roc != by_arc:
            raise ValueError("AUROC and AUARC order the scores differently: use two legends")
        _legend(lg, fig, [(c["auroc"], c["name"], c["class"], k, "%.2f / %.2f: %s (%s)" % (c["auroc"], c["auarc"], c["name"], c["class"]))
                          for k, c in F["curves"].items()], "AUROC / AUARC: score (class)", 1.0, lead)
    else:
        y = _legend(lg, fig, [(c["auroc"], c["name"], c["class"], k) for k, c in F["curves"].items()],
                    "(a) AUROC: score (class)", 1.0, lead)
        _legend(lg, fig, [(c["auarc"], c["name"], c["class"], k) for k, c in F["curves"].items()],
                "(b) AUARC: score (class)", y - 0.15 / (H - 0.12), lead)
    for m in F["marks"]:
        _mark(a if m["panel"] == "roc" else b, m["x"], m["y"], m["number"])
    if merged_height:                       # nothing may be cut off at the edge of the short figure
        fig.canvas.draw()
        rend, fb = fig.canvas.get_renderer(), fig.bbox
        for t in fig.findobj(lambda o: hasattr(o, "get_text") and hasattr(o, "get_window_extent")):
            if not t.get_text().strip() or not t.get_visible():
                continue
            e = t.get_window_extent(rend)
            if e.x0 < fb.x0 - 0.5 or e.y0 < fb.y0 - 0.5 or e.x1 > fb.x1 + 0.5 or e.y1 > fb.y1 + 0.5:
                raise ValueError("text outside the figure: %r" % t.get_text())
        for ax, need in ((a, None), (b, None)):
            box = ax.get_window_extent(rend)
            for t in ax.texts:
                if t.get_text().startswith("(") and t.get_window_extent(rend).x1 > box.x1:
                    raise ValueError("panel title wider than its panel: %r" % t.get_text())
    fig.savefig(path)
    plt.close(fig)


def fig_cells(res, path):
    """AUROC with its interval for every score, per agent pooled and per domain; filled marks use
    all runs, open marks the runs left after those ended at the confirmation are removed."""
    plt = _setup()
    rows = ["sum_nll", "mean_nll", "max_step_nll", "last_step_nll", "max_token_nll", "mean_entropy",
            "action_sum_nll", "action_mean_nll", "reasoning_sum_nll", "reasoning_mean_nll",
            "n_turns", "n_tokens", "n_tool_calls", "user_sum_nll", "other_agent_failed", "cell_failure_rate"]
    colc = {"logit": "#2a78d6", "count": INK, "control": MUTED}
    fig, axes = plt.subplots(2, 4, figsize=(5.47, 5.9), sharex=True, sharey=True)
    fig.subplots_adjust(left=0.262, right=0.988, bottom=0.085, top=0.955, wspace=0.1, hspace=0.13)
    for i, agent in enumerate(CFGS.values()):
        for j, g in enumerate(["%s, pooled" % agent] + ["%s/%s" % (agent, d) for d in DOMAINS]):
            ax = axes[i, j]
            ax.axvline(0.5, color=AXIS, linewidth=0.7, zorder=1)
            for st, dy, fill in (("all", 0.17, True), ("clean", -0.17, False)):
                G = res["main"][st][g]
                for r, k in enumerate(rows):
                    e = G["scores"].get(k)
                    if not e:
                        continue
                    y = len(rows) - 1 - r + dy
                    c = colc[SCORE_CLASS[k]]
                    lo, hi = e["auroc_ci"]
                    ax.plot([lo, hi], [y, y], color=c, linewidth=0.8, zorder=2, solid_capstyle="butt")
                    ax.plot([e["auroc"]], [y], marker="o", markersize=3.1, markerfacecolor=c if fill else "white",
                            markeredgecolor=c, markeredgewidth=0.7, zorder=3)
            G = res["main"]["all"][g]
            ttl = ("pooled" if "pooled" in g else g.split("/")[1])
            ax.set_title("%s: %s\n%d runs, %d failed" % (agent, ttl, G["n"], G["failed"]), fontsize=FS, pad=2.5)
            ax.set_xlim(0.0, 1.0)
            ax.set_ylim(-0.6, len(rows) - 0.4)
            ax.set_xticks([0, 0.25, 0.5, 0.75, 1.0])
            ax.set_xticklabels(["0", "", "0.5", "", "1"])
            ax.set_yticks(range(len(rows)))
            ax.set_yticklabels(["%s (%s)" % (SCORE_NAME[k], SCORE_CLASS[k]) for k in rows[::-1]])
            ax.tick_params(axis="y", length=0, pad=2)
            ax.grid(axis="y", visible=False)
            if i == 1:
                ax.set_xlabel("AUROC")
    from matplotlib.lines import Line2D
    h = [Line2D([], [], marker="o", color=INK2, markerfacecolor=INK2, markersize=3.1, linewidth=0.8, label="all runs"),
         Line2D([], [], marker="o", color=INK2, markerfacecolor="white", markersize=3.1, linewidth=0.8,
                label="runs ended at the confirmation removed")]
    fig.legend(handles=h, loc="lower center", ncol=2, frameon=False, fontsize=FS, bbox_to_anchor=(0.6, -0.004),
               handlelength=2.2, columnspacing=2.0)
    fig.savefig(path)
    plt.close(fig)


def fig_length(out, path):
    """The summed NLL of a run against the number of tokens it sums over, by outcome."""
    plt = _setup()
    R = load_runs(out)
    fig, axes = plt.subplots(1, 2, figsize=(5.47, 2.45))
    fig.subplots_adjust(left=0.085, right=0.99, bottom=0.15, top=0.92, wspace=0.2)
    for ax, agent, tag in zip(axes, CFGS.values(), "ab"):
        m = R["agent"] == agent
        for lab, sel, col, mk, z in (("successful run", ~R["fail"], "#2a78d6", "o", 3), ("failed run", R["fail"], "#eb6834", "^", 4)):
            mm = m & sel
            ax.scatter(R["n_prob_tokens"][mm], R["sum_nll"][mm], s=9, marker=mk, facecolor=col, edgecolor="white",
                       linewidth=0.3, alpha=0.9, label=lab, zorder=z)
        ax.set_xscale("log"), ax.set_yscale("log")
        rho = spearman(R["n_prob_tokens"][m], R["sum_nll"][m])
        what = "text tokens only" if agent == "GPT-4.1" else "all generated tokens"
        ax.set_title("(%s) %s: %s" % (tag, agent, what), loc="left", fontweight="bold", pad=3)
        ax.text(0.97, 0.06, "Spearman correlation %.2f\n%d runs, three domains" % (rho, int(m.sum())), transform=ax.transAxes,
                ha="right", va="bottom", fontsize=FS, color=INK2)
        ax.set_xlabel("Tokens with a logged probability in the run")
        ax.set_ylabel("Sum-NLL of the run")
        ax.tick_params(pad=1.5, which="both")
        ax.grid(which="minor", visible=False)
        ax.xaxis.labelpad = 2
        ax.yaxis.labelpad = 2
        if tag == "a":
            ax.legend(loc="upper left", frameon=False, fontsize=FS, handletextpad=0.2, borderaxespad=0.2, markerscale=1.3)
    fig.savefig(path)
    plt.close(fig)


PREFIX_NAME = OrderedDict([
    ("turns_so_far", "Turns so far (count)"), ("tokens_so_far", "Tokens so far (count)"),
    ("prefix_sum_nll", "Sum-NLL so far (logit)"), ("prefix_mean_nll", "Mean-NLL so far (logit)"),
    ("step_mean_nll", "Mean-NLL of the step (logit)"), ("step_reasoning_mean_nll", "Reasoning-Mean-NLL of the step (logit)"),
    ("call_arg_sum_nll", "Sum-NLL of the arguments (logit)"), ("call_arg_mean_nll", "Mean-NLL of the arguments (logit)"),
    ("call_arg_max_nll", "Max-token-NLL of the arguments (logit)"), ("call_arg_n", "Tokens in the arguments (count)"),
    ("call_not_expected", "Call not expected by the task (label)"),
])


def fig_prefix(res, path):
    """AUROC of the scores available at the first state-changing call (mean over cells)."""
    plt = _setup()
    P = res["first_state_changing_call"]
    rows = list(PREFIX_NAME)
    fig, axes = plt.subplots(1, 2, figsize=(5.47, 2.75), sharey=True)
    fig.subplots_adjust(left=0.36, right=0.985, bottom=0.21, top=0.92, wspace=0.12)
    for ax, t, ttl in zip(axes, ["run fails", "call not among the expected actions"],
                          ["(a) Target: the run fails", "(b) Target: call not expected"]):
        ax.axvline(0.5, color=AXIS, linewidth=0.7, zorder=1)
        for st, dy, fill in (("all", 0.17, True), ("clean", -0.17, False)):
            T = P[st][t]
            for r, k in enumerate(rows):
                e = T["scores"].get(k)
                if not e:
                    continue
                y = len(rows) - 1 - r + dy
                c = {"count": INK, "logit": "#2a78d6", "label": MUTED}[PREFIX_NAME[k].rsplit("(", 1)[1][:-1]]
                ax.plot(e["macro_ci"], [y, y], color=c, linewidth=0.8, zorder=2)
                ax.plot([e["macro_auroc"]], [y], marker="o", markersize=3.3, markerfacecolor=c if fill else "white",
                        markeredgecolor=c, markeredgewidth=0.7, zorder=3)
        ax.set_title(ttl, loc="left", fontweight="bold", pad=3, fontsize=FS)
        ax.set_xlim(0.2, 0.9)
        ax.set_xticks([0.3, 0.5, 0.7, 0.9])
        ax.set_ylim(-0.6, len(rows) - 0.4)
        ax.set_yticks(range(len(rows)))
        ax.set_yticklabels([PREFIX_NAME[k] for k in rows[::-1]])
        ax.tick_params(axis="y", length=0, pad=2)
        ax.grid(axis="y", visible=False)
        ax.set_xlabel("AUROC, mean over cells")
    from matplotlib.lines import Line2D
    h = [Line2D([], [], marker="o", color=INK2, markerfacecolor=INK2, markersize=3.3, linewidth=0.8, label="all runs with a state-changing call"),
         Line2D([], [], marker="o", color=INK2, markerfacecolor="white", markersize=3.3, linewidth=0.8,
                label="runs ended at the confirmation removed")]
    fig.legend(handles=h, loc="lower center", ncol=2, frameon=False, fontsize=FS, bbox_to_anchor=(0.5, -0.01),
               handlelength=2.2, columnspacing=1.5)
    fig.savefig(path)
    plt.close(fig)


def stage_figures(out, figdir):
    res = json.load(open(os.path.join(out, "results.json")), object_pairs_hook=OrderedDict)
    os.makedirs(figdir, exist_ok=True)
    fig_roc_arc(res["figures"]["eval_main"], os.path.join(figdir, "eval_main.pdf"), lead=1.12, merged_height=3.2)
    fig_roc_arc(res["figures"]["eval_supp_kimi"], os.path.join(figdir, "eval_supp_kimi.pdf"))
    fig_roc_arc(res["figures"]["eval_supp_gpt_clean"], os.path.join(figdir, "eval_supp_gpt_clean.pdf"))
    fig_cells(res, os.path.join(figdir, "eval_supp_cells.pdf"))
    fig_length(out, os.path.join(figdir, "eval_supp_length.pdf"))
    fig_prefix(res, os.path.join(figdir, "eval_supp_prefix.pdf"))
    print("figures: wrote eval_main.pdf and five eval_supp_*.pdf to", figdir)


# --------------------------------------------------------------------------------------
# Stage 4: tables (CSV for reading, LaTeX rows for the article and the supplement)
# --------------------------------------------------------------------------------------
MACRO5 = "macro, cells with at least 10 failed runs"
MACRO6 = "macro, six cells"
TABLE_SCORES = ["sum_nll", "mean_nll", "max_step_nll", "last_step_nll", "n_turns", "n_tokens"]
SUPP_ROWS = ["sum_nll", "mean_nll", "max_step_nll", "last_step_nll", "max_token_nll", "mean_entropy",
             "text_sum_nll", "text_mean_nll", "action_sum_nll", "action_mean_nll", "reasoning_sum_nll",
             "reasoning_mean_nll", "n_turns", "n_tokens", "n_tool_calls", "n_tool_errors",
             "user_sum_nll", "user_mean_nll", "other_agent_failed", "cell_failure_rate"]


def f2(x):
    return "%.2f" % x


def f3(x):
    return "%.3f" % x


def ci2(c):
    return "[%.2f, %.2f]" % (c[0], c[1])


def med(x):
    return "{:,}".format(int(x)) if float(x) == int(x) else "{:,.1f}".format(x)


def sgn(x):
    t = "%+.2f" % x
    if t in ("+0.00", "-0.00"):
        return "0.00"
    return t.replace("+", "$+$").replace("-", "$-$")


def sci(x, c):
    return "%s [%s, %s]" % (sgn(x), sgn(c[0]), sgn(c[1]))


def excludes_half(c):
    """True when a 95% interval of an AUROC lies wholly above or wholly below 0.5."""
    return c[0] > 0.5 or c[1] < 0.5


def stage_tables(out, tex=None):
    res = json.load(open(os.path.join(out, "results.json")), object_pairs_hook=OrderedDict)
    M = res["main"]
    if tex:
        os.makedirs(tex, exist_ok=True)
    # the rows of the LaTeX tables are written only when a folder is given with --tex
    W = lambda name, lines: (open(os.path.join(tex, name), "w", encoding="utf-8").write("\n".join(lines) + "\n")
                             if tex else None)

    # ---- table of the article: AUROC with all runs / with the runs ended at the confirmation
    # removed (one value where a group has no such run); bold where the 95% interval excludes 0.5
    C = res["counts"]

    def ended(cells):
        return sum(C[c]["failed_ended_at_confirmation"] + C[c]["successful_ended_at_confirmation"] for c in cells)

    def cell_tex(e_all, e_clean, both):
        def one(e):
            t = f2(e["auroc"])
            return "\\textbf{%s}" % t if excludes_half(e["auroc_ci"]) else t
        return "%s/%s" % (one(e_all), one(e_clean)) if both else one(e_all)

    def csv_cells(G):
        return ["%s [%s, %s]" % (f3(G["scores"][k]["auroc"]), f3(G["scores"][k]["auroc_ci"][0]), f3(G["scores"][k]["auroc_ci"][1]))
                for k in TABLE_SCORES]

    groups = _groups()
    lines, rows_csv = [], []
    for a in CFGS.values():
        for g, lab in [("%s, pooled" % a, "%s, pooled" % a)] + [("%s/%s" % (a, d), "\\quad %s" % d) for d in DOMAINS]:
            G, Gc = M["all"][g], M["clean"][g]
            n_end = ended(groups[g])
            cells = [cell_tex(G["scores"][k], Gc["scores"][k], n_end > 0) for k in TABLE_SCORES]
            lines.append("%s & %d (%d) & %d & %s & %s \\\\" % (lab, G["n"], G["failed"], n_end, f2(G["success_rate"]), " & ".join(cells)))
            rows_csv.append([g, "all runs", G["n"], G["failed"], n_end, f3(G["success_rate"])] + csv_cells(G))
            rows_csv.append([g, SETTINGS["clean"], Gc["n"], Gc["failed"], 0, f3(Gc["success_rate"])] + csv_cells(Gc))
        if a == "GPT-4.1":
            lines.append("\\addlinespace[1.5pt]")
    Ma, Mc = M["all"][MACRO5], M["clean"][MACRO5]
    assert Ma["cells"] == Mc["cells"]
    tot = {st: (sum(M[st][c]["n"] for c in Ma["cells"]), sum(M[st][c]["failed"] for c in Ma["cells"])) for st in SETTINGS}
    lines.append("\\addlinespace[1.5pt]")
    lines.append("Mean of five cells & %d (%d) & %d & -- & %s \\\\" % (
        tot["all"][0], tot["all"][1], ended(Ma["cells"]),
        " & ".join(cell_tex(Ma["scores"][k], Mc["scores"][k], True) for k in TABLE_SCORES)))
    for st, Mm in (("all", Ma), ("clean", Mc)):
        rows_csv.append([MACRO5, SETTINGS[st], tot[st][0], tot[st][1], ended(Ma["cells"]) if st == "all" else 0, ""] + csv_cells(Mm))
    W("table_main_rows.tex", lines)
    with open(os.path.join(out, "table_main.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["group", "setting", "runs", "failed", "runs_ended_at_confirmation", "success_rate"] +
                   [SCORE_NAME[k] + " AUROC [95% interval]" for k in TABLE_SCORES])
        w.writerows(rows_csv)

    # ---- every score, every group, both settings (CSV)
    with open(os.path.join(out, "results_all_scores.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["setting", "group", "runs", "failed", "score", "class", "n_scored", "auroc", "auroc_lo", "auroc_hi",
                    "auarc", "auarc_lo", "auarc_hi", "auarc_minus_success_rate", "gain_lo", "gain_hi"])
        for st in SETTINGS:
            for g, G in M[st].items():
                for k, e in G["scores"].items():
                    if g.startswith("macro"):
                        w.writerow([SETTINGS[st], g, "", "", SCORE_NAME[k], SCORE_CLASS[k], len(e["cells"]), f3(e["auroc"]),
                                    f3(e["auroc_ci"][0]), f3(e["auroc_ci"][1]), f3(e["auarc"]), "", "",
                                    f3(e["auarc_minus_random"]), f3(e["auarc_minus_random_ci"][0]), f3(e["auarc_minus_random_ci"][1])])
                    else:
                        w.writerow([SETTINGS[st], g, G["n"], G["failed"], SCORE_NAME[k], SCORE_CLASS[k], e["n"], f3(e["auroc"]),
                                    f3(e["auroc_ci"][0]), f3(e["auroc_ci"][1]), f3(e["auarc"]), f3(e["auarc_ci"][0]), f3(e["auarc_ci"][1]),
                                    f3(e["auarc_minus_random"]), f3(e["auarc_minus_random_ci"][0]), f3(e["auarc_minus_random_ci"][1])])

    # ---- supplement: counts (outcomes) and coverage, two blocks of one table
    lines, cov = [], []
    for c in CELLS + ["total"]:
        v = C[c]
        lab = c.replace("/", ", ") if c != "total" else "All six cells"
        if c == "total":
            lines.append("\\midrule")
            cov.append("\\midrule")
        lines.append("%s & %d (%d) & %s & %d / %d & %d (%d) & %s & %d \\\\" % (
            lab, v["runs"], v["failed"], f2(v["success_rate"]), v["failed_ended_at_confirmation"],
            v["successful_ended_at_confirmation"], v["runs_after_removal"], v["failed_after_removal"],
            f2(v["success_rate_after_removal"]), v["runs_with_state_changing_call"]))
        cov.append("%s & %s & %s & %s & %s & %d\\,\\%% & %s of %s \\\\" % (
            lab, med(v["median_turns"]), med(v["median_tokens"]), "{:,}".format(v["tokens_generated"]),
            "{:,}".format(v["tokens_with_probabilities"]),
            round(100.0 * v["tokens_with_probabilities"] / v["tokens_generated"]),
            "{:,}".format(v["toolcall_messages_with_probabilities"]), "{:,}".format(v["toolcall_messages"])))
    W("supp_counts_rows.tex", lines)
    W("supp_coverage_rows.tex", cov)

    # ---- supplement: AUROC and AUARC with intervals, per agent
    for a in CFGS.values():
        gs = ["%s, pooled" % a] + ["%s/%s" % (a, d) for d in DOMAINS]
        for metric in ("auroc", "auarc"):
            lines = []
            for st in SETTINGS:
                head = "All runs" if st == "all" else "Runs ended at the confirmation removed"
                ns = " & ".join("\\textit{%d runs, %d failed}" % (M[st][g]["n"], M[st][g]["failed"]) for g in gs)
                lines.append("\\multicolumn{5}{@{}l}{\\textit{%s}}\\\\" % head)
                lines.append(" & %s \\\\" % ns)
                if metric == "auarc":
                    lines.append("Random score (success rate) & %s \\\\" % " & ".join(f2(M[st][g]["success_rate"]) for g in gs))
                    lines.append("Perfect score & %s \\\\" % " & ".join(f2(M[st][g]["auarc_oracle"]) for g in gs))
                for k in SUPP_ROWS:
                    if not any(k in M[st][g]["scores"] for g in gs):
                        continue
                    if a == "GPT-4.1" and k.startswith("text_"):     # identical to the rows of all tokens
                        continue
                    cells = []
                    for g in gs:
                        e = M[st][g]["scores"].get(k)
                        cells.append("%s %s" % (f2(e[metric]), ci2(e[metric + "_ci"])) if e else "--")
                    lines.append("%s (%s) & %s \\\\" % (SCORE_NAME[k], SCORE_CLASS[k], " & ".join(cells)))
                if st == "all":
                    lines.append("\\addlinespace[3pt]")
            W("supp_%s_%s_rows.tex" % (metric, a.replace(".", "").replace("-", "").lower()), lines)

    # ---- supplement: averages over cells, and all 556 runs pooled
    lines, last_class = [], None
    for k in SUPP_ROWS:
        def cell(st, lab):
            e = M[st][lab]["scores"].get(k)
            if not e:
                return "--"
            return "%s %s" % (f2(e["auroc"]), ci2(e["auroc_ci"])) + ("$^{*}$" if len(e["cells"]) < len(M[st][lab]["cells"]) else "")
        ea = M["all"]["all agents and domains"]["scores"].get(k)
        pooled = ("%s %s" % (f2(ea["auroc"]), ci2(ea["auroc_ci"]))) if ea else "--"
        if SCORE_CLASS[k] != last_class:
            if last_class:
                lines.append("\\addlinespace[2pt]")
            lines.append("\\multicolumn{5}{@{}l}{\\textit{%s}}\\\\" % {"logit": "Logit scores", "count": "Counts", "control": "Controls"}[SCORE_CLASS[k]])
            last_class = SCORE_CLASS[k]
        if k == "cell_failure_rate":
            lines.append("%s & -- & -- & -- & %s \\\\" % (SCORE_NAME[k], pooled))
            continue
        lines.append("%s & %s & %s & %s & %s \\\\" % (
            SCORE_NAME[k], cell("all", MACRO5), cell("clean", MACRO5), cell("all", MACRO6), pooled))
    W("supp_macro_rows.tex", lines)

    # ---- supplement: paired differences
    lines = []
    for pair in ["sum_nll - n_tokens", "max_step_nll - n_tokens", "sum_nll - n_turns", "sum_nll - mean_nll", "mean_nll - n_turns",
                 "n_tokens - n_turns"]:
        a_, b_ = pair.split(" - ")
        cells = []
        for st, g in (("all", MACRO5), ("clean", MACRO5), ("all", "GPT-4.1, pooled"), ("all", "Kimi-K2.5, pooled")):
            d = M[st][g]["differences"][pair]
            cells.append(sci(d["auroc_difference"], d["ci"]))
        lines.append("%s minus %s & %s \\\\" % (SCORE_NAME[a_], SCORE_NAME[b_], " & ".join(cells)))
    W("supp_diff_rows.tex", lines)
    # the same differences in every cell, on the same resamples of the same runs
    lines = []
    for a in CFGS.values():
        for g, lab in [("%s, pooled" % a, "%s, pooled" % a)] + [("%s/%s" % (a, d), "\\quad %s" % d) for d in DOMAINS]:
            d1, d2 = M["all"][g]["differences"], M["clean"][g]["differences"]
            both = M["all"][g]["n"] != M["clean"][g]["n"]
            lines.append("%s & %s & %s & %s \\\\" % (
                lab, sci(d1["sum_nll - n_tokens"]["auroc_difference"], d1["sum_nll - n_tokens"]["ci"]),
                sci(d2["sum_nll - n_tokens"]["auroc_difference"], d2["sum_nll - n_tokens"]["ci"]) if both else "no such run",
                sci(d1["max_step_nll - n_tokens"]["auroc_difference"], d1["max_step_nll - n_tokens"]["ci"])))
        lines.append("\\addlinespace[2pt]")
    d1, d2 = M["all"][MACRO5]["differences"], M["clean"][MACRO5]["differences"]
    lines.append("Mean of five cells & %s & %s & %s \\\\" % (
        sci(d1["sum_nll - n_tokens"]["auroc_difference"], d1["sum_nll - n_tokens"]["ci"]),
        sci(d2["sum_nll - n_tokens"]["auroc_difference"], d2["sum_nll - n_tokens"]["ci"]),
        sci(d1["max_step_nll - n_tokens"]["auroc_difference"], d1["max_step_nll - n_tokens"]["ci"])))
    W("supp_diffcell_rows.tex", lines)

    # ---- supplement: Spearman correlations with length
    lines = []
    for c in CELLS:
        sp = M["all"][c]["spearman"]
        lines.append("%s & %s & %s & %s & %s & %s \\\\" % (c.replace("/", ", "), f2(sp["sum_nll ~ n_prob_tokens"]), f2(sp["sum_nll ~ n_tokens"]),
                     f2(sp["sum_nll ~ n_turns"]), sgn(sp["mean_nll ~ n_tokens"]).replace("$+$", ""), f2(sp["n_tokens ~ n_turns"])))
    W("supp_spearman_rows.tex", lines)

    # ---- supplement: the first state-changing call
    P = res["first_state_changing_call"]
    lines = []
    for k, name in PREFIX_NAME.items():
        cells = []
        for st in SETTINGS:
            for t in ("run fails", "call not among the expected actions"):
                e = P[st][t]["scores"].get(k)
                cells.append("%s %s (%d)" % (f2(e["macro_auroc"]), ci2(e["macro_ci"]), len(e["cells"])) if e else "--")
        lines.append("%s & %s \\\\" % (name, " & ".join(cells)))
    W("supp_prefix_rows.tex", lines)
    with open(os.path.join(out, "results_first_state_changing_call.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["setting", "target", "score", "cells", "macro_auroc", "lo", "hi"] + CELLS)
        for st in SETTINGS:
            for t in ("run fails", "call not among the expected actions"):
                for k, e in P[st][t]["scores"].items():
                    w.writerow([SETTINGS[st], t, PREFIX_NAME[k], len(e["cells"]), f3(e["macro_auroc"]), f3(e["macro_ci"][0]), f3(e["macro_ci"][1])] +
                               [("%s (n=%d, pos=%d)" % (f3(e["per_cell"][c]["auroc"]), e["per_cell"][c]["n"], e["per_cell"][c]["positives"])) if c in e["per_cell"] else "" for c in CELLS])
    print("tables: wrote table_main.csv, results_all_scores.csv and results_first_state_changing_call.csv")


# --------------------------------------------------------------------------------------
# Stage 0: manifest of the data files that were read (size and SHA-256 of every file)
# --------------------------------------------------------------------------------------
def stage_manifest(data, out):
    import hashlib
    rows = []
    for root, _, files in os.walk(data):
        for fn in files:
            p = os.path.join(root, fn)
            rel = os.path.relpath(p, data)
            if not (rel.startswith("trajectories" + os.sep) or rel.startswith("logprobs" + os.sep)):
                continue
            h = hashlib.sha256()
            with open(p, "rb") as fh:
                for blk in iter(lambda: fh.read(1 << 20), b""):
                    h.update(blk)
            rows.append((rel.replace(os.sep, "/"), os.path.getsize(p), h.hexdigest()))
    rows.sort()
    with open(os.path.join(out, "data_manifest.tsv"), "w", encoding="utf-8") as fh:
        fh.write("# files of the dataset %s read by illustrative_eval.py: path, bytes, sha256\n" % DATASET)
        for r in rows:
            fh.write("%s\t%d\t%s\n" % r)
    print("manifest: %d files, %.1f MB" % (len(rows), sum(r[1] for r in rows) / 1e6))


# --------------------------------------------------------------------------------------
# Stage 5: the numbers that the article states, computed again from the results
# --------------------------------------------------------------------------------------
def _context(out):
    res = json.load(open(os.path.join(out, "results.json")), object_pairs_hook=OrderedDict)
    M, P = res["main"], res["first_state_changing_call"]
    ctx = OrderedDict(res)
    ctx["extraction"] = json.load(open(os.path.join(out, "extraction_report.json")))
    ctx["first"] = P
    ctx["meta"] = dict(res["meta"], bootstrap_resamples_fmt="{:,}".format(res["meta"]["bootstrap_resamples"]))
    ten = [e["macro_auroc"] for k, e in P["all"]["run fails"]["scores"].items() if k != "call_not_expected"]
    ar = [v for c, v in P["position"].items() if "telecom" not in c]
    ctx["derived"] = {
        "removed": res["counts"]["total"]["runs"] - res["counts"]["total"]["runs_after_removal"],
        "kimi_telecom_skipped": M["all"]["Kimi-K2.5/telecom"]["scores"]["sum_nll"]["resamples_without_both_classes"],
        "prefix_runs": res["counts"]["total"]["runs_with_state_changing_call"],
        "prefix_scores": len(ten), "prefix_min": min(ten), "prefix_max": max(ten),
        "prefix_all_intervals_include_half": all(e["macro_ci"][0] <= 0.5 <= e["macro_ci"][1]
                                                 for k, e in P["all"]["run fails"]["scores"].items() if k != "call_not_expected"),
        "prefix_kimi_runs": sum(v["n"] for c, v in P["all"]["run fails"]["cells"].items()
                                if c in ("Kimi-K2.5/airline", "Kimi-K2.5/retail")),
        "pos_min_ar": min(ar), "pos_max_ar": max(ar),
        "cut_cells": len(res["confirmation_ended"]),
        "cut_without_call": sum(v["without_state_changing_call"] for v in res["confirmation_ended"].values()),
        "cut_shorter_everywhere": all(v["median_turns"] < v["other_failed_median_turns"] and
                                      v["median_tokens"] < v["other_failed_median_tokens"]
                                      for v in res["confirmation_ended"].values()),
        "prefix2_all_intervals_include_half": all(e["macro_ci"][0] <= 0.5 <= e["macro_ci"][1]
                                                  for e in P["all"]["call not among the expected actions"]["scores"].values()),
    }
    D, CA, C = ctx["derived"], res["counts_by_agent"], res["counts"]
    m5 = M["all"][MACRO5]
    five = m5["cells"]
    hw = lambda e, key="auroc": max(e[key] - e[key + "_ci"][0], e[key + "_ci"][1] - e[key])
    dst = m5["differences"]["sum_nll - n_tokens"]
    kr, kp = "Kimi-K2.5/retail", "Kimi-K2.5, pooled"
    kd = ["Kimi-K2.5/%s" % d for d in DOMAINS]
    D.update({
        # what the likelihood scores of GPT-4.1 cover
        "gpt_toolcall_only_turns_are_those_without_probabilities":
            CA["GPT-4.1"]["toolcall_only_turns"] == CA["GPT-4.1"]["toolcall_turns_without_probabilities"],
        "opening_turn_is_the_only_text_turn_without_probabilities": all(
            v["text_turns_without_probabilities"] == v["fixed_opening_turns"] == v["runs"] for v in CA.values()),
        "last_step_is_always_text_with_probabilities": all(
            v["runs_whose_last_turn_has_probabilities"] == v["runs"] and v["runs_whose_last_turn_calls_a_tool"] == 0
            for v in CA.values()),
        "kimi_every_generated_turn_has_probabilities": CA["Kimi-K2.5"]["turns_with_probabilities"] == CA["Kimi-K2.5"]["generated_turns"],
        # widths of the intervals the article speaks of (all runs)
        "half_width_three_means": max([hw(m5["scores"][k]) for k in ("sum_nll", "n_tokens", "mean_nll")] +
                                      [max(dst["auroc_difference"] - dst["ci"][0], dst["ci"][1] - dst["auroc_difference"])]),
        "half_width_six_means": max(hw(m5["scores"][k]) for k in TABLE_SCORES),
        "half_width_single_cells": max(hw(M["all"][c]["scores"][k]) for c in five for k in TABLE_SCORES),
        "half_width_single_cells_clean": max(hw(M["clean"][c]["scores"][k]) for c in five for k in TABLE_SCORES),
        "half_width_cells_50_runs": max(hw(M["all"][c]["scores"][k]) for c in five if M["all"][c]["n"] == 50 for k in TABLE_SCORES),
        "half_width_cells_114_runs": max(hw(M["all"][c]["scores"][k]) for c in five if M["all"][c]["n"] == 114 for k in TABLE_SCORES),
        # paired difference Sum-NLL minus Tokens in single cells
        "sum_minus_tokens_cell_min": min(M["all"][c]["differences"]["sum_nll - n_tokens"]["auroc_difference"] for c in five),
        "sum_minus_tokens_cell_max": max(M["all"][c]["differences"]["sum_nll - n_tokens"]["auroc_difference"] for c in five),
        "sum_minus_tokens_cells_excluding_zero": sum(
            1 for c in five if not (M["all"][c]["differences"]["sum_nll - n_tokens"]["ci"][0] <= 0
                                    <= M["all"][c]["differences"]["sum_nll - n_tokens"]["ci"][1])),
        "sum_minus_probtokens_gpt_cells_all_include_zero": all(
            M["all"][c]["differences"]["sum_nll - n_prob_tokens"]["ci"][0] <= 0 <= M["all"][c]["differences"]["sum_nll - n_prob_tokens"]["ci"][1]
            for c in five if c.startswith("GPT-4.1/")),
        # the runs ended at the confirmation and the below-chance cells
        "kimi_retail_ended": C[kr]["failed_ended_at_confirmation"] + C[kr]["successful_ended_at_confirmation"],
        "kimi_retail_clean_no_table_score_differs_from_chance": all(
            not excludes_half(M["clean"][kr]["scores"][k]["auroc_ci"]) for k in TABLE_SCORES),
        "kimi_retail_all_table_scores_differing_from_chance": [
            SCORE_NAME[k] for k in TABLE_SCORES if excludes_half(M["all"][kr]["scores"][k]["auroc_ci"])],
        "ended_cells_below_half_all": sum(1 for c in five if c in res["confirmation_ended"] for k in ("sum_nll", "n_turns", "n_tokens")
                                          if M["all"][c]["scores"][k]["auroc"] < 0.5),
        "ended_cells_below_half_clean": sum(1 for c in five if c in res["confirmation_ended"] for k in ("sum_nll", "n_turns", "n_tokens")
                                            if M["clean"][c]["scores"][k]["auroc"] < 0.5),
        # domain composition of Kimi-K2.5
        "kimi_telecom_runs_are_longest": all(C[kd[2]][q] > C[c][q] for c in kd[:2] for q in ("median_turns", "median_tokens")),
        "kimi_pooled_tokens_below_every_domain_all": all(
            M["all"][kp]["scores"]["n_tokens"]["auroc"] < M["all"][c]["scores"]["n_tokens"]["auroc"] for c in kd),
        "kimi_pooled_tokens_below_every_domain_clean": all(
            M["clean"][kp]["scores"]["n_tokens"]["auroc"] < M["clean"][c]["scores"]["n_tokens"]["auroc"] for c in kd),
        # the first state-changing call: scores of the call's own tokens
        "call_token_scores_are_kimi_only": all(
            all(c.startswith("Kimi-K2.5/") for c in e["cells"])
            for k, e in P["all"]["run fails"]["scores"].items() if k.startswith(("call_arg", "step_"))),
    })
    lead = [c for c in CELLS if M["all"][c]["differences"]["sum_nll - n_tokens"]["ci"][0] > 0]
    dpt = M["all"]["GPT-4.1/retail"]["differences"]["sum_nll - n_prob_tokens"]["ci"]
    D["sum_leads_tokens_only_in_gpt_retail_and_not_on_the_same_tokens"] = (lead == ["GPT-4.1/retail"] and dpt[0] <= 0 <= dpt[1])
    ca = P["all"]["call not among the expected actions"]["scores"]["call_arg_sum_nll"]["macro_ci"]
    D["call_label_interval_includes_half_and_reaches_cited_range"] = ca[0] <= 0.5 and ca[1] >= 0.71
    D["sum_minus_tokens_cell_min_tex"] = sgn(D["sum_minus_tokens_cell_min"])
    D["sum_minus_tokens_cell_max_tex"] = sgn(D["sum_minus_tokens_cell_max"])
    ctx["counts"] = OrderedDict((c, dict(v, median_tokens_fmt=med(v["median_tokens"]))) for c, v in C.items())
    return res, ctx


# Numbers of the article fragment: (what the text says, value in the text, how it is computed).


def article_numbers(out):
    res, ctx = _context(out)
    M, P, C, CA, D = res["main"], res["first_state_changing_call"], res["counts"], res["counts_by_agent"], ctx["derived"]
    F = res["figures"]["eval_main"]
    mk = {m["number"]: m for m in F["marks"]}
    g = lambda st, grp, k: M[st][grp]["scores"][k]
    m5 = lambda st, k: M[st][MACRO5]["scores"][k]
    aci = lambda e: "%s %s" % (f2(e["auroc"]), ci2(e["auroc_ci"]))
    kr, kt, kp = C["Kimi-K2.5/retail"], C["Kimi-K2.5/telecom"], "Kimi-K2.5, pooled"
    dst = M["all"][MACRO5]["differences"]["sum_nll - n_tokens"]
    dom = g("all", "GPT-4.1, pooled", "cell_failure_rate")
    N = [
        ("runs in the dataset", "556", C["total"]["runs"]),
        ("tasks per agent", "278", M["all"]["GPT-4.1, pooled"]["n"]),
        ("Kimi-K2.5: every generated token and every generated turn carries a probability", "True",
         str(CA["Kimi-K2.5"]["share_of_generated_tokens_with_probabilities"] == 1.0 and D["kimi_every_generated_turn_has_probabilities"])),
        ("GPT-4.1: share of its generated tokens that carry a probability", "77\\%",
         "%d\\%%" % round(100 * CA["GPT-4.1"]["share_of_generated_tokens_with_probabilities"])),
        ("GPT-4.1: turns without probabilities that call a tool", "1,320", "{:,}".format(CA["GPT-4.1"]["toolcall_turns_without_probabilities"])),
        ("GPT-4.1: these are exactly its turns that call a tool and hold no text", "True",
         str(D["gpt_toolcall_only_turns_are_those_without_probabilities"])),
        ("both agents: the last assistant turn of every run carries probabilities and calls no tool", "True",
         str(D["last_step_is_always_text_with_probabilities"])),
        ("GPT-4.1: Domain-only AUROC is near chance when its domains are pooled (%.2f), interval includes 0.5"
         % dom["auroc"], "True", str(dom["auroc_ci"][0] <= 0.5 <= dom["auroc_ci"][1])),
        ("marker 1: share of runs flagged (most tokens)", "30\\%", "%d\\%%" % round(100 * mk[1]["share_of_runs_flagged"])),
        ("marker 1: share of failed runs among them", "35\\%", "%d\\%%" % round(100 * mk[1]["y"])),
        ("marker 1: share of successful runs among them", "25\\%", "%d\\%%" % round(100 * mk[1]["x"])),
        ("marker 2: success rate of the half with the fewest tokens", "0.62", f2(mk[2]["y"])),
        ("marker 2: success rate of all runs of the figure", "0.50", f2(F["success_rate"])),
        ("marker 3: success rate of the half with the lowest Mean-NLL", "0.50", f2(mk[3]["y"])),
        ("five-cell mean, all runs: paired difference in AUROC, Sum-NLL minus Tokens, with interval",
         "$-$0.02 [$-$0.05, $+$0.01]", sci(dst["auroc_difference"], dst["ci"])),
        ("five-cell mean AUROC, Mean-NLL, all runs, with interval", "0.50 [0.44, 0.56]", aci(m5("all", "mean_nll"))),
        ("widest distance from a five-cell mean (Sum-NLL, Tokens, Mean-NLL, or the difference above) to an end of its 95%% "
         "interval (%.3f), at most" % D["half_width_three_means"], "0.06",
         "0.06" if D["half_width_three_means"] <= 0.06 else "%.3f" % D["half_width_three_means"]),
        ("widest such distance in a single cell (five cells, the six scores of the table, all runs)", "0.18",
         f2(D["half_width_single_cells"])),
        ("runs ended at the confirmation", "96", D["removed"]),
        ("of them failed", "94", C["total"]["failed_ended_at_confirmation"]),
        ("in each cell that has them they have fewer turns and tokens at the median than the other failed runs", "True",
         str(D["cut_shorter_everywhere"])),
        ("failed retail runs of Kimi-K2.5 ended at the confirmation", "46", kr["failed_ended_at_confirmation"]),
        ("failed retail runs of Kimi-K2.5", "63", kr["failed"]),
        ("Kimi-K2.5 retail without them: no interval of the six scores of the table excludes 0.5", "True",
         str(D["kimi_retail_clean_no_table_score_differs_from_chance"])),
        ("success rate of Kimi-K2.5 in telecom", "0.96", f2(kt["success_rate"])),
        ("success rate of Kimi-K2.5 in retail", "0.45", f2(kr["success_rate"])),
        ("telecom runs of Kimi-K2.5 have the most turns and tokens at the median of its three domains", "True",
         str(D["kimi_telecom_runs_are_longest"])),
        ("Tokens AUROC, Kimi-K2.5 pooled, all runs, with interval", "0.36 [0.30, 0.43]", aci(g("all", kp, "n_tokens"))),
        ("Tokens AUROC, Kimi-K2.5 pooled, runs ended at the confirmation removed", "0.49", f2(g("clean", kp, "n_tokens")["auroc"])),
        ("both pooled values lie below the value of each of the three domains", "True",
         str(D["kimi_pooled_tokens_below_every_domain_all"] and D["kimi_pooled_tokens_below_every_domain_clean"])),
        ("number of scores at the first state-changing call", "Ten", {10: "Ten"}.get(D["prefix_scores"], str(D["prefix_scores"]))),
        ("smallest of their mean AUROCs (target: the run fails; all runs)", "0.45", f2(D["prefix_min"])),
        ("largest of their mean AUROCs", "0.57", f2(D["prefix_max"])),
        ("every interval of the ten includes 0.5", "True", str(D["prefix_all_intervals_include_half"])),
        ("the scores of the call's own tokens exist for cells of Kimi-K2.5 only", "True", str(D["call_token_scores_are_kimi_only"])),
    ]
    return [(what, said, str(v)) for what, said, v in N]



def stage_check(out):
    """Check that the numbers stated in the article equal the results; writes numbers_in_article.csv."""
    ok = True
    rows = article_numbers(out)
    with open(os.path.join(out, "numbers_in_article.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["quantity", "value in the article", "value from results.json", "equal"])
        for what, said, v in rows:
            w.writerow([what, said, v, said == v])
            if said != v:
                ok = False
                print("  DIFFERENT:", what, "| article", said, "| results", v)
    print("check: %d numbers of the article compared with results.json: %s"
          % (len(rows), "all equal" if ok else "DIFFERENCES FOUND"))
    return ok


# --------------------------------------------------------------------------------------
# Download of the pinned revision, and comparison of a rerun with the stored result files
# --------------------------------------------------------------------------------------
def stage_fetch(data):
    try:
        from huggingface_hub import snapshot_download
    except ImportError:
        sys.exit("fetch needs the package huggingface_hub (pip install huggingface_hub); see README.md "
                 "for the command-line alternative")
    snapshot_download(repo_id=DATASET, repo_type="dataset", revision=REVISION, local_dir=data,
                      allow_patterns=["trajectories/*.json", "logprobs/*/*.jsonl"])
    print("fetch: revision %s of %s is in %s" % (REVISION, DATASET, data))


COMPARED = ["data_manifest.tsv", "runs.csv", "prefix.csv", "extraction_report.json", "table_main.csv",
            "results_all_scores.csv", "results_first_state_changing_call.csv", "numbers_in_article.csv"]


def _json_diff(a, b, path=""):
    """Paths at which two parsed JSON values differ (numbers compared at 1e-9)."""
    if isinstance(a, dict) and isinstance(b, dict):
        out = []
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                out.append(path + "/" + k)
            else:
                out += _json_diff(a[k], b[k], path + "/" + k)
        return out
    if isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            return [path]
        out = []
        for i, (x, y) in enumerate(zip(a, b)):
            out += _json_diff(x, y, "%s[%d]" % (path, i))
        return out
    if isinstance(a, float) or isinstance(b, float):
        try:
            return [] if abs(float(a) - float(b)) <= 1e-9 or (a != a and b != b) else [path]
        except (TypeError, ValueError):
            return [path]
    return [] if a == b else [path]


def stage_compare(out, ref):
    """Compare the files of a rerun (OUT) with the stored result files (REF), line by line."""
    ok = True
    for name in COMPARED:
        pa, pb = os.path.join(out, name), os.path.join(ref, name)
        if not (os.path.exists(pa) and os.path.exists(pb)):
            print("  %-42s not in both folders, skipped" % name)
            continue
        a = open(pa, encoding="utf-8").read().replace("\r\n", "\n").split("\n")
        b = open(pb, encoding="utf-8").read().replace("\r\n", "\n").split("\n")
        diff = [i for i in range(max(len(a), len(b))) if (a[i] if i < len(a) else None) != (b[i] if i < len(b) else None)]
        print("  %-42s %s" % (name, "identical" if not diff else "%d of %d lines differ (first: line %d)"
                              % (len(diff), max(len(a), len(b)), diff[0] + 1)))
        ok &= not diff
    pa, pb = os.path.join(out, "results.json"), os.path.join(ref, "results.json")
    if os.path.exists(pa) and os.path.exists(pb):
        a, b = json.load(open(pa)), json.load(open(pb))
        versions = {k: (a["meta"].get(k), b["meta"].get(k)) for k in ("python", "numpy")}
        a["meta"] = {k: v for k, v in a["meta"].items() if k not in versions}
        b["meta"] = {k: v for k, v in b["meta"].items() if k not in versions}
        d = _json_diff(a, b)
        print("  %-42s %s" % ("results.json", "every value equal" if not d else "%d values differ (first: %s)" % (len(d), d[0])))
        print("  %-42s rerun %s, stored %s" % ("  python, numpy", "%s, %s" % (versions["python"][0], versions["numpy"][0]),
                                               "%s, %s" % (versions["python"][1], versions["numpy"][1])))
        ok &= not d
    print("compare:", "the rerun reproduces the stored results" if ok else "DIFFERENCES FOUND")
    return ok


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stage", choices=["fetch", "manifest", "extract", "analyze", "figures", "check", "all", "compare"])
    ap.add_argument("--data", default=os.environ.get("TAU2_UQ_DATA"),
                    help="folder with trajectories/ and logprobs/ of the dataset (default: $TAU2_UQ_DATA)")
    ap.add_argument("--out", default=os.path.join(here, "results"), help="folder for result files")
    ap.add_argument("--fig", default=os.path.join(here, "figures"), help="folder for the figures (eval_*.pdf)")
    ap.add_argument("--ref", default=os.path.join(here, "results"), help="compare: folder with the stored result files")
    ap.add_argument("--tex", help="optional folder for LaTeX table rows (not written by default)")
    ap.add_argument("--boot", type=int, default=2000, help="bootstrap resamples")
    ap.add_argument("--seed", type=int, default=20261120)
    ap.add_argument("--workers", type=int, default=min(32, os.cpu_count() or 1))
    args = ap.parse_args()
    if args.stage in ("fetch", "manifest", "extract", "all") and not args.data:
        sys.exit("this stage needs --data or the environment variable TAU2_UQ_DATA")
    if args.stage != "fetch":
        os.makedirs(args.out, exist_ok=True)
    if args.stage == "fetch":
        stage_fetch(args.data)
    if args.stage in ("manifest", "all"):
        stage_manifest(args.data, args.out)
    if args.stage in ("extract", "all"):
        stage_extract(args.data, args.out, args.workers)
    if args.stage in ("analyze", "all"):
        stage_analyze(args.out, args.boot, args.seed)
        stage_tables(args.out, args.tex)
    if args.stage in ("figures", "all"):
        stage_figures(args.out, args.fig)
    if args.stage in ("check", "all"):
        if not stage_check(args.out):
            sys.exit(1)
    if args.stage == "compare":
        if not stage_compare(args.out, args.ref):
            sys.exit(1)
