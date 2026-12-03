# Research agenda: seven gaps and ten protocols

Section 7 of the survey ranks seven open gaps (G1 to G7) and proposes protocols that would close them (A to J). Protocols A and B are given in full in the article, C to J in its supplement. This file collects all of them without the citations.

**Status of the protocols.** No protocol has been run as stated. The criteria for what counts as an answer are proposed by the survey and taken from no study; for C, E, G, I and J they set the protocol's metric against its control. For every protocol the opposite result answers the question too.

## The seven ranked gaps

Kind: S, stated by the authors of the studies; I, inferred by the survey from setting studies side by side. RQ: the research question that the gap blocks: 1 recognition in time, 2 which estimator for which decision, 3 evidence that acting improves outcomes.

| Gap (kind) | What the evidence shows today | What is not known | RQ | Protocol |
|---|---|---|---|---|
| **G1** Crediting a gain to the signal (I, S) | Four of the 36 action evaluations ran a matched random policy, on rungs 2 and 7, none at equal total tokens on an agent with tools; a token count matched summed likelihood on logged runs | A matched random control on rungs 3 to 6 and 8; a summed likelihood against length within a task | 3 | A, C |
| **G2** Evidence at the point of action (S) | A one-pass score ranks wrong calls before they run; whether to block a flagged call is open | Whether acting on a signal read before a consequential step improves the outcome, which replay cannot show | 1 | B, D |
| **G3** A trigger for re-checking stored memory (I) | Rules applied to every stored item worked; no memory study read in full used an uncertainty signal to time a re-check | Whether a signal picks what to re-check better than random at an equal rate; what a re-check costs, which no study reports | 1 | E |
| **G4** The sender's uncertainty at a handoff (I) | Two studies pass uncertainty across a handoff, neither with tools; comparing a brief with the request is untested | Whether a receiver with tools does better with the sender's uncertainty than with a random check | 1 | E |
| **G5** Source-aware against source-blind selection (I) | Remedies chosen from internal scores stayed within 3 points of the best fixed one; which rung to take when sources compete is open | Whether a source hypothesis picks better remedies than a controller with the same inputs and no source variable | 2 | F |
| **G6** Repair after attribution (I, S) | Judges name the exact step in at most a third of natural failures; a tracer's reported gain had no random-step or plain-retry control | Success recovered on multi-step runs when a predicted step drives the repair, against a restart or a random step | 2 | G |
| **G7** Onset labels and paired branches in benchmarks (I) | 13 of 14 audited benchmarks label final success, none the outcome of a branch not run; one later release ships paired outcomes | Labeled fault onset and reversibility, runs of both outcomes, and outcomes of several remedies from one state | 1 to 3 | none |

The gaps are ordered by how much of the answer a gap blocks and by what its experiment needs. G1 comes first: it runs on existing benchmarks and logs and decides how every reported gain is read. G2 is the survey's own question but needs execution from saved states, as G3 to G6 do for narrower claims. G7 is the least feasible for one group and would make G2 to G6 cheap: it asks for a release with faults injected at a known step in a restorable environment and one published branch per remedy.

Protocols H to J address gaps outside the seven: the transfer of a calibrated threshold, a tool failure against a model error, and the worth of a question to a real user. The supplement lists eleven further gaps that are not ranked.

## The ten protocols

In the lines below, ↑ means higher is better and ↓ lower is better.

### Protocol A (G1): is the signal what earns the gain, at equal budget?

- **Design.** One agent, benchmark and intervention; paired seeds; six policies (never, always, random, step count, untargeted, triggered); recoveries and disruptions counted apart. The hypothesis is stated for the rungs that have no matched control.
- **Control.** A random trigger at the matched rate; a step-count rule; an untargeted policy at equal total tokens, such as a second rollout on a matched share of runs.
- **Label.** Success per paired run; tokens including the monitor's.
- **Counts as an answer.** The triggered policy beats the random trigger and the untargeted policy over a range of cost ratios; the sign may change with the baseline failure rate.
- **Report as well.** The initial error count against the discordant pairs that the test needs; the firing rate of every gate; a control with shuffled labels or content-free inputs where a gain is read from oracle headroom.
- **Needs.** Compute only, for an intervention that already has an executed study.

### Protocol B (G2): does acting before a consequential step prevent the failure?

- **Design.** A restorable environment, simulated user and earlier side effects included; before each state-changing call one branch proceeds and each other applies one remedy (in the booking example of the survey: compare call and request, search again, ask the traveler).
- **Control.** The proceed branch, replicated for the noise floor; the remedy chosen by signal, by source label and at random.
- **Label.** Outcome, harm before correction and cost per branch.
- **Counts as an answer.** The signal-chosen remedy prevents failures that a later warning only detects and beats a random choice, at little damage to healthy branches (branched remedies only).
- **Needs.** Saved states. Run with D on the same tasks, it shows how much of a replay estimate survives execution.

