# Papers, grouped as the taxonomy of the survey groups them

The taxonomy figure of the article (see `../figures/taxonomy.png`) has three branches and 23 leaves. Each leaf names representative approaches with the works that introduce or test them. The list below follows the figure leaf by leaf. Title, year and link of every entry come from the bibliography of the article (four links, marked, come from the coding sheet because the bibliography entry has none); a work can stand under more than one leaf.

This is the list of the figure, not the full reference list of the article. The 63 coded methods, with links, are in [`../data/coded_methods.csv`](../data/coded_methods.csv); the studies read later are in [`../data/later_studies.csv`](../data/later_studies.csv).

## Where it enters: five sources and memory

### Model

- *option probability*
  - Language Models (Mostly) Know What They Know (2022). <https://arxiv.org/abs/2207.05221>
  - GPT-4 Technical Report (2023). <https://doi.org/10.48550/arXiv.2303.08774>
- *stated confidence*
  - Teaching Models to Express Their Uncertainty in Words (2022). <https://arxiv.org/abs/2205.14334> (link from the coding sheet)
  - Just Ask for Calibration: Strategies for Eliciting Calibrated Confidence Scores from Language Models Fine-Tuned with Human Feedback (2023). <https://doi.org/10.18653/v1/2023.emnlp-main.330>
- *answer frequency*
  - Can LLMs Express Their Uncertainty? An Empirical Evaluation of Confidence Elicitation in LLMs (2024). <https://arxiv.org/abs/2306.13063> (link from the coding sheet)

### Reasoning

- *chain agreement*
  - Self-consistency improves chain of thought reasoning in language models (2023). <https://openreview.net/forum?id=1PL1NIMMrw>
- *faithfulness*
  - Language Models Don't Always Say What They Think: Unfaithful Explanations in Chain-of-Thought Prompting (2023). <https://doi.org/10.52202/075280-3275>
  - Measuring faithfulness in chain-of-thought reasoning (2023). <https://arxiv.org/abs/2307.13702>
- *self-correction*
  - Large language models cannot self-correct reasoning yet (2024). no link in the bibliography
- *budget*
  - s1: Simple Test-Time Scaling (2025). <https://arxiv.org/abs/2501.19393>
  - Conserved Verdicts, Drifting Commitments: Identifying Harmful Overthinking (2026). <https://arxiv.org/abs/2611.21946>

### Tool

- *missing tool*
  - ToolBeHonest: A Multi-level Hallucination Diagnostic Benchmark for Tool-Augmented Large Language Models (2024). <https://doi.org/10.18653/v1/2024.emnlp-main.637>
  - ToolSandbox: A Stateful, Conversational, Interactive Evaluation Benchmark for LLM Tool Use Capabilities (2025). <https://doi.org/10.18653/v1/2025.findings-naacl.65>
  - The Berkeley Function Calling Leaderboard (BFCL): From Tool Use to Agentic Evaluation of Large Language Models (2025). <https://proceedings.mlr.press/v267/patil25a.html>
- *loud and silent faults*
  - Loud Failures, Quiet Failures: Fault Detection and Recovery in Tool-Using Language Model Agents (2026). <https://arxiv.org/abs/2610.10062>
  - When Agent Context Goes Stale: Incoherence in Volatile Agent Context (2026). <https://arxiv.org/abs/2610.05281>
- *tool entropy*
  - Tools in the Loop: Quantifying Uncertainty of LLM Question Answering Systems That Use Tools (2025). <https://doi.org/10.65109/blrv8548>

### Environment

- *when to ask*
  - Robots that ask for help: Uncertainty alignment for large language model planners (2023). <https://proceedings.mlr.press/v229/ren23a.html>
- *which question*
  - Uncertainty of thoughts: Uncertainty-aware planning enhances information seeking in large language models (2024). <https://arxiv.org/abs/2402.03271>
  - Active Task Disambiguation with LLMs (2025). <https://arxiv.org/abs/2502.04485>
- *call arguments*
  - Structured Uncertainty guided Clarification for LLM Agents (2025). <https://arxiv.org/abs/2511.08798>
- *who can answer*
  - LHAW: Controllable Underspecification for Long-Horizon Tasks (2026). <https://arxiv.org/abs/2602.10525>

### Delegation

- *failure modes*
  - Why Do Multi-Agent LLM Systems Fail? (2025). <https://arxiv.org/abs/2503.13657>
- *voting*
  - More Agents Is All You Need (2024). <https://dblp.org/rec/journals/tmlr/LiZY0Y24>
