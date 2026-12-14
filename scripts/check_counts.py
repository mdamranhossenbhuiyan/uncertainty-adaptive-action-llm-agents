#!/usr/bin/env python3
"""Recompute the counts that the survey states about its evidence.

Reads the CSV files in data/ and search/ and prints every count with the place where the
article or its supplement states it. A count that agrees is marked "matches the article";
if any count disagrees the script lists it and exits with status 1.

    python scripts/check_counts.py            # all counts
    python scripts/check_counts.py --quiet    # only the summary line and any mismatch

Needs Python 3.8 or newer and no package outside the standard library.
"""
import csv
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
QUIET = "--quiet" in sys.argv
RESULTS = []          # (ok, text)


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def expand(text):
    """'L01-L08, T07' -> ['L01', ..., 'L08', 'T07']"""
    out = []
    for part in [p.strip() for p in text.split(",") if p.strip()]:
        m = re.match(r"^([A-Z])(\d\d)-([A-Z])(\d\d)$", part)
        if m:
            out += ["%s%02d" % (m.group(1), i) for i in range(int(m.group(2)), int(m.group(4)) + 1)]
        else:
            out.append(part)
    return out


def compact(ids):
    """['L01', 'L02', 'L03', 'T07'] -> 'L01-L03, T07' (roster identifiers only)."""
    ids = list(ids)
    if not ids or not all(re.match(r"^[LVSJCTRQP]\d\d$", i) for i in ids):
        return ", ".join(ids)
    order = "LVSJCTRQP"
    ids = sorted(ids, key=lambda i: (order.index(i[0]), int(i[1:])))
    runs, start, prev = [], ids[0], ids[0]
    for i in ids[1:]:
        if i[0] == prev[0] and int(i[1:]) == int(prev[1:]) + 1:
            prev = i
            continue
        runs.append((start, prev))
        start = prev = i
    runs.append((start, prev))
    return ", ".join(a if a == b else ("%s, %s" % (a, b) if int(b[1:]) == int(a[1:]) + 1 else "%s-%s" % (a, b))
                     for a, b in runs)


def check(where, what, got, want, ids=None, want_ids=None):
    """Compare a recomputed count (and, when given, the identifiers behind it) with the article."""
    ok = got == want
    if want_ids is not None:
        ok = ok and sorted(ids) == sorted(expand(want_ids))
    text = "%s  %s (%s)" % (str(got).rjust(4), what, where)
    if ids is not None and len(ids) <= 40:
        text += ": " + compact(ids)
    if ok:
        text += "  -- matches the article"
    else:
        text += "  -- MISMATCH: the article states %s" % want
        if want_ids is not None:
            text += " (%s)" % want_ids
    RESULTS.append((ok, text))
    if not QUIET or not ok:
        print(("  " if ok else "! ") + text)


def note(text):
    if not QUIET:
        print("      note: " + text)


def head(text):
    if not QUIET:
        print("\n" + text)


# =========================================================================== the 63 coded methods
M = read("data/coded_methods.csv")
ID = [r["id"] for r in M]
by = {r["id"]: r for r in M}
sel = lambda f: [r["id"] for r in M if f(r)]

head("The roster of coded methods (data/coded_methods.csv)")
check("Section 2.1; supplement, roster", "coded methods", len(M), 63, ID,
      "L01-L08, V01-V04, S01-S07, J01-J06, C01-C06, T01-T12, R01-R07, Q01-Q05, P01-P08")
for prefix, n in zip("LVSJCTRQP", (8, 4, 7, 6, 6, 12, 7, 5, 8)):
    check("supplement, roster table", "identifiers with prefix %s" % prefix, len([i for i in ID if i[0] == prefix]), n)
check("supplement, roster", "coded from a direct reading of the full text", len(sel(lambda r: r["read_level"] == "full text")), 43)
check("supplement, roster", "read first through a tool that paraphrases page content",
      len(sel(lambda r: r["read_level"] != "full text")), 20, sel(lambda r: r["read_level"] != "full text"),
      "S01-S07, C01-C06, P02-P08")

head("Evidence design (Section 6.2; supplement, table of counts)")
assoc = sel(lambda r: r["design"] in ("D", "L"))
check("Section 6.2", "association on finished outputs only", len(assoc), 27, assoc,
      "L01-L08, V01-V04, S02-S05, S07, C03, T01-T03, T07, T09, R07, P04, P05, P08")
