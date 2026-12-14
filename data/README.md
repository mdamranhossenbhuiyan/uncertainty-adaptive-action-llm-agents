# Data dictionary

These files hold the evidence behind the counts of the survey. `python scripts/check_counts.py` recomputes every count from them.

| File | Rows | What it holds |
|---|---|---|
| `coded_methods.csv` | 63 | The roster: one row per coded method, with the first coding and the second reading of the control |
| `later_studies.csv` | 87 | Studies read later, which the article discusses but does not code |
| `abstract_only_register.csv` | 27 | Works known to the project from the abstract only |
| `benchmarks_audit.csv` | 14 | The benchmarks checked against their official evaluator code or data |
| `benchmarks_audit_labels.csv` | 140 | The audit entries: 14 benchmarks by 10 kinds of label |
| `later_benchmarks.csv` | 13 | Later benchmarks, read from the paper or the release and not audited |
| `figure5_cells.csv` | 76 | The studies behind each of the 27 cells of the figure of estimator families against rungs |

All files are UTF-8, comma-separated, with a header row. An empty cell means "does not apply". The words `not coded`, `not reported` and `not extracted` are values: the field exists but was not coded, the paper does not report it, or the reading did not extract it.

## Limits

Read these before using a count. They are the article's own statements (Section 2.1):

> The 63 coded methods are the 60 method papers that the base manuscript discussed by name and three added in November, each coded from its full text on the schema of Table 3.

> They describe this roster, so four matched random controls among the 36 action evaluations are not an estimate of how common such controls are in the literature.

> ... an AI reader, not a second person, re-read the eight action evaluations first coded with a matched random control. It agreed on 36 of 40 values, and all four disagreements concern the control, which four methods ran.

> One screener made a single pass per search, coding and both checks used an AI research assistant, and no second human reader has read the corpus or the control assignments.

What follows from them for these files:

- The roster is selected, not sampled. Its counts describe the 63 methods and not the literature.
- The control assignments of the eight methods read twice carry both readings. Those of the other 54 methods rest on the first coding alone (supplement).
- The codes of the later studies rest on one reading without a second pass (Section 4.10).
- Twenty of the 63 methods (S01 to S07, C01 to C06, P02 to P08) were first read through a tool that paraphrases page content, and were read again later. Check a locator in these rows against the paper before quoting it.
- The benchmark audit could not be completed everywhere (supplement): the evaluator code of AgentBench was read in part, the GAIA dataset is gated and its rows were not opened, and for WebArena, OSWorld, BFCL V4, ToolBeHonest and AgentBench the paper was read from the abstract only, so their entries rest on the code.

## Codes

| Code | Where | Meaning |
|---|---|---|
| L, V, S, J, C, T, R, Q, P | first letter of `id` | Group of the method: L logit, parameter and hidden-state scores (8 methods); V verbalized confidence (4); S sampling and consistency (7); J judges and verifiers (6); C conformal procedures (6); T trajectory-level and agent methods (12); R retrieval and tool use (7); Q questions to the user (5); P routing, abstention and other policies (8) |
| N..., arXiv:... | `id` of a later study | Search identifier of a study read later; such a study is not among the 63 |
| Lg, Vb, Sa, Vf, Cf, Rw | `family` | Estimator family: Lg logit, parameter or hidden state; Vb verbalized; Sa sampling; Vf verifier or judge; Cf conformal; Rw reward model. `none`: no family (T07) |
| D | `design` | Detection: an association of the signal with outcomes on finished outputs |
| L | `design` | Localization: an association on finished outputs that names where the fault lies |
| Aa | `design` | An action executed on every instance; this shows the effect of the action, not of the signal |
| At | `design` | An action triggered by the signal and executed against a baseline |
| S | `design` | Alternative continuations run from one saved state |
| R | `control*` | A random policy matched on rate or cost |
| M | `control*` | Another matched comparator without the signal, not random |
| n | `control*` | No matched control (second reading) |
| r | `control*` | A random reference inside a metric, with no action |
| F | `control*` | Fixed policies such as always or never acting |
| other | `control*` | Other methods as baselines only |
| 1 to 9 | `rungs`, `rung` | Rungs of the Policy Ladder: 1 proceed, 2 additional computation, 3 retrieval, 4 internal verification, 5 tool-use control and critique, 6 clarification, 7 cascading and routing, 8 abstention, 9 human deferral |
| R, M, E, N, D | `cell_mark`, `study_mark` | Marks of the figure of families against rungs: R the signal beat a random policy matched on rate or cost; M it beat another matched comparator without the signal; E an action was executed and did better than not acting, a fixed policy or the named baseline; N executed, no gain; D detection or replay only |
| N, D, M, L, - | `label_*` | Availability of a label in a benchmark: N emitted by the evaluator as released; D derivable under a rule that the record states; M made by human annotators; L from a later study only; - absent. `N(j)`: emitted, but by a model judge |
| shipped, rule_or_judge, absent | `article_*`, `supplement_*` | The marks of the article's and the supplement's benchmark tables: shipped; only under an analyst's rule or from a model judge; absent |
| P, L, I | `article_supports` | What a benchmark supports: P failure prediction, L localization, I evaluation of an intervention; in parentheses, only from milestones or rule-or-judge labels |
| reset, replay, paired | `article_action` | reset: a changed policy can be run from the start of a task; replay: the analyst can also rebuild a state inside a run and branch; paired: outcomes of two actions from one saved state are released |