- *debate*
  - Encouraging Divergent Thinking in Large Language Models through Multi-Agent Debate (2024). <https://doi.org/10.18653/v1/2024.emnlp-main.992>
- *shared errors*
  - Agent Behavioral Contracts II: Certifying Compositional Reliability Without Assuming Independence (2026). <https://arxiv.org/abs/2608.12895>
- *handoffs*
  - Safe to Omit, Worth Omitting? Keeping the Answer and Cutting Latency When an LLM Agent Skips Another's Message (2026). <https://arxiv.org/abs/2611.23570>
  - LProp: Propagating Latent Uncertainty through Evidence-Conditioned Belief Revision in LLM Agents (2026). <https://arxiv.org/abs/2611.23564>

### Memory, a carrier

- *timestamped logs*
  - Generative Agents: Interactive Simulacra of Human Behavior (2023). <https://doi.org/10.1145/3586183.3606763>
  - MemoryBank: Enhancing Large Language Models with Long-Term Memory (2024). <https://doi.org/10.1609/aaai.v38i17.29946>
- *tiered store*
  - MemGPT: Towards LLMs as Operating Systems (2023). <https://arxiv.org/abs/2310.08560>
- *rules for stale items*
  - The Memory Trust Gap: Reliance on Stale Evidence Across Model Scales in LLM Agents (2026). <https://arxiv.org/abs/2609.01852>
  - Temporal Validity in Retrieval Memory: Eliminating Stale-Fact Errors for AI Agents over Evolving Knowledge (2026). <https://arxiv.org/abs/2606.26511>
  - When Stale Constraints Go Unchecked: Budgeted Verification Failures in Inherited Agent Memory (2026). <https://arxiv.org/abs/2608.25553>

## How it is measured: six families, run-level scores, localization

### Logit, hidden state

- *token scores*
  - Language Models (Mostly) Know What They Know (2022). <https://arxiv.org/abs/2207.05221>
  - Estimating LLM Uncertainty with Evidence (2025). <https://arxiv.org/abs/2502.00290>
- *adapter posteriors*
  - Bayesian Low-Rank Adaptation for Large Language Models (2023). <https://arxiv.org/abs/2308.13111>
- *probes*
  - The Internal State of an LLM Knows When It Is Lying (2023). <https://aclanthology.org/2023.findings-emnlp.68/>
  - Semantic Entropy Probes: Robust and Cheap Hallucination Detection in LLMs (2024). <https://arxiv.org/abs/2406.15927>
- *call likelihood*
  - Uncertainty Quantification for LLM Function-Calling (2026). <https://openreview.net/forum?id=5ah8wJpDRt>

### Verbalized

- *stated confidence*
  - Teaching Models to Express Their Uncertainty in Words (2022). <https://arxiv.org/abs/2205.14334> (link from the coding sheet)
  - Just Ask for Calibration: Strategies for Eliciting Calibrated Confidence Scores from Language Models Fine-Tuned with Human Feedback (2023). <https://doi.org/10.18653/v1/2023.emnlp-main.330>
  - Can LLMs Express Their Uncertainty? An Empirical Evaluation of Confidence Elicitation in LLMs (2024). <https://arxiv.org/abs/2306.13063> (link from the coding sheet)
- *linguistic calibration*
  - Linguistic Calibration of Long-Form Generations (2024). <https://proceedings.mlr.press/v235/band24a.html>
- *final-step report*
  - Last Step Matters: Early Uncertainty Cannot Predict Failure in Long-Horizon Agents (2026). <https://aclanthology.org/2026.emnlp-main.475/>

### Sampling

- *self-consistency*
  - Self-consistency improves chain of thought reasoning in language models (2023). <https://openreview.net/forum?id=1PL1NIMMrw>
- *semantic entropy*
  - Semantic uncertainty: Linguistic invariances for uncertainty estimation in natural language generation (2023). <https://openreview.net/forum?id=VD-AYtP0dve>
  - Detecting hallucinations in large language models using semantic entropy (2024). <https://doi.org/10.1038/s41586-024-07421-0>
- *weighted voting*
  - Confidence Improves Self-Consistency in LLMs (2025). <https://aclanthology.org/2025.findings-acl.1030/>
- *vote gate*
  - Agentic Test-Time Scaling for WebAgents (2026). <https://arxiv.org/abs/2602.12276>

### Verifiers, judges

