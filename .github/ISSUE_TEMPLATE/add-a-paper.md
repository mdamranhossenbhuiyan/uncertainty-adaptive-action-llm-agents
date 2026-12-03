---
name: Add a paper
about: Propose a method or study for the roster, coded on the schema of the survey
title: "Add: <method or paper>"
labels: roster
---

Thank you for proposing a paper. The roster (`data/coded_methods.csv`) codes each method on the schema of Table 3 of the survey. Please answer each item from the paper and give a locator (section, table or page) for each answer. Write "not reported" where the paper is silent. `checklist/schema_checklist.md` has the full form and `data/README.md` defines the codes.

## The paper

- Method name:
- Title, year and link:
- Version read (venue version or arXiv version with its date):
- Evaluated on an interactive agent (several cycles of observing, reasoning and acting against tools or an environment)? yes / no

## The schema

1. **What does the score read?** (logits, weights, hidden states, samples, a second model or tool, calibration data; the access it needs)
2. **What does it predict?** (the event; one step or the whole run; how steps are combined)
3. **Is it calibrated?** (calibration data, their match with deployment, the form of any guarantee)
4. **When does it exist?** (before or after the action it should inform; what can still be undone)
5. **Which action can it trigger?** (rung 1 to 9 of the Policy Ladder; executed, replayed on logs, or only proposed; decided by the signal or applied to every instance)
6. **What does it cost?** (monitoring, intervening and continuing: tokens, calls, latency, human time; is the total cost reported beside a comparator's?)
7. **Against which baselines?**
   - never acting:
   - always acting:
   - a random trigger at the same rate (what was matched, what was not):
   - length, step count or task difficulty alone:
8. **How sure is the result?** (intervals or tests; number of seeds and tasks; pooled over tasks or within one task)

## Proposed codes

- Estimator family: Lg / Vb / Sa / Vf / Cf / Rw
- Evidence design: D / L / Aa / At / S
- Control: R / M / F / other
- Rungs, the first being the action that the signal decides:

## Headline result and limits

- Headline result with its comparator:
- Limits that the paper states:

Note: the counts that the survey states describe its roster of 63 methods.