check("Section 6.2", "... of which detection", len(sel(lambda r: r["design"] == "D")), 26)
check("Section 6.2", "... of which localization", len(sel(lambda r: r["design"] == "L")), 1, sel(lambda r: r["design"] == "L"), "T07")
executed = sel(lambda r: r["design"] in ("Aa", "At"))
check("Section 6.2", "action executed against a baseline", len(executed), 34)
check("Section 6.2", "... on every instance", len(sel(lambda r: r["design"] == "Aa")), 7, sel(lambda r: r["design"] == "Aa"),
      "S01, S06, J01-J05")
check("supplement, table of counts", "... triggered by the signal", len(sel(lambda r: r["design"] == "At")), 27,
      sel(lambda r: r["design"] == "At"), "J06, C01, C02, C04-C06, T04, T08, T10-T12, R01-R06, Q01-Q05, P01-P03, P06, P07")
saved = sel(lambda r: r["design"] == "S")
check("Section 6.2", "alternative continuations from one saved state", len(saved), 2, saved, "T05, T06")
ACTION = executed + saved
check("Sections 2.1, 4.10 and 6.2", "action evaluations (34 + 2)", len(ACTION), 36)

head("The control: first coding and second reading (Sections 2.1, 4.10, 6.2; supplement, control assignments)")
first9 = sel(lambda r: r["control_first_coding"] == "R")
check("supplement, table of counts", "first coding: random policy at a matched rate, coverage or budget", len(first9), 9, first9,
      "T03, T05, T06, T10, R05, P01-P03, P06")
first8 = [i for i in first9 if i in ACTION]
check("Section 2.1; supplement", "... of them among the 36 action evaluations", len(first8), 8, first8,
      "T05, T06, T10, R05, P01-P03, P06")
check("supplement, control assignments", "... of them executing no action (the ninth)", len([i for i in first9 if i not in ACTION]), 1,
      [i for i in first9 if i not in ACTION], "T03")
for i in first9:
    assert by[i]["control_second_reading"], "the second reading is missing for " + i
assert all(not r["control_second_reading"] for r in M if r["id"] not in first9), "a method outside the nine carries a second reading"
R4 = sel(lambda r: r["control_second_reading"] == "R")
check("Sections 2.1, 4.10, 6.2, 7", "second reading: random policy matched on rate or cost", len(R4), 4, R4, "T10, P02, P03, P06")
check("supplement, table of counts", "... all four among the 36 action evaluations", len([i for i in R4 if i in ACTION]), 4)
M2 = sel(lambda r: r["control_second_reading"] == "M")
check("Sections 4.10, 6.2", "second reading: another matched comparator, not random", len(M2), 2, M2, "T06, R05")
N2 = sel(lambda r: r["control_second_reading"] == "n")
check("supplement, table of counts", "second reading: no matched control", len(N2), 2, N2, "T05, P01")
check("supplement, roster table", "second reading: random reference inside a metric, no action", len(sel(lambda r: r["control_second_reading"] == "r")), 1,
      sel(lambda r: r["control_second_reading"] == "r"), "T03")
changed = [i for i in first8 if by[i]["control_second_reading"] != "R"]
check("Section 2.1; supplement, control assignments", "control assignments on which the two readings differ", len(changed), 4, changed,
      "P01, T05, R05, T06")
check("Section 6.2", "action evaluations without a matched control (fixed policies, other signals or other methods)",
      len([i for i in ACTION if by[i]["control"] not in ("R", "M")]), 30)
fixed = [i for i in ACTION if by[i]["control"] == "F"]
check("supplement, table of counts", "of the 36: fixed policies only (always or never acting)", len(fixed), 13, fixed,
      "J06, C01, C05, T04, T08, R01-R04, R06, Q03-Q05")
other = [i for i in ACTION if by[i]["control"] == "other"]
check("supplement, table of counts", "of the 36: other methods as baselines only", len(other), 15, other,
      "S01, S06, J01-J05, C02, C04, C06, T11, T12, Q01, Q02, P07")
first_rungs = sorted(set(by[i]["rungs"].split(",")[0] for i in R4))
check("Section 7, gap G1", "rungs on which the four matched random policies were run (first coded rung of each)",
      ", ".join(first_rungs), "2, 7")
