# Reporting schema (Table 3 of the survey) as a checklist for a new method

This is Table 3 of the survey as a form. The table lists what a study must report before a signal can be said to support an action. Its caption gives the reason: two scores can be compared only if they predict the same event, at the same point of the run, on the same data.

Fill in one copy per method and evaluation. Write "not reported" where the paper is silent; do not leave a line empty. The survey found three fields missing most often: a score that exists before the action, a random trigger at the same rate, and a baseline built from length or difficulty (items 4 and 7 below).

The eight questions and the lines in italics under them (the table's column "What the study reports") are the article's. The codes in the last part are those of `data/coded_methods.csv`, for a method that should be added to the roster.

---

**Method and paper**

- Name of the method:
- Paper (title, year, link) and the version this form describes:
- Setting (single-turn, multi-step reasoning, tool-using agent, multi-agent system, ...):
- Evaluated on an interactive agent (several cycles of observing, reasoning and acting against tools or an environment that returns real feedback)? yes / no

## 1. What does the score read?

*Logits, weights, hidden states, samples, a second model or tool, calibration data.*

- [ ] Inputs of the score:
- [ ] Access needed (token probabilities or hidden states, text only, repeated samples, a further component such as a second model, a trained scorer or probe, or a tool):

## 2. What does it predict?

*The event (a wrong call, a failed run, the benefit of an action); one step or the whole run; how steps are combined.*

- [ ] The event that the score predicts:
- [ ] One step or the whole run:
- [ ] How step scores are combined, if they are:

## 3. Is it calibrated?

*The calibration data, how well they match deployment, and the form of any guarantee.*

- [ ] Calibration data (source and size):
- [ ] How well they match the data of the evaluation and of deployment:
- [ ] Form of the guarantee, if any (what it covers and under which assumptions):

## 4. When does it exist?

*Before or after the action it should inform; what can still be undone.*

- [ ] The checkpoint at which the score is available:
- [ ] Before or after the action that it should inform:
- [ ] What can still be undone at that point:

## 5. Which action can it trigger?

*The rung of the Policy Ladder; executed, replayed on logs, or only proposed.*

- [ ] Rung: 1 proceed / 2 additional computation / 3 retrieval / 4 internal verification / 5 tool-use control and critique / 6 clarification / 7 cascading and routing / 8 abstention / 9 human deferral
- [ ] Status of the action: executed / replayed on logs / only proposed
- [ ] Who decides it: the signal / applied to every instance / nobody (scored after the fact)

## 6. What does it cost?

*Monitoring, intervening and continuing: tokens, calls, latency, human time.*

- [ ] Cost of computing the signal:
- [ ] Cost of the intervention:
- [ ] Cost of continuing after it:
- [ ] Is the total cost reported beside a comparator's? total / a part / none

## 7. Against which baselines?

*Never and always acting; a random trigger at the same rate; length, step count, task difficulty; what the score adds when entered together with them.*

- [ ] Never acting:
- [ ] Always acting:
- [ ] A random trigger at the same rate (what was matched: target rate, observed rate, cost; what was not):
- [ ] A predictor built from length, step count or task difficulty alone:
- [ ] What the score adds when it is entered together with these:

## 8. How sure is the result?

*Intervals or tests; number of seeds and tasks; pooled over tasks or within one task.*

- [ ] Intervals or tests:
- [ ] Number of seeds and of tasks:
- [ ] Pooled over tasks, or within one task:

---

## Before claiming an advantage

Section 6.2 of the survey names five checks that a reported advantage should pass:

- [ ] Both arms run in one study on the same tasks.
- [ ] The score is read at a point fixed before the run ends.
- [ ] The control is a random trigger at the same rate.
- [ ] A count of steps is reported next to the score.
- [ ] The intervals come from repeated runs.

A study's design limits its claim (Section 2.1): an association on finished outputs shows detection, an action claim needs the action executed, and value after cost needs a cost record and a matched control without the signal.

## Codes for the roster

To propose the method for `data/coded_methods.csv`, give these codes as well. `data/README.md` defines them.

- Estimator family: Lg / Vb / Sa / Vf / Cf / Rw
- Evidence design: D (detection) / L (localization) / Aa (action on every instance) / At (action triggered by the signal) / S (continuations from one saved state)
- Control: R (random policy matched on rate or cost) / M (another matched comparator, not random) / F (fixed policies only) / other (other methods only)
- Rungs, the first being the action that the signal decides:
- Interactive agent: yes / no