- *self-verification*
  - Large language models are better reasoners with self-verification (2023). <https://doi.org/10.18653/v1/2023.findings-emnlp.167>
  - Chain-of-verification reduces hallucination in large language models (2024). <https://doi.org/10.18653/v1/2024.findings-acl.212>
- *tool critique*
  - CRITIC: Large Language Models Can Self-Correct with Tool-Interactive Critiquing (2024). <https://openreview.net/forum?id=Sx038qxjek>
- *trained critic*
  - Accurate Failure Prediction in Agents Does Not Imply Effective Failure Prevention (2026). <https://arxiv.org/abs/2602.03338>
- *named check*
  - Real-Time Detection and Repair of LLM Agent Failures (2026). <https://arxiv.org/abs/2608.02464>

### Conformal

- *answer sets*
  - Conformal language modeling (2024). <https://openreview.net/forum?id=pzUhfQ74c5>
- *action sets*
  - Robots that ask for help: Uncertainty alignment for large language model planners (2023). <https://proceedings.mlr.press/v229/ren23a.html>
  - Introspective Planning: Aligning Robots' Uncertainty with Inherent Task Ambiguity (2024). <https://proceedings.neurips.cc/paper_files/paper/2024/hash/8451a20c5a7e0ee5671dda28f7daf7f3-Abstract-Conference.html>
- *per-step levels*
  - Per-Step Conformal Calibration Does Not Transfer to Agent Trajectories (2026). <https://aclanthology.org/2026.emnlp-main.1808/>
- *sequential test*
  - E-valuator: Reliable Agent Verifiers with Sequential Hypothesis Testing (2025). <https://doi.org/10.48550/arXiv.2512.03109>

### Reward model

- *reward model with a variance*
  - Uncertainty-aware Reward Model: Teaching Reward Models to Know What is Unknown (2025). <https://openreview.net/forum?id=bPO4jLOTGG>
- *uncertainty as an input of the reward model*
  - UAlign: Leveraging Uncertainty Estimations for Factuality Alignment on Large Language Models (2025). <https://doi.org/10.18653/v1/2025.acl-long.299>

### Run-level scores

- *propagation*
  - Uncertainty Propagation on LLM Agent (2025). <https://doi.org/10.18653/v1/2025.acl-long.302>
  - UProp: Investigating the Uncertainty Propagation of LLMs in Multi-Step Agentic Decision-Making (2025). <https://arxiv.org/abs/2506.17419>
- *final-step report*
  - Last Step Matters: Early Uncertainty Cannot Predict Failure in Long-Horizon Agents (2026). <https://aclanthology.org/2026.emnlp-main.475/>
- *learned predictor*
  - Agentic Confidence Calibration (2026). <https://arxiv.org/abs/2601.15778>
- *prefix probe*
  - Doomed from the Start: Early Abort of LLM Agent Episodes via a Recall-Controlled Probe Cascade (2026). <https://arxiv.org/abs/2607.06503>

### Localization

- *judge attribution*
  - Which Agent Causes Task Failures and When? On Automated Failure Attribution of LLM Multi-Agent Systems (2025). <https://proceedings.mlr.press/v267/zhang25cq.html>
  - Seeing the Whole Elephant: A Benchmark for Failure Attribution in LLM-based Multi-Agent Systems (2026). <https://aclanthology.org/2026.acl-long.912/>
  - Who&When Pro: Can LLMs Really Attribute Failures in AI Agents? (2026). <https://arxiv.org/abs/2607.09996>
- *propagation*
  - PropUQ-MAS: Propagation-Aware Uncertainty Quantification for LLM Multi-Agent Systems (2026). <https://aclanthology.org/2026.emnlp-main.891/>
- *repair of the blamed part*
  - Diagnosis Is Not Prescription: Linguistic Co-Adaptation Explains Patching Hazards in LLM Pipelines (2026). <https://arxiv.org/abs/2605.21958>

## What to do: the nine rungs of the Policy Ladder

### 1 Proceed

- *no intervention, the baseline of every other rung*
  - When to Intervene? An Empirical Study of Errors and Self-Recovery in LLM Agents (2026). <https://arxiv.org/abs/2610.36471>

### 2 Additional computation

- *self-consistency*
  - Self-consistency improves chain of thought reasoning in language models (2023). <https://openreview.net/forum?id=1PL1NIMMrw>
- *tree search*
  - Tree of Uncertain Thoughts Reasoning for Large Language Models (2023). <https://arxiv.org/abs/2309.07694>
- *budget forcing*
  - s1: Simple Test-Time Scaling (2025). <https://arxiv.org/abs/2501.19393>