star = sel(lambda r: r["control_random_scorer_of_component"] == "yes")
check("supplement, roster table (asterisk)", "random scorer of one component, not a policy", len(star), 3, star, "S05, C01, C02")
for i in M:
    # the code the article uses is the second reading where there is one and the first coding elsewhere
    assert i["control"] == (i["control_second_reading"] or i["control_first_coding"]), i["id"]

head("Length, step count or the task alone as a competing predictor (Section 6.2)")
check("Section 6.2", "coded methods that compare their score with a predictor built from length, step count or the task alone",
      len(sel(lambda r: r["length_baseline"] == "yes")), 0)
part = sel(lambda r: r["length_baseline"] == "partial")
check("supplement, table of counts", "a length-normalized estimator or a length-controlled benchmark", len(part), 9, part,
      "L01, L04-L06, L08, V02, S02, S03, T02")

head("Methods evaluated on interactive agents (Section 6.2; supplement, table of counts)")
agent = sel(lambda r: r["interactive_agent"] == "yes")
check("Sections 2.1 and 6.2", "evaluated on interactive agents", len(agent), 17, agent, "J05, C05, T01-T08, R06, Q01-Q05, P06")
dec = [i for i in agent if i in ACTION]
check("Section 6.2", "... of the 17 executed a decision", len(dec), 13, dec, "J05, C05, T04-T06, T08, R06, Q01-Q05, P06")
check("supplement, table of counts", "... of the 17 association only", len([i for i in agent if i not in ACTION]), 4,
      [i for i in agent if i not in ACTION], "T01-T03, T07")
check("supplement, table of counts", "... of the 17, second reading: random policy matched on rate or cost",
      len([i for i in agent if by[i]["control"] == "R"]), 1, [i for i in agent if by[i]["control"] == "R"], "P06")
check("supplement, table of counts", "... of the 17, first coding: matched random policy and an executed decision",
      len([i for i in dec if by[i]["control_first_coding"] == "R"]), 3, [i for i in dec if by[i]["control_first_coding"] == "R"],
      "T05, T06, P06")
total = [i for i in agent if by[i]["cost_reported"] == "total"]
check("Section 6.2", "... of the 17 report the total cost beside a comparator's", len(total), 7, total,
      "T03, T04, T08, Q01, Q03, Q05, P06")
check("supplement, table of counts", "... of the 17 report a part of the cost", len([i for i in agent if by[i]["cost_reported"] == "part"]), 7,
      [i for i in agent if by[i]["cost_reported"] == "part"], "J05, C05, T05, T06, R06, Q02, Q04")
check("supplement, table of counts", "... of the 17 report no cost", len([i for i in agent if by[i]["cost_reported"] == "none"]), 3,
      [i for i in agent if by[i]["cost_reported"] == "none"], "T01, T02, T07")
both = [i for i in dec if i in total and by[i]["control"] == "R"]
check("Section 6.2", "... executed a decision against a matched random policy and report the total cost", len(both), 1, both, "P06")

# =========================================================================== later studies
L = read("data/later_studies.csv")
head("Studies read later, discussed but not coded (data/later_studies.csv)")
check("Section 2.1; supplement, record", "later studies", len(L), 87)
check("Section 2.1", "... read in full", len([r for r in L if r["read_level"] == "full text"]), 75)
check("supplement, record", "... read in the parts that bear on the question", len([r for r in L if r["read_level"] == "full text, parts only"]), 9)
check("supplement, record", "... read from the abstract", len([r for r in L if r["read_level"] == "abstract only"]), 3)
act = [r for r in L if r["action_evaluation"] == "yes"]
check("Section 4.10; supplement, roster", "later studies whose primary design executes an action", len(act), 33)
check("supplement, roster", "... as a live intervention", len([r for r in act if r["primary_design"] == "live_intervention"]), 26)
check("supplement, roster", "... as continuations from a saved state", len([r for r in act if r["primary_design"] == "paired_branches"]), 7)
yes = [r for r in act if r["control_random_matched"] == "yes"]
check("supplement, roster", "... coded as compared with a matched random policy", len(yes), 4, [r["id"] for r in yes])
none = [r for r in yes if r["random_reference_controls_no_action"] == "yes"]
check("Section 4.10", "... of these, a random reference that controls no action", len(none), 1, [r["id"] for r in none])
check("Section 4.10", "... of the 33 with no code for this control", len([r for r in act if r["control_random_matched"] == "not extracted"]), 7)
denom = len(ACTION) + len(act)
check("Section 4.10", "action evaluations, roster plus later studies", denom, 69)
check("Section 4.10", "matched random controls among them, counting every later code", len(R4) + len(yes), 8)
check("Section 4.10", "matched random controls among them, without the code that controls no action", len(R4) + len(yes) - len(none), 7)
pct = lambda a, b: int(round(100.0 * a / b))
check("supplement, roster", "share in the roster alone, per cent", pct(len(R4), len(ACTION)), 11)
check("supplement, roster", "share with the later studies, per cent, lower and upper",
      "%d to %d" % (pct(len(R4) + len(yes) - len(none), denom), pct(len(R4) + len(yes), denom)), "10 to 12")
