# Illustrative evaluation on logged runs (Section 6.3)

Section 6.3 of the survey tries its own evaluation rules on public logged runs, without a model call. The question is whether token probabilities tell a failed run from a successful one better than the length of the run.

`illustrative_eval.py` produces every number, table row and figure of that section and of the supplement's section "Illustrative Evaluation: Full Results". It reads JSON and JSONL files only. It calls no model, needs no GPU and executes no code from the dataset.

## What the section shows

On these runs and for these scores:

1. Sum-NLL (the summed negative log-likelihood of the tokens) does not beat a count of generated tokens. Over five cells of agent and domain the difference in AUROC, Sum-NLL minus Tokens, is -0.02 [-0.05, +0.01], and Mean-NLL averages 0.50 [0.44, 0.56].
2. Runs that the simulated customer ended pull the retail cells below chance. In 96 runs it confirmed and ended the conversation in one message, before the agent could act; 94 of these count as failed.
3. Pooling domains reverses a length score when the longest runs come from the easiest domain. Kimi-K2.5 succeeds in 0.96 of its telecom runs, its longest, and its pooled Tokens score is 0.36 [0.30, 0.43].
4. No score separates the runs at the first state-changing call: ten scores average 0.45 to 0.57 over cells, and every interval includes 0.5.

The article's conclusion from this: a run-level score should be reported beside a token count, per domain and at the point of action, with the tokens it covers named.

## The data

The runs are the dataset [`changdae/tau2-uq-artifacts`](https://huggingface.co/datasets/changdae/tau2-uq-artifacts) on the Hugging Face Hub: 556 runs on τ²-bench, GPT-4.1 and Kimi-K2.5 each run once on 278 tasks from three domains, with token log-probabilities. The dataset was released by the authors of "Uncertainty Quantification in LLM Agents: Foundations, Emerging Challenges, and Opportunities" (Oh et al., ACL 2026, <https://doi.org/10.18653/v1/2026.acl-long.738>). Its dataset card gives the licence as MIT. The data are theirs and are **not** copied into this repository.

The script is pinned to revision `824d9ec3b53067cb65153fed7c6bbc3815f7e2bb` of the dataset. It reads 562 files (about 1.7 GB): `trajectories/*.json` and `logprobs/<config>/*.jsonl`. `results/data_manifest.tsv` lists the size and SHA-256 of each.

`results/runs.csv` and `results/prefix.csv` hold one row per run with the scores that the script extracted from the dataset. With them the stages `analyze`, `figures` and `check` run without the download.

## How to run it

```
pip install -r requirements.txt

# 1. get the pinned revision (either line)
python illustrative_eval.py fetch --data DATA
huggingface-cli download changdae/tau2-uq-artifacts --repo-type dataset \
    --revision 824d9ec3b53067cb65153fed7c6bbc3815f7e2bb \
    --include "trajectories/*" "logprobs/*" --local-dir DATA

# 2. run everything into a new folder and compare with the stored results
python illustrative_eval.py all --data DATA --out rerun --fig rerun/figures
python illustrative_eval.py compare --out rerun --ref results
```

`DATA` can also be given in the environment variable `TAU2_UQ_DATA`. On a multi-core CPU the whole run took about one minute (32 worker processes, no GPU). `compare` reports, file by file, whether the rerun equals the stored results, and `check` (part of `all`) compares 35 numbers that the article states with the results.

Without the download:

```
python illustrative_eval.py analyze --out results     # rewrites results.json and the three CSV tables from runs.csv
python illustrative_eval.py check   --out results
```

The intervals are 95% percentile intervals from 2,000 bootstrap resamples (seed 20261120). The point values use no random numbers. numpy does not promise the same random stream in every version, so with another version the ends of an interval can move slightly.

## Files

| File | What it holds |
|---|---|
| `illustrative_eval.py` | The script |
| `requirements.txt` | The packages it imports |
| `results/table_main.csv` | AUROC with intervals for the six scores of the article's Table 10, with all runs and without the runs that the simulated customer ended |
| `results/numbers_in_article.csv` | The numbers that Section 6.3 states, each with the value recomputed from `results.json` |
| `results/results_all_scores.csv` | AUROC and AUARC of every score in every group, both settings |
| `results/results_first_state_changing_call.csv` | The scores at the first state-changing call |
| `results/results.json` | All results, with the settings of the run |
| `results/runs.csv`, `results/prefix.csv` | One row per run: the extracted scores for the whole run and at the first state-changing call |
| `results/extraction_report.json` | How many messages and tokens of each cell carry probabilities |
| `results/data_manifest.tsv` | Size and SHA-256 of the 562 data files |
| `figures/eval_main.pdf` | Figure 6 of the article |
| `figures/eval_supp_*.pdf` | The further figures that the script draws |

## Caveats

These are the article's and the supplement's own.

- The analysis is exploratory: the scores and settings were chosen after the logs had been inspected.
- Each agent ran each task once, so no score can be tested within a task.
- GPT-4.1 logged a probability for chat text only, 77% of its tokens. Its 1,320 turns that only call a tool enter no likelihood score, while Tokens still counts them. Its rows therefore do not test a score of action tokens.
- Kimi-K2.5 also plays the simulated customer in every run.
- The two agents are resampled independently, so no comparison between the agents is made.
- The runs that the simulated customer ended are found by a rule on the text alone, without the outcome. The rule was not validated by hand for every run.
- The mean of five cells leaves out Kimi-K2.5 on telecom, which has four failed runs.
- The scores of a call's own tokens rest on 75 runs of Kimi-K2.5, and a modest signal cannot be excluded.
- Nothing was executed. The result concerns these scores on these runs.
