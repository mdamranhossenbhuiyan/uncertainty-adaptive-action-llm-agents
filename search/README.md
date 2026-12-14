# Search record

The evidence of the survey comes from three collections that are documented to different standards, and none of them is a systematic review (supplement, record section). This folder holds what the records give.

| File | What it holds |
|---|---|
| `searches.csv` | One row per collection or search: its date and the counts that the article (Section 2.1) and its supplement state |
| `queries_2026-11-13.csv` | The 64 logged queries of the search of 13 November 2026 |
| `candidates_2026-11-13.csv` | The 88 works opened in that search, each with the decision and its reason |
| `neurips2026_title_screen.csv` | The check made after the cutoff, on 13 December 2026: the 109 accepted NeurIPS 2026 papers with "uncertain" in the title, each with its class, what the survey held of it before, and whether it was then read in full |

`python scripts/check_counts.py` recomputes the counts of the search of 13 November from the two log files: 64 queries, 88 works opened, 68 included, 61 of them read in full and 7 from the abstract.

## What is and is not here

- **Original corpus, frozen on 5 August 2026.** 265 de-duplicated records screened by title and abstract, 161 in the core synthesis. The records do not say how many people screened, why 104 were left out, or how many of the 161 were read in full. The ledger was not available, so these three counts could not be re-checked. No log exists.
- **Update of 13 October 2026.** 19 positioning works. This update left no query log.
- **Search of 13 November 2026.** Logged; both files are here.
- **Searches of 18 and 19 November 2026.** Logged by the project, but their query logs and candidate lists are not in this repository. `searches.csv` gives their counts as the supplement states them.

- **Check of the NeurIPS 2026 programme, 13 December 2026, after the cutoff.** One title search for "uncertain" over the conference's list of 9,111 accepted main-track papers (workshops are not in the list) gave 109 papers; `neurips2026_title_screen.csv` lists them. Twelve were read in full, eight on 13 December and four on 14 December, with four baselines of two of them; [`../data/neurips2026_additions.csv`](../data/neurips2026_additions.csv) gives these sixteen on the schema. Of the 12 papers on agents or actions, one was not read because it has no arXiv version. They enter no count of the article.

One screener made a single pass in each search, with no second screener and no agreement check.

## Columns

`queries_2026-11-13.csv`: `n` (number of the query), `date`, `platform` (arXiv, OpenReview, ACL Anthology, DBLP), `kind` (`discovery`, or `known-item lookup` for a query that only opened a record already found), `query`, `results_returned`, `results_screened`, `new_candidates` (identifiers of the works first found by this query), `note`, `url`. Three lookups carry the date 2026-11-14 in the log.

`candidates_2026-11-13.csv`: `id` (search identifier, N01 to N88; the same identifiers appear in `data/later_studies.csv` for the studies read later), `decision` (`include`, `exclude`, `already_cited`), `reason`, `title`, `authors`, `venue_or_arxiv`, `date`, `url`, `found_by_queries` (numbers of the queries that returned it), `read_level` (`full text`, `abstract only`, or not opened).

`neurips2026_title_screen.csv`: `n`, `title`, `neurips_topic` and `decision` (as the conference lists them), `openreview_url`, `class` (by title and abstract: `agent, multi-agent system or action on a signal`, `single-output estimator or its evaluation`, `other field`), `status_before_the_check` (`included on 2026-11-18 from the abstract`, `seen on 2026-11-19, not included`, `in the logs of the original corpus only`, `not seen`), `survey_id` (identifier in the search of 18 November, where one exists), `read_in_full_december_2026` (`yes` or `no`), `bibtex_key` (for the papers read in full).

`searches.csv`: `search`, `date`, `query_log_in_this_folder`, `queries_or_requests`, `records_found`, `works_opened`, `works_included`, `read_in_full`, `read_from_abstract_only`, `remark`.

## Eligibility rules of the logged searches

The rules were fixed before the first query. The `reason` column refers to them.

- **E1.** English-language peer-reviewed paper, or a technically substantive preprint (a named method, benchmark, or central empirical result).
- **E2.** Concerns LLM-based agents or LLM pipelines at inference time and does at least one of: (a) measures uncertainty in an agentic pipeline; (b) introduces an inference-time estimator; (c) uses uncertainty to trigger computation, retrieval, verification, clarification, routing, abstention or human help; (d) contributes a directly relevant benchmark, failure taxonomy, failure-attribution dataset or evaluation framework; (e) evaluates whether acting on a signal at a decision point changes outcomes (prefix replay, paired continuations, executed interventions).
- **E3.** Excluded: vision-only uncertainty work; hallucination studies with no link to uncertainty or control; training-only optimization; commentary; non-English; duplicates (a published version replaces its preprint).
- **E4.** Each included record is tagged as an interactive-agent study (evaluated on multi-step interaction with tools, an environment, a user or other agents) or as a single-turn method later applied to agents.

The log gives the window of the search of 13 November 2026 as 1 January 2025 to 13 November 2026.