ly = [r for r in L if r["length_baseline"] == "yes"]
lp = [r for r in L if r["length_baseline"] == "partial"]
check("Section 6.2", "later studies that compared their score with a predictor built from length, step count or the task alone", len(ly), 11)
check("supplement, counts", "... further later studies that did so in part", len(lp), 4)
check("supplement, counts", "... of these fifteen in the roster", len([r for r in ly + lp if r["id"] in by]), 0)

# =========================================================================== figure of families against rungs
F = read("data/figure5_cells.csv")
head("The studies behind the cells of the figure of families against rungs (data/figure5_cells.csv)")
cells = {}
for r in F:
    cells.setdefault((r["family"], r["rung"]), []).append(r)
check("supplement, roster", "cells of the figure", len(cells), 27)
ORDER = "RMEND"
for key, rows in cells.items():
    best = min(rows, key=lambda r: ORDER.index(r["study_mark"]))["study_mark"]
    assert best == rows[0]["cell_mark"], "cell %s: the mark %s is not the best mark of its studies (%s)" % (key, rows[0]["cell_mark"], best)
ctl = sorted(k for k, rows in cells.items() if rows[0]["cell_mark"] in ("R", "M"))
check("supplement, studies behind the cells", "cells with a control mark (R or M)", len(ctl), 4, ["%s at rung %s" % k for k in ctl])
cm = sorted(set(r["coded_method_id"] for r in F if r["study_mark"] in ("R", "M") and r["coded_method_id"]))
check("supplement, studies behind the cells", "coded methods on which these cells rest", len(cm), 5, cm, "T10, P06, R05, P02, P03")
check("supplement, studies behind the cells", "later studies with a control mark",
      len([r for r in F if r["study_mark"] in ("R", "M") and r["kind"] == "later study"]), 0)
check("supplement, studies behind the cells", "mark of the conformal cell at rung 6", cells[("Cf", "6")][0]["cell_mark"], "E")
incell = set(r["coded_method_id"] for r in F if r["coded_method_id"])
absent = [i for i in expand("S01, S06, J01-J05, T05, T06, P08") if i in incell]
check("supplement, studies behind the cells",
      "of the methods named as having no cell (S01, S06, J01-J05, T05, T06, P08), those found in a cell", len(absent), 0)
for r in F:
    if r["coded_method_id"]:
        assert r["coded_method_id"] in by, r["coded_method_id"]
    if r["later_study_id"]:
        assert r["later_study_id"] in set(x["id"] for x in L), r["later_study_id"]

# =========================================================================== benchmarks
B = read("data/benchmarks_audit.csv")
BL = read("data/benchmarks_audit_labels.csv")
LB = read("data/later_benchmarks.csv")
head("The benchmark audit (data/benchmarks_audit.csv, data/benchmarks_audit_labels.csv, data/later_benchmarks.csv)")
check("Section 6.1", "benchmarks checked against their official evaluator code or data", len(B), 14)
succ = [r["name"] for r in B if r["article_success"] == "shipped"]
check("Sections 6.1 and 7", "... label final success", len(succ), 13)
check("Section 6.1", "... label final success, in the audit record (label emitted by the evaluator)",
      len([r for r in B if r["label_final_success"] == "N"]), 13)
canrun = [r["name"] for r in B if "I" in r["article_supports"]]
check("Section 6.1", "... can execute and score a changed policy", len(canrun), 11)
first = [r["name"] for r in B if r["first_audit_outcome_improvement"].startswith("yes")]
if sorted(first) != sorted(canrun):
    note("the first audit graded %d by rule; the article leaves out %s (see data/README.md)"
         % (len(first), ", ".join(sorted(set(first) - set(canrun)))))