The article's method table also marks evidence per group of methods: D detection, L localization, O outcome of an executed action against a baseline, S selection (against R, M or another rule), V net value. Per method, D and L are the `design` codes above and O corresponds to the designs Aa, At and S. S and V are judgements made per group in the article and are not coded per method here.

## `coded_methods.csv`

Source: the first coding sheet of the 63 methods, with the second reading of the control (27 November 2026) and the family, design and control codes of the supplement's roster table added.

| Column | Meaning |
|---|---|
| `id` | Roster identifier (L01 to P08) |
| `method` | Name of the method |
| `title`, `url`, `url_alt` | Title and link of the paper as read; a second link where the sheet gives one. S02 covers two papers |
| `authors`, `year` | First author with "et al." and the year of the supplement's roster table |
| `bibtex_key` | Citation key of the article's reference list |
| `venue_and_version_read` | Venue, and the version that was read |
| `read_level` | `full text`, or `full text, first through a tool that paraphrases page content` |
| `setting` | Setting of the evaluation as coded |
| `interactive_agent` | `yes` if the method was evaluated on an interactive agent |
| `prediction_target` | What the score predicts or decides |
| `uncertainty_source` | Source of uncertainty as coded |
| `signal_and_access` | The observable signal and the access to model and data that it needs |
| `family` | The article's estimator family (codes above) |
| `family_first_coding` | Families as listed in the first coding sheet, which may list several and uses "trajectory-level" as a level of aggregation |
| `timing` | Horizon of the score, the checkpoint at which it exists, and the continuation that it assumes |
| `calibration` | Calibration procedure and data |
| `actions_available_and_tested` | Actions still available at the checkpoint, and the actions tested |
| `rungs` | Rungs coded, the first being the action that the signal decides |
| `rung_decided_by` | `signal`, `always` (applied to every instance) or `none`. With `none` and a rung listed, the rung was scored after the fact and not executed |
| `benchmark` | Benchmark and setting detail |
| `design` | Evidence design (codes above) |
| `evidence_design_note` | The sheet's description of the design |
| `baselines` | Baselines of the paper |
| `control_first_coding` | Control by the first coding: R if the sheet marked a random policy at a matched rate, coverage or budget; else F if it marked a fixed policy; else `other` |
| `control_first_coding_random` | The sheet's field for a random policy at a matched rate: `yes`, `no`, or `partial` (a random scorer of one component, not a policy) |
| `control_first_coding_fixed_policy` | The sheet's field for always or never acting: `yes` or `no`. The code does not separate the two |
| `control_random_scorer_of_component` | `yes` for the three methods with `partial` above (the asterisk of the supplement's roster table) |
| `control_second_reading` | Control by the second reading, for the nine methods read twice: R, M, n or r. Empty for the other 54 |
| `control_second_reading_comparator`, `..._matched_on`, `..._not_matched` | What the second reading found: the comparator, what was matched, and what was not matched or not reported |
| `control` | **The code the article uses**: the second reading where there is one, the first coding elsewhere |
| `length_baseline` | Whether the paper compares its score with a predictor built from length, step count or the task alone: `no`, or `partial` (only a length-normalized estimator or a length-controlled benchmark). No method has `yes` |
| `random_or_length_baseline_note` | The first coding's extracted remark on random, matched or length baselines of the paper (free text). For the nine methods read twice, the columns of the second reading hold |
| `evidence_detection` | `yes` if the signal was scored against outcomes on completed outputs; else `not coded` |
| `evidence_intervention` | `yes`: a signal or learned value decided an executed action; `partial`: the action was applied to every instance, or a score selects among completed candidates; `no`: no action executed |
| `measured_outcomes`, `headline_result`, `limitations` | As coded from the paper |
| `cost_note` | The sheet's free-text cost cell |
| `cost_reported` | For the 17 methods on interactive agents only: `total` (the total cost beside a comparator's), `part` or `none`. Empty for the other 46 |

Notes on this file:

- `[inferred]` marks a cell or a clause that the coder inferred and the paper does not state.
- Locators such as "(Section 4.2; Table 1)" point into the version named in `venue_and_version_read`.
- Model names in the cells are the models that the cited papers evaluated.
- `cost_reported` is not a coded field of the sheet: one coder assigned it from the free-text cost cell, and it was not read a second time (supplement). The supplement gives it for the 17 methods on interactive agents, and so does this file.
- The family of P08 and the design of T07 were assigned by hand, the coding sheet having no code for them (supplement).

## `later_studies.csv`

Source: the sheet of the 87 studies read on 18 November 2026 against written protocols. The article discusses these studies and does not code them on the schema, so this file gives their identity, how deeply each was read, and only the fields behind three statements of the article: the sensitivity count of Section 4.10, the count of later studies with a length baseline (Section 6.2), and the reading depth (Section 2.1).

| Column | Meaning |
|---|---|
| `id`, `other_ids` | Search identifier; further identifiers of the same study |
| `short_name`, `title`, `authors`, `year`, `url` | Identity of the study |
| `venue_and_version_read` | Venue, and the version that was read |
| `bibtex_key` | Citation key of the article's reference list, where the study has an entry |
| `read_level`, `read_level_detail` | `full text`, `full text, parts only` (with the parts read) or `abstract only` |
| `primary_design` | Primary evidence design as coded: `association`, `live_intervention`, `paired_branches`, `replay`, `fixed_input_comparison`, `not_applicable`, `not extracted` |
| `action_evaluation` | `yes` if the primary design is `live_intervention` or `paired_branches`. These 33 are the later action evaluations of the sensitivity count |
| `control_random_matched` | Coded comparison with a random policy at a matched rate: `yes`, `partial`, `no`, `not extracted`, `not applicable` |
| `control_random_matched_note` | For the studies coded `yes`: what the control is |
| `random_reference_controls_no_action` | `yes` for the one later code whose random reference controls no action |
| `length_baseline` | Coded comparison with a predictor built from length, step count or the task alone: `yes`, `partial`, `no`, `not extracted`, `not applicable` |

The sensitivity count ("seven or eight such controls in 69") is: 36 action evaluations of the roster plus 33 later ones; four matched random controls in the roster (second reading) plus four later codes, or three if the code that controls no action is set aside. The later codes rest on one reading without a second pass, and for seven of the 33 the field was not extracted.

## `neurips2026_additions.csv`

Source: the reading notes of the check made on 13 and 14 December 2026, after the cutoff of 19 November (supplement, record section; `../search/neurips2026_title_screen.csv` holds the 109 titles screened). Sixteen works, each read in full: twelve NeurIPS 2026 papers with "uncertainty" in the title (D01 to D08 read on 13 December, D13 to D16 on 14 December), and four baselines of SAUCE and UMPIRE that the survey did not hold (D09 to D12). The four papers of the second round are not language agents that call tools: two robot systems, an explorer of desktop applications and a single model that answers questions. The article discusses them where they belong and counts none of them: they are not among the 63 coded methods or the 87 later studies, and no count of the article changes. The reading was made once, by an AI reader.

| Column | Meaning |
|---|---|
| `id` | D01 to D16 |
| `role` | `NeurIPS 2026 paper`, or which paper's baseline the work is |
| `short_name`, `title`, `authors`, `year`, `venue`, `url`, `bibtex_key` | Identity of the work |
| `version_read` | The version that was read. All twelve NeurIPS papers were read in their arXiv versions; the proceedings versions were not available to an automated request |
| `read_level` | Always `full text` |
| `setting`, `interactive_agent` | Models and data; whether the evaluation is on an interactive language agent (`no language agent` where another kind of system acts in an environment) |
| `source`, `source_is_inferred` | Source of uncertainty in the survey's terms. No paper uses the survey's taxonomy, so every source is the reader's assignment (`yes`) |
| `family`, `rungs`, `design`, `control` | The codes of the roster (see Codes above), with words where no code fits |
| `action_triggered_by_signal_executed` | `yes` where an action that the signal triggers was executed against a policy without it |
| `random_control_matched` | A random policy matched on rate or cost: `no`, `not applicable`, or, for one work (D13), `stated by the authors`, where the paper says the random arm had the same budget and reports no count per arm |
| `length_baseline` | A predictor built from length alone, for detection |
| `headline_result`, `locator` | The numbers the article or its supplement use, with their table or page. AUROC on the scale of 0 to 1 |
| `limits` | What the design leaves open, and conflicts inside the paper |
| `article_section`, `supplement_table` | Where the work is discussed |

## `abstract_only_register.csv`

Source: the register of works that the coding sheets cite from the abstract only. Columns: `id`, `title`, `url`, `authors` (`not recorded` where the register has none), `venue`, `read_level` (always `abstract only`), `remark`, `bibtex_key` (where the work has an entry in the article's reference list). The article does not count these works.

## `benchmarks_audit.csv` and `benchmarks_audit_labels.csv`

Source: the audit of 13 and 14 November 2026, each benchmark at a recorded version or commit; the marks of the article's benchmark table (Section 6.1); and the supplement's table of what the agent sees and what the evaluator records.

`benchmarks_audit.csv`, one row per benchmark:

| Column | Meaning |
|---|---|
| `id`, `name`, `name_in_audit_record`, `bibtex_key` | Audit identifier (B01 to B14), the name in the article, the name in the audit record, citation key |
| `kind`, `paper`, `venue_year`, `repository` | Kind of environment, benchmark paper, venue, repository |
| `version_or_commit_checked`, `what_was_read`, `audit_dates` | What was checked and when |
| `agent_observation` | What the agent observes before it acts (audit record) |
| `agent_sees_before_acting`, `evaluator_records_after_the_run` | The same in the words of the supplement's table, and what the evaluator records. Every label is produced after the run |
| `repeated_trials`, `simulator` | Whether trials are repeated, and what simulates the user or the environment |
| `label_final_success` ... `label_replay_or_branching` | Availability of each of the ten kinds of label (codes N, D, M, L, -) |
| `first_audit_failure_prediction` ... `first_audit_cost_sensitive_evaluation` | Which claim the labels support, graded `yes`, `partly` or `no` by a rule, with the rule. This is the first audit |
| `article_success`, `article_sub_run`, `article_step`, `article_cost`, `article_action`, `article_supports`, `article_main_limit` | **The article's table.** Sub-run: a label below the run. Step: a human label of the faulty step |
| `difference_first_audit_vs_article` | Where the first audit and the article's table differ (listed below). The article's columns hold |
| `audit_note` | Remark of the audit |

`benchmarks_audit_labels.csv`, one row per benchmark and kind of label: `id`, `name`, `label` (one of ten kinds), `availability` (`native`, `derivable`, `manual`, `later_study`, `unavailable`, the long forms of N, D, M, L, -), `what` (what the label is), `locator` (file or function where it was found), `rule_if_derivable`.

## `later_benchmarks.csv`

Source: the lower block of the article's benchmark table (three releases, read in the paper and the release only) and the supplement's table of later benchmarks (eleven, described from the papers and not audited). SearchHorizonBench is in both. Title, year and link come from the article's reference list.

Columns: `name`, `bibtex_key`, `title`, `year`, `url`, `listed_in`, `how_read`, `first_coding_id` and `later_study_id` (identifiers in the coding sheets), the `article_*` columns as above, `supplement_sees_and_records`, the six marks `supplement_P`, `supplement_L`, `supplement_I`, `supplement_Cal`, `supplement_Sel`, `supplement_Cost` (failure prediction, localization, outcome of an executed intervention, calibration against success, selection among actions, cost-sensitive evaluation), and `supplement_main_limit`. The marks are the survey's reading.

## `figure5_cells.csv`

Source: the supplement's table of the studies behind each cell. One row per study and cell.

Columns: `family`, `family_name`, `rung`, `rung_name`, `cell_mark` (the best mark among the studies of the cell), `kind` (`coded method` or `later study`), `coded_method_id`, `later_study_id`, `bibtex_key`, `study_mark`, `title`, `year`, `url`.

A study is counted once per family, at the first rung coded for it, which is the action its signal decides. Three kinds of record have no cell: actions applied to every instance (S01, S06, J01 to J05); controllers fitted on the outcomes of executed interventions (T05, T06 and two later studies); and reward-model uncertainty, whose one coded method (P08) is an association.

## Differences between the first coding and the article

Where the first coding and the article differ, the article holds. Every difference found while these files were built is listed here.

**The control (kept as two columns).** The first coding marked nine methods as compared with a random policy at a matched rate, coverage or budget; eight of them executed an action. The second reading kept four, and the article uses the second reading:

| Method | First coding | Second reading | What the second reading found |
|---|---|---|---|
| P02 AutoMix | R | R | A mixture of the two models, matched on cost by construction of the metric; no random routing was run |
| P03 Hybrid LLM | R | R | Random routing at the same share of queries sent to the small model |
| P06 ReDAct | R | R | A random trigger at the same target number of large-model calls |
| T10 MUR | R | R | A random trigger on the same observed number of steps |
| R05 ProbeCal | R | M | Uniform sampling with a plain vote at the same number of samples: the default method without the signal, not random |
| T06 SURE-Act | R | M | A fixed schedule at a similar intervention rate; the difference is unresolved |
| P01 FrugalGPT | R | n | The best single model and a cascade on another signal; no random arm and no mixture |
| T05 VoS | R | n | Never, always and five other triggers; no random policy at the monitor's rate |
| T03 PropUQ-MAS | R | r | Random rejection inside a ranking metric; the method executes no action |

**Other fields of `coded_methods.csv`.**

- P08, `family`: the sheet lists "logit/hidden-state; sampling/disagreement" and has no code for reward-model uncertainty. The article assigns Rw.
- T07, `design`: the sheet codes localization for no method. The article marks T07 as localization (L).
- L02, `year`: the sheet gives 2024 (the venue year), the supplement's roster table 2023. The file has 2023.
- S02, `year`: the row covers two papers; the file has "2023; 2024" as the roster table does, the sheet 2023.
- T03, `bibtex_key`: the sheet names another key; the file has the key of the article's reference list.
- S05, `cost_note`: the sheet said "about $200 with GPT-3" for the prompt variant. The check of 19 November 2026 found this overstated. The cell now reads: estimated at about $20 with ChatGPT, the evaluator used for the headline result, and about $200 with GPT-3, which was run with 4 samples only.
- S07, `cost_note`: the sheet gave 25 API calls per query as a measurement. It is an estimate that assumes 2.5 rounds of interaction, and the cell says so now.
- Columns left out. The sheet's "Theoretical assumptions", "Localization" and "Intervals" are "Not coded" for all 63. Its "Decision value" was derived by rule from the first coding of the control, which the second reading replaces. Its column of section numbers in an earlier draft is replaced by `bibtex_key`.
- `read_level`, `venue_and_version_read`: remarks addressed to the authors were removed (five cells), and the read level is worded as in the article.
- The critic of Vasudev et al., which the article discusses in Section 5.1, is a later study (`later_studies.csv`, arXiv:2602.03338) and not one of the 63.

**Benchmarks.** The first audit graded each claim by rule from the ten labels. The article's table differs from it in six cells of four benchmarks, and the article's columns hold:

- SWE-bench Verified, sub-run label: the audit records progress as derivable (the share of tests that pass, computed once on the final patch). The article's table marks no sub-run label.
- GAIA, sub-run label and localization: the audit records the annotators' solution steps (a reference solution, not the agent's progress) and a decisive-step label from a later study, and grades localization "partly". The article's table marks no sub-run label and no localization.
- AgentBench, sub-run label and localization: the audit records a terminal status as a derivable step label (it locates a fault only at the final step) and grades localization "partly". The article's table marks neither.
- ToolBeHonest, evaluation of an intervention: the rule grades outcome improvement "yes" (a changed policy can be re-run and scored). The article's table gives no I and names as the main limit that nothing is executed. Hence twelve benchmarks by the rule and eleven in the article.

**Later benchmarks.** The first coding graded the six claims `yes`, `partly` or `no` (or left them unextracted). The supplement's table re-marks them as shipped, rule-or-judge or absent, and under the mapping yes to shipped, partly to rule-or-judge, no to absent, 31 of the 66 marks of its eleven benchmarks differ from the first coding. This file holds the supplement's marks only. TRAIL and AgentProcessBench are not in the first coding sheets.

## Counts that these files do not reproduce

`scripts/check_counts.py` leaves these out, because the tables here do not contain what they need:

- The original corpus (265 records, 161 in the core synthesis, 104 left out) and the 19 positioning works of the update of 13 October 2026: no ledger and no query log.
- The searches of 18 and 19 November 2026 (206 and 50 works included; 196 and 40 read from the abstract only): their query logs and candidate lists are not in this repository. `search/searches.csv` gives the counts as the article states them.
- The re-check of 134 statements (95 supported, 23 narrowed, 2 corrected, 14 not verifiable): the checked statements are not part of these tables.
- "It agreed on 36 of 40 values": the 40 values are five fields of eight methods. These files carry both readings of the control only, so the script checks the four disagreements and not the 36 agreements.
- Which three of the 63 methods were added in November: the coding sheet does not mark them.
- The size of the NeurIPS 2026 list that was searched on 13 December (9,111 accepted main-track titles): the list itself is not copied here; the 109 titles found in it are.