- *flagged steps*
  - MUR: Momentum Uncertainty guided Reasoning for Large Language Models (2026). <https://aclanthology.org/2026.acl-long.1058/>

### 3 Retrieval

- *token confidence*
  - Active Retrieval Augmented Generation (2023). <https://doi.org/10.18653/v1/2023.emnlp-main.495>
- *reflection tokens*
  - Self-rag: Learning to retrieve, generate, and critique through self-reflection (2024). <https://openreview.net/forum?id=hSyW5go0v8>
- *query complexity*
  - Adaptive-RAG: Learning to Adapt Retrieval-Augmented Large Language Models through Question Complexity (2024). <https://doi.org/10.18653/v1/2024.naacl-long.389>
- *hidden state*
  - SeaKR: Self-Aware Knowledge Retrieval for Adaptive Retrieval-Augmented Generation (2025). <https://aclanthology.org/2025.acl-long.1312/>

### 4 Internal verification

- *self-refinement*
  - Self-refine: Iterative refinement with self-feedback (2023). <https://doi.org/10.52202/075280-2019>
- *chain of verification*
  - Chain-of-verification reduces hallucination in large language models (2024). <https://doi.org/10.18653/v1/2024.findings-acl.212>
- *step verifiers*
  - Let's verify step by step (2024). <https://proceedings.iclr.cc/paper_files/paper/2024/hash/aca97732e30bcf1303bc22ac3924fd16-Abstract-Conference.html> (link from the coding sheet)
  - Math-Shepherd: Verify and Reinforce LLMs Step-by-step without Human Annotations (2024). <https://doi.org/10.18653/v1/2024.acl-long.510>
- *reflection*
  - Agentic Uncertainty Quantification (2026). <https://arxiv.org/abs/2601.15703>

### 5 Tool-use control, critique

- *choice among traces*
  - Uncertainty Calibration for Tool-Using Language Agents (2024). <https://aclanthology.org/2024.findings-emnlp.978/>
- *need for a tool*
  - SMART: Self-Aware Agent for Tool Overuse Mitigation (2025). <https://aclanthology.org/2025.findings-acl.239/>
- *tool critique*
  - CRITIC: Large Language Models Can Self-Correct with Tool-Interactive Critiquing (2024). <https://openreview.net/forum?id=Sx038qxjek>
- *named check*
  - Real-Time Detection and Repair of LLM Agent Failures (2026). <https://arxiv.org/abs/2608.02464>

### 6 Clarification

- *conformal action set*
  - Robots that ask for help: Uncertainty alignment for large language model planners (2023). <https://proceedings.mlr.press/v229/ren23a.html>
- *information gain*
  - Uncertainty of thoughts: Uncertainty-aware planning enhances information seeking in large language models (2024). <https://arxiv.org/abs/2402.03271>
  - Active Task Disambiguation with LLMs (2025). <https://arxiv.org/abs/2502.04485>
- *call arguments*
  - Structured Uncertainty guided Clarification for LLM Agents (2025). <https://arxiv.org/abs/2511.08798>

### 7 Cascading and routing

- *cascade*
  - FrugalGPT: How to Use Large Language Models While Reducing Cost and Improving Performance (2024). <https://dblp.org/rec/journals/tmlr/ChenZ024>
- *routers*
  - Hybrid LLM: Cost-Efficient and Quality-Aware Query Routing (2024). <https://arxiv.org/abs/2404.14618> (link from the coding sheet)
  - AutoMix: Automatically Mixing Language Models (2024). <https://doi.org/10.52202/079017-4164>
- *deferral of single steps*
  - ReDAct: Uncertainty-Aware Deferral for LLM Agents (2026). <https://arxiv.org/abs/2604.07036>

### 8 Abstention