replay = [r["name"] for r in B if r["article_action"] == "replay"]
check("Section 6.1; supplement, agenda", "... let an analyst rebuild a state inside a run and branch from it", len(replay), 8)
check("Section 6.1", "... the same in the audit record (replay or branching derivable under a stated rule)",
      len([r for r in B if r["label_replay_or_branching"] == "D"]), 8)
check("Section 6.1", "... ship a ground-truth label for each step (emitted by the evaluator, not by a model judge)",
      len([r for r in B if r["label_step_correctness_or_fault_onset"] == "N"]), 0)
check("Section 6.1", "... ship the outcome of a branch not run", len([r for r in B if r["label_replay_or_branching"] == "N"]), 0)
check("supplement, benchmarks", "... label whether a harm can be reversed",
      len([r for r in B if r["label_harm_timing_or_reversibility"] in ("N", "M")]), 0)
check("supplement, benchmarks", "... provide a log of tool calls", len([r for r in B if r["label_tool_arguments_and_results"] == "N"]), 8)
check("supplement, benchmarks", "... whose paper was read from the abstract only",
      len([r for r in B if "paper abstract only" in r["what_was_read"]]), 5,
      sorted(r["name"] for r in B if "paper abstract only" in r["what_was_read"]))
kinds = sorted(set(r["label"] for r in BL))
check("supplement, benchmarks", "kinds of label looked for", len(kinds), 10)
check("supplement, benchmarks", "entries of the audit (14 benchmarks x 10 kinds of label)", len(BL), 140)
for name, n in (("native", 35), ("derivable", 33), ("manual", 3), ("later_study", 1), ("unavailable", 68)):
    what = {"native": "emitted by the evaluator as released", "derivable": "derivable under a rule that the record states",
            "manual": "made by human annotators", "later_study": "from a later study only", "unavailable": "absent"}[name]
    check("supplement, benchmarks", "... entries: " + what, len([r for r in BL if r["availability"] == name]), n)
code = {"native": "N", "derivable": "D", "manual": "M", "later_study": "L", "unavailable": "-"}
bb = {r["id"]: r for r in B}
for r in BL:
    assert bb[r["id"]]["label_" + r["label"]].replace("(j)", "") == code[r["availability"]], (r["id"], r["label"])
low = [r for r in LB if r["listed_in"] in ("article", "article and supplement")]
check("Section 6.1", "later releases read in the paper and the release only (lower block of the article's table)", len(low), 3)
check("Sections 6.1 and 7", "... that ship executed outcomes of two actions from shared saved states",
      len([r for r in low if r["article_action"] == "paired"]), 1, [r["name"] for r in low if r["article_action"] == "paired"])
human = [r["name"] for r in B + low if r["article_step"] == "shipped"]
check("Section 6.1", "log corpora with human labels below the run (audited and later)", len(human), 3, sorted(human))
check("Section 6.1", "... of which execute anything", len([r for r in B + low if r["article_step"] == "shipped" and r["article_action"] != "none"]), 0)
sup = [r for r in LB if r["listed_in"] in ("supplement", "article and supplement")]
check("supplement, benchmarks", "later benchmarks in the supplement's table", len(sup), 11)
check("supplement, benchmarks", "... that the article's table does not list", len([r for r in sup if r["listed_in"] == "supplement"]), 10)
check("supplement, benchmarks", "... corpora that mark the faulty step", len([r for r in sup if r["supplement_L"] == "shipped"]), 4)
check("supplement, benchmarks", "... environments that execute an alternative", len([r for r in sup if r["supplement_I"] == "shipped"]), 7)
check("supplement, benchmarks", "... of these seven with a shipped label of the faulty step",
      len([r for r in sup if r["supplement_I"] == "shipped" and r["supplement_L"] == "shipped"]), 0)
check("supplement, benchmarks", "... that support a comparison after cost as released",
      len([r for r in sup if r["supplement_Cost"] == "shipped"]), 1, [r["name"] for r in sup if r["supplement_Cost"] == "shipped"])

# =========================================================================== the logged search of 13 November 2026
Q = read("search/queries_2026-11-13.csv")
C = read("search/candidates_2026-11-13.csv")
head("The logged search of 13 November 2026 (search/)")
check("supplement, record", "queries issued", len(Q), 64)
late = [r for r in Q if r["date"] != "2026-11-13"]
if late:
    note("%d of the 64 rows (known-item lookups) carry the date %s in the log" % (len(late), late[0]["date"]))