### Protocol C (G1): is a summed token likelihood more than a length count?

- **Design.** At least five rollouts per task on a dialogue-tool, a coding and a deep-research benchmark; summed, turn-summed, mean, last-step and minimum scores.
- **Control.** Elapsed tokens and turns, step budget; a difficulty predictor blind to the run.
- **Label.** Token log-probabilities for reasoning and action spans; success.
- **Counts as an answer.** Within-task AUROC ↑ that survives partialling out the causal length baseline.
- **Needs.** Logs that keep token probabilities.

### Protocol D (G2): can a signal read from a prefix support an earlier decision?

- **Design.** Logged runs with several rollouts per task; checkpoints fixed in advance at absolute positions (after the plan, before the first state-changing call, before the final message); signals from the prefix alone.
- **Control.** A random rule and the message count, at the same stop rate.
- **Label.** Success of the completed run.
- **Counts as an answer.** Within-task AUROC ↑ above the message count at a fixed checkpoint; nothing about another action.
- **Needs.** Logs.

### Protocol E (G3, G4): do memory and delegation need remedies at the carrier?

- **Design.** The same wrong content, with origin, route to the decision (in context, from a store, from another agent with and without the sender's uncertainty) and remedy crossed: matched to the origin, or at the carrier (timestamp and provenance check, supersession, comparison with the request, a checker on another model).
- **Control.** No remedy; a random action at the same rate and cost.
- **Label.** Origin and route by construction; outcome.
- **For G3 alone.** The store route under a budget of checks, with a rule, a signal, a random pick at an equal rate and an oracle, scored on correct decisions ↑ and checks ↓.
- **Counts as an answer.** An interaction of route and remedy in the outcome; the receiver's outcome with and without the sender's uncertainty.
- **Needs.** Saved states.

### Protocol F (G5): does explicit source diagnosis improve the choice of remedy?

- **Design.** Paired clean and faulted tasks for a small, clearly defined set of sources (an ambiguous instruction, an interface fault, a checkable inconsistency); a scalar gate, a source-blind and a source-aware selector under matched observations, data, capacity and budget.
- **Control.** A shuffled diagnosis; a source-label oracle as reference.
- **Label.** The injected source; outcomes of the feasible remedies from matched saved states.
- **Counts as an answer.** Net utility ↑ of the source-aware selector above the source-blind one; if not, the taxonomy explains and does not select.
- **Needs.** Saved states with fault injection.

### Protocol G (G6): does acting on an attribution recover the task?

- **Design.** Natural failures in replayable environments; a minimal correction at each candidate step (annotators' labels, judges' predictions), re-run to completion several times.
- **Control.** Corrections at the first, the last and a random step; a restart.
- **Label.** Blind step labels under each definition; re-run outcomes.
- **Counts as an answer.** More success recovered per unit of replay cost ↑ than by a restart or a random step.
- **Needs.** Saved states.

### Protocol H: what can recalibration on the target repair?

- **Design.** A source population and a shifted target (model, tool version, scaffold or domain); thresholds frozen, or recalibrated on a small target sample.
- **Control.** The frozen policy; an oracle threshold.
- **Label.** Success on untouched target tasks.
- **Counts as an answer.** Ranking, scale, coverage and utility reported apart: a repairable threshold is told from a less informative score.
- **Needs.** Logs.

### Protocol I: can a tool failure be told from a model error?

- **Design.** Fault source crossed with error surface (none; a wrong tool or a schema-valid wrong argument; an explicit error, silent corruption, a stale value, a lost acknowledgment); scores before the call, attribution by agent and judge, added observations (argument check, status envelope, probe, provenance and freshness metadata).
- **Control.** Trivial attribution rules; fault-free runs.
- **Label.** The injected source and surface; duplicate or irreversible effects.
- **Counts as an answer.** Three-way attribution accuracy ↑ above the trivial rules, and the observation that produces it.
- **Needs.** Saved states; injection exists for each side alone.

### Protocol J: what is a question worth to a real user?

- **Design.** Underspecified tasks with people, or simulators of varied knowledge, cooperativeness and error rate; asking by value of information; routing between asking and verifying.
- **Control.** Never ask; ask at random at the same rate; a fixed budget of questions.
- **Label.** Measured user time; outcomes when the user is wrong or unavailable.
- **Counts as an answer.** Success ↑ above random asking at the same rate, at a measured cost in user time.
- **Needs.** People; a cost model for attention.

## What the protocols need

Protocols A, C, D and H need no new environment. Together they would settle whether the most common signals carry information at the point of use, beyond length, across a shift, and beyond what the same budget buys without them. B, E, F, G and I need execution from saved states, which eight of the 14 audited benchmarks allow under a stated rule (`data/benchmarks_audit.csv`, column `article_action` = `replay`). J needs a study with people.

The illustrative evaluation in `evaluation/` runs a reduced form of C, and of D at one checkpoint, on logs with one run per task, so the comparison within a task stays open.
