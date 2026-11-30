# AICrypto research lineage

This note identifies a directly cited methodological predecessor and a later paper
that explicitly follows AICrypto. The links and descriptions below were checked
against the papers by OpenAI Codex on 2026-11-28. On 2026-11-29 Jeheon reported
verifying the AICrypto and CREBench citation passages and SPoC's Section 6 metric.
Human review of other details remains pending; actual checks are recorded in
`AI_AUDIT.md`.

## Earlier research: SPoC (2019)

Sumith Kulal, Panupong Pasupat, Kartik Chandra, Mina Lee, Oded Padon, Alex Aiken,
and Percy Liang. [SPoC: Search-based Pseudocode to Code](https://proceedings.neurips.cc/paper_files/paper/2019/hash/7298332f04ac004a0ca44cc69ecf6f6b-Abstract.html).
Advances in Neural Information Processing Systems 32, 2019.
[Full paper](https://arxiv.org/html/1906.04908).

SPoC studies synthesizing code from pseudocode using test cases and a limited
number of compilation trials. Its Section 6 evaluates the fraction of examples
solved within a trial budget. [AICrypto v1, Section 3.3, Metric](https://arxiv.org/html/2507.09580v1#S3.SS3)
explicitly cites Kulal et al. when introducing its pass@k-style metric for CTFs:
it gives each model three independent attempts and counts a challenge as solved
when at least one succeeds. AICrypto's reference list identifies the citation as
SPoC. This is concrete influence on a core *evaluation method*, not evidence that
SPoC created the AICrypto dataset, studied cryptography, or used the same agent.

The two procedures are related but not identical: SPoC's budget covers a
search over code candidates, whereas AICrypto describes three independent agent
attempts per challenge. SPoC's own Section 6 calls its metric success rate at
budget B. Avoid attributing every later pass@k estimator to SPoC.

## AICrypto (2025)

Yu Wang et al. [AICrypto: A Comprehensive Benchmark for Evaluating Cryptography
Capabilities of Large Language Models, arXiv:2507.09580v1](https://arxiv.org/html/2507.09580v1).
The original version combines cryptography knowledge questions, CTF challenges,
and proof problems. Its CTF framework lets a model interact with an environment
using actions such as shell commands and file creation (Section 2.2.4).

**Version check:** v1 describes 135 multiple-choice questions, 150 CTF challenges,
and 18 proof problems, totaling 303. The group's midway presentation reports 315
tasks, which matches [AICrypto v6](https://arxiv.org/html/2507.09580v6)'s 135,
150, and 30. Cite the version used for any numerical claim; do not mix versions.

## Later research: CREBench (2026)

Baicheng Chen, Yu Wang, Ziheng Zhou, Xiangru Liu, Juanru Li, Yilei Chen, and
Tianxing He. [CREBench: Evaluating Large Language Models in Cryptographic Binary
Reverse Engineering, arXiv:2604.03750v1](https://arxiv.org/html/2604.03750v1).

[Section 4.1](https://arxiv.org/html/2604.03750v1#S4.SS1) says its ReAct-style
agent framework follows Wang et al. (2025a); its References identifies that
citation as AICrypto, arXiv:2507.09580. CREBench applies this approach to 432
binary reverse-engineering challenge variants based on 48 algorithms, three key
usage scenarios, and three binary complexity settings. Section 3.3 defines four
subtasks to measure progress, rather than only checking whether a final flag was
recovered. This is evidence of methodological reuse and a different evaluation
focus; it is not evidence that CREBench reproduces or validates all AICrypto
results. It shares some authors with AICrypto.

## Additional context and relevance to our project

[Cybench](https://arxiv.org/html/2408.08926v4), Zhang et al. (2025), is another
earlier paper cited in AICrypto v1 Section 7. It provides a broad cybersecurity
CTF benchmark and uses subtasks to examine partial progress. AICrypto discusses
it as related earlier work, but that citation alone does not establish direct
design influence. The SPoC citation above is stronger evidence for the required
foundational relationship.

SPoC and AICrypto show why attempt budgets and the definition of success matter.
Our team's planned analysis averages correctness across scored trials for each
question/model pair; it is **not** AICrypto's pass@3. CREBench shows that a
structured evaluation can expose intermediate progress, although our current
project is not implementing its reverse-engineering benchmark. Our toy tasks and
GSM8K baseline cannot establish security in deployed cryptographic systems.

## Suggested live explanation

“SPoC studied how often generated programs succeed within a trial budget. AICrypto
explicitly cites that earlier work when it measures whether one of three CTF
attempts succeeds. CREBench later cites AICrypto when adopting an agent framework
for cryptographic binary reverse engineering. Our experiment instead examines
answer accuracy across provisional step counts, so its metric and scope differ.”

Before the demonstration, review the remaining details beyond the citation and
metric checks recorded in the audit. Present any limitations or contradictory
results the team actually encounters.