check("supplement, record", "works opened", len(C), 88)
inc = [r for r in C if r["decision"] == "include"]
check("Section 2.1; supplement, record", "works included", len(inc), 68)
check("supplement, record", "... read in full", len([r for r in inc if r["read_level"] == "full text"]), 61)
check("supplement, record", "... read from the abstract", len([r for r in inc if r["read_level"] == "abstract only"]), 7)

# =========================================================================== the check after the cutoff (NeurIPS 2026)
NS = read("search/neurips2026_title_screen.csv")
NA = read("data/neurips2026_additions.csv")
head("The check of the NeurIPS 2026 programme, 13 and 14 December 2026, after the cutoff (search/, data/)")
AG, SO = "agent, multi-agent system or action on a signal", "single-output estimator or its evaluation"
check("supplement, record", "accepted papers with 'uncertain' in the title", len(NS), 109)
check("supplement, record", "... included on 18 November from the abstract",
      len([r for r in NS if r["status_before_the_check"].startswith("included on 2026-11-18")]), 5)
check("supplement, record", "... seen on 19 November and not included",
      len([r for r in NS if r["status_before_the_check"].startswith("seen on 2026-11-19")]), 1)
check("supplement, record", "... in the logs of the original corpus only",
      len([r for r in NS if r["status_before_the_check"].startswith("in the logs")]), 2)
check("supplement, record", "... not seen before", len([r for r in NS if r["status_before_the_check"] == "not seen"]), 101)
check("supplement, record", "... on an agent, a multi-agent system or an action on a signal", len([r for r in NS if r["class"] == AG]), 12)
check("supplement, record", "... on a single-output estimator or its evaluation", len([r for r in NS if r["class"] == SO]), 20)
check("supplement, record", "... in other fields", len([r for r in NS if r["class"] == "other field"]), 77)
full = [r for r in NS if r["read_in_full_december_2026"] == "yes"]
check("Section 2.1; supplement, record", "read in full after the cutoff", len(full), 12)
check("Section 2.1", "... held until then from the abstract",
      len([r for r in full if r["status_before_the_check"].startswith("included on 2026-11-18")]), 4)
check("supplement, record", "... of the 12 on agents or actions", len([r for r in full if r["class"] == AG]), 11)
check("supplement, record", "... of the 20 on single-output estimators", len([r for r in full if r["class"] == SO]), 1)
check("supplement, record", "of the 12, not read (no arXiv version)", len([r for r in NS if r["class"] == AG and r["read_in_full_december_2026"] == "no"]), 1)
papers = [r for r in NA if r["role"] == "NeurIPS 2026 paper"]
check("Section 2.1; supplement, record", "rows of the additions table that are NeurIPS 2026 papers", len(papers), 12)
check("supplement, record", "... read on 13 December (supplement tables of the first round)", len([r for r in papers if r["supplement_table"] != "S31"]), 8)
check("supplement, record", "... read on 14 December (supplement table of the second round)", len([r for r in papers if r["supplement_table"] == "S31"]), 4)
check("supplement, record", "... each with its row in the title screen",
      len(set(r["bibtex_key"] for r in papers) & set(r["bibtex_key"] for r in full)), 12)
check("Section 2.1; supplement, record", "baselines of SAUCE and UMPIRE added", len(NA) - len(papers), 4)
check("supplement, record", "additions read in full", len([r for r in NA if r["read_level"] == "full text"]), 16)
trig = [r for r in NA if r["design"].split("; ")[-1] == "At" or r["design"] == "At"]
check("supplement, record", "additions that execute an action triggered by the signal", len(trig), 4,
      [r["id"] for r in trig])
check("supplement, record", "... in the first round, both against fixed policies only",
      len([r for r in trig if r["supplement_table"] != "S31"]), 2)
check("supplement, record", "... in the second round, neither a language agent with tools",
      len([r for r in trig if r["supplement_table"] == "S31" and r["interactive_agent"] != "yes"]), 2)
check("supplement, record", "additions with a matched random control that can be verified", len([r for r in NA if r["random_control_matched"] == "yes"]), 0)
check("Section 3.7; supplement, record", "additions whose authors state a random arm at the same budget",
      len([r for r in NA if r["random_control_matched"].startswith("stated by the authors")]), 1)

# =========================================================================== summary
bad = [t for ok, t in RESULTS if not ok]
print("\n%d counts recomputed: %d match the article, %d do not." % (len(RESULTS), len(RESULTS) - len(bad), len(bad)))
if bad:
    sys.exit(1)
