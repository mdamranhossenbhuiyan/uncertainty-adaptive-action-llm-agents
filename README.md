# A Survey of Uncertainty Estimation and Adaptive Action in LLM Agents

Companion repository of the survey article of that title (anonymous submission, under review).

## What the survey is

LLM agents reason, call tools, keep memory and delegate work over many steps. An uncertainty signal is useful to them only if it arrives while a better action is still possible. The survey asks three questions:

1. Can an agent recognize uncertainty early enough to change its next action?
2. Which estimation methods support which decisions?
3. What evidence shows that acting on uncertainty improves outcomes?

It organizes the field into five sources of uncertainty (model, reasoning, tool, environment and delegation, with memory as a carrier), six families of estimators and a Policy Ladder of nine actions. Its central claim is an audit of evidence: it records, method by method, whether the step from signal to action was tested, against which baseline and at what cost.

![Taxonomy of the survey: where uncertainty enters an LLM agent, how it is measured and what the agent can do about it](figures/taxonomy.png)

*The taxonomy of the survey (Figure 2 of the article). The numbers in brackets are references of the article; [`papers/README.md`](papers/README.md) lists the works leaf by leaf.*

## What this repository is for

- **Check the counts.** The coded tables behind every count of the audit are here, with a script that recomputes them.
- **Reuse the schema.** The reporting schema of the article's Table 3 is a checklist that authors of new methods can fill in.
- **Reuse the protocols.** The research agenda, seven ranked gaps and ten protocols, is in one file.
- **Rerun the illustrative evaluation.** One script reproduces Section 6.3 from public logged runs, on a CPU.
- **Find the papers.** The paper list follows the taxonomy; the tables carry a link for every method and study.

## Headline counts

```
python scripts/check_counts.py
```

The script needs only Python 3. It recomputes each count below, and about 125 in all, from `data/` and `search/`, prints each with the place where the article states it, and stops with an error if one does not match.

- The roster has **63 coded methods**. **27** show only an association on finished outputs (26 detection, one localization). **34** execute an action against a baseline, seven of them on every instance. **2** run alternative continuations from one saved state.
- Of these **36 action evaluations**, **4** compared the signal with a random policy matched on rate or cost (AutoMix, Hybrid LLM, ReDAct, MUR) and **2** with another matched comparator (ProbeCal, SURE-Act). The other 30 use fixed policies, other signals or other methods.
- The first coding had marked eight such controls. A second reading of the eight papers kept four, reclassified two and found no matched control in two (FrugalGPT, VoS). The data keep both readings; the article uses the second.
- **17** of the 63 were evaluated on interactive agents: 13 executed a decision, seven report the total cost beside a comparator's, and one did both against a matched random policy (ReDAct).
- **None** of the 63 compares its score with a predictor built from length or step count alone.
- Adding the 33 later studies coded as executing an action gives **seven or eight** such controls in **69**.
- Of **14 benchmarks** checked against their evaluator code or data, 13 label final success, 11 can execute and score a changed policy, and 8 let an analyst rebuild a state inside a run and branch from it. None ships a ground-truth label for each step or the outcome of a branch not run.

- **After the cutoff.** A check of the NeurIPS 2026 programme on 13 December 2026 found 109 accepted papers with "uncertain" in the title. Twelve were read in full, eight on 13 December and four on 14 December, with four baselines of two of them (SAUCE and UMPIRE). Four of the sixteen execute an action that the signal triggers. One of these, a memory for robots and not a language agent, states a random arm at the same budget without the queries per arm; none has a matched random control that can be verified. The sixteen are a dated set of their own, so **no count above changes**. See [`data/neurips2026_additions.csv`](data/neurips2026_additions.csv) and [`search/neurips2026_title_screen.csv`](search/neurips2026_title_screen.csv).

**Read the limits first.** The 63 methods are a selected roster, so the counts describe this roster and not the literature. One screener made a single pass per search, the coding and both checks used an AI research assistant, the second reading of the control assignments was made by an AI reader and not by a second person, and no second human reader has read the corpus or the control assignments. [`data/README.md`](data/README.md) states the limits in the article's words.

## Map of the folders

| Path | What it holds |
|---|---|
| [`data/`](data/) | The coded tables and their dictionary: the 63 methods with both readings of the control, the 87 later studies, the benchmark audit, the studies behind the figure of families against rungs, and the sixteen works read after the cutoff |
| [`scripts/check_counts.py`](scripts/check_counts.py) | Recomputes the counts of the article from the tables |
| [`search/`](search/) | The search record: counts per search, the logged queries and screened works of the search of 13 November 2026, and the title screen of the NeurIPS 2026 programme of 13 December 2026 |
| [`evaluation/`](evaluation/) | The illustrative evaluation of Section 6.3: script, stored results, figures |
| [`checklist/schema_checklist.md`](checklist/schema_checklist.md) | The reporting schema of Table 3 as a fill-in checklist |
| [`protocols/protocols.md`](protocols/protocols.md) | Gaps G1 to G7 and Protocols A to J |
| [`papers/README.md`](papers/README.md) | The paper list, grouped as the taxonomy groups it |
| [`figures/taxonomy.png`](figures/taxonomy.png) | The taxonomy figure |
| [`.github/ISSUE_TEMPLATE/add-a-paper.md`](.github/ISSUE_TEMPLATE/add-a-paper.md) | A form for proposing a paper, with the fields of the schema |

The article and its supplement are not in this repository.

## Paper list

[`papers/README.md`](papers/README.md) lists the works of the taxonomy figure under its 23 leaves, each with title, year and link. The 63 coded methods are in [`data/coded_methods.csv`](data/coded_methods.csv) and the studies read later in [`data/later_studies.csv`](data/later_studies.csv), both with links.

## Adding a paper

Open an issue with the "Add a paper" form. It asks for the fields of the schema, so that a new method can be coded like the 63.

## How to cite

The article is under review. The citation will be added here when it is available.

## Licence

- The scripts are under the MIT License: see [`LICENSE`](LICENSE).
- The data, the checklist and the protocols are under the Creative Commons Attribution 4.0 International License (CC BY 4.0): see [`LICENSE-DATA`](LICENSE-DATA), which names the folders. The taxonomy figure is reproduced from the article and is not covered by it.
- The illustrative evaluation reads the dataset `changdae/tau2-uq-artifacts`, which belongs to its authors, is MIT-licensed per its dataset card and is not copied here.
