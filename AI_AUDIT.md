# AI_AUDIT — Team AI Verification Log

**Course:** CS 4371 Computer System Security, Fall 2026

**Team:** Group 9

**Paper:** AICrypto: A Comprehensive Benchmark for Evaluating Cryptography Capabilities of Large Language Models

**AI assistants used:** OpenAI Codex (Kyle; version not recorded). Shishir's assistant: not recorded.

## How to use this log

Record each AI output the team relies on, including errors and corrections.
State who checked it and how. Add rows as work continues.

## Categories

| Code | Category |
| --- | --- |
| FC | Fabricated citation (paper, author, or venue that does not exist or does not say what was claimed) |
| NA | Nonexistent API or function (library, method, flag, or parameter that does not exist) |
| MR | Misstated result (real source, but the number, finding, or claim is wrong) |
| CW | Code runs but is wrong (executes without error, output is incorrect) |
| OC | Overclaim (true in a narrow case, stated as general) |
| OK | Verified correct (the output survived verification) |

## Log

Official roles: Reviewer, Archaeologist, Student Researcher, Reproducibility Checker, Quanta Correspondent.

| # | Date | Role | What the AI claimed or produced | Category | Verified? | How it was checked | Team member |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 09/30/2026 | Reproducibility Checker | Suggested creating a Python experiment to test how LLM accuracy changes as cryptography problems require more reasoning steps. | OK | Yes | Compared the proposed experiment with the project requirements and confirmed that it can be implemented as a small reproducible experiment. | Shishir Chalise |
| 2 | 11/26/2026 | Reproducibility Checker | Created the Streamlit dashboard shell. | OK | Yes | Kyle manually launched it after skipping the email prompt; automated launch and eight selector checks passed. | Kyle J. Kronk |
| 3 | 11/26/2026 | Reviewer | Wrote project setup instructions and shared component contracts. | OK | Partially | AI checked setup commands and files; team review of the contracts is pending. | Kyle J. Kronk |
| 4 | 11/26/2026 | Student Researcher | Implemented accuracy summaries, comparisons, repeated-trial handling, and exports. | OK | Partially | Automated checks passed for synthetic inputs, empty data, and failed requests. | Kyle J. Kronk |
| 5 | 11/26/2026 | Student Researcher | Created graphs; an N/A row overlapped the axis. | CW | Partially | Row spacing was corrected and the graphs passed AI visual review. | Kyle J. Kronk |
| 6 | 11/26/2026 | Reproducibility Checker | Wrote input validation; one invalid record could bypass a check. | CW | Partially | AI review found the error; validation was corrected and a regression test passed. | Kyle J. Kronk |
| 7 | 11/26/2026 | Reproducibility Checker | Created synthetic fixtures and automated analysis tests. | OK | Partially | All 27 automated tests passed on Windows; human review is pending. | Kyle J. Kronk |
| 8 | 11/26/2026 | Student Researcher | Drafted the hypothesis, controls, sampling plan, complexity rubric, and findings outline. |  | No | Team review and experimental findings are pending. | Kyle J. Kronk |
| 9 | 11/26/2026 | Archaeologist | Identified Cybench as a foundational paper cited by AICrypto. | OK | Partially | AI checked AICrypto v1, Section 7 and References, and Cybench v4 (arXiv:2408.08926). | Kyle J. Kronk |
| 10 | 11/26/2026 | Archaeologist | Identified CREBench as a later paper that builds on AICrypto. | OK | Partially | AI checked CREBench v1, Section 4.1 and References (arXiv:2604.03750): it follows AICrypto's framework. | Kyle J. Kronk |
| 11 | 11/26/2026 | Student Researcher | Added discussion of possible GSM8K exposure in model training. | OK | Partially | AI checked Zhang et al. (2024), arXiv:2405.00332, for this potential source of bias. | Kyle J. Kronk |
| 12 | 11/26/2026 | Reviewer | Filled the instructor's Word audit and made a matching Markdown copy. | OK | Partially | Both copies matched and passed AI visual review; Kyle's final review is pending. | Kyle J. Kronk |
| 13 | | | | | | | |
| 14 | | | | | | | |
| 15 | | | | | | | |

## End-of-semester summary (fill in before the final demo)

- Total AI outputs logged: ______   Verified correct: ______   Failed verification: ______
- The two most consequential AI failures (lessons learned):
  - Failure 1:
  - Failure 2:
- Which verification habit saved the team the most time?