- *refusal tuning*
  - R-Tuning: Instructing Large Language Models to Say `I Don't Know' (2024). <https://aclanthology.org/2024.naacl-long.394/>
- *multi-model probing*
  - Don’t Hallucinate, Abstain: Identifying LLM Knowledge Gaps via Multi-LLM Collaboration (2024). <https://doi.org/10.18653/v1/2024.acl-long.786>
- *early stop*
  - Fail-Fast, Restart-Smart: Early Failure Prediction and Restart for SWE Agentic Tasks (2026). <https://arxiv.org/abs/2608.03222>

### 9 Human deferral

- *human helper*
  - Robots that ask for help: Uncertainty alignment for large language model planners (2023). <https://proceedings.mlr.press/v229/ren23a.html>
- *escalation counted, not executed*
  - From Debate to Decision: Conformal Social Choice for Safe Multi-Agent Deliberation (2026). <https://arxiv.org/abs/2604.07667>

## Read after the cutoff: NeurIPS 2026 and the baselines of two of its papers

These works were read in full on 13 and 14 December 2026, after the cutoff of the article's searches. They are not in the taxonomy figure. Each is listed under the part of the taxonomy where the article or its supplement discusses it; [`../data/neurips2026_additions.csv`](../data/neurips2026_additions.csv) gives them on the schema.

### Environment: a hidden state behind the screen

- *spread of what follows the same action from screens that look alike (an explorer of desktop applications, no language model in the loop)*
  - ScreenSearch: Uncertainty-Aware OS Exploration (2026). <https://arxiv.org/abs/2605.16024>

### Delegation: scores for a whole multi-agent run

- *agreement over rounds, with token entropy*
  - Sequential Probabilistic Uncertainty Estimation for Parallel Multi-Agent Reasoning Systems (SAUCE; 2026). <https://arxiv.org/abs/2610.08901>
- *token log-probability over agents and rounds*
  - UMAS: System-Level Uncertainty Quantification for Multi-Agent LLM Systems (2026). <https://arxiv.org/abs/2610.33013>
- *disagreement and changes of answer in a debate*
  - The Value of Variance: Mitigating Debate Collapse in Multi-Agent Systems via Uncertainty-Driven Policy Optimization (UDPO; 2026). <https://proceedings.mlr.press/v306/tang26n.html>

### Memory, a carrier

- *a score on each entry of a robot's memory, used to choose the entries to caption again*
  - Remember with Confidence: Uncertainty Quantification for Spatio-temporal Memory with Probabilistic Guarantees (UQ-DAAAM; 2026). <https://arxiv.org/abs/2606.08277>

### Logit, hidden state: a score used as a direction

- *a step along the gradient of a confidence score at every decoding step, with no trigger (a single model, no agent)*
  - Alleviating Hallucination in Reasoning Tasks with Training-Free Uncertainty-Guided Steering (USteer; 2026). <https://arxiv.org/abs/2609.38962>

### Sampling, logit and hidden state: single-turn scores with images, audio or video

- *spread of sampled answers, adjusted by their probabilities*
  - UMPIRE: Uncertainty Quantification for Multimodal Large Language Models with Incoherence-adjusted Semantic Volume (2026). <https://arxiv.org/abs/2602.24195>
- *consistency under rephrased questions*
  - Consistency and Uncertainty: Identifying Unreliable Responses From Black-Box Vision-Language Models for Selective Visual Question Answering (2024). <https://arxiv.org/abs/2404.10193>
- *token scores and a supervised probe on vision-language models*
  - Reference-free Hallucination Detection for Large Vision-Language Models (2024). <https://aclanthology.org/2024.findings-emnlp.262/>
- *length-normalized entropy (ensembles for translation and speech, no language model)*
  - Uncertainty Estimation in Autoregressive Structured Prediction (2021). <https://arxiv.org/abs/2002.07650>

### How the families compare

- *27 scores on single-step GUI grounding, across models and interfaces*
  - Argus: A Cross-Regime Study of Uncertainty Quantification Transferability in Single-Step GUI Grounding (2026). <https://arxiv.org/abs/2606.25760>

### 5 Tool-use control, critique

- *a critic that blocks a call before it runs*
  - Actionable Hallucination Detection: Translating Latent Uncertainty into Agentic Critique (Latent Critic; 2026). <https://arxiv.org/abs/2608.10430>

### 7 Cascading and routing

- *an uncertainty token that calls expert agents*
  - Learning When to Collaborate: Selective Multi-Agent Medical Reasoning via Uncertainty-Aware Routing (SMART-Med; 2026). <https://arxiv.org/abs/2610.33544>
- *routing and abstention by reducible and irreducible loss (classifiers, not language models)*
  - Flexible Routing via Uncertainty Decomposition (2026). <https://arxiv.org/abs/2605.07805>
- *a trigger for the slow model of a two-model robot policy (no language agent)*
  - Triggering Generalist Reasoning via Predictive Uncertainty for Dual-System VLA (TUD; 2026). <https://arxiv.org/abs/2610.05025>

### Evaluation

- *a proper score for per-step forecasts of success*
  - Proper Scoring Rules for Agentic Uncertainty Quantification (2026). <https://arxiv.org/abs/2605.24756>
