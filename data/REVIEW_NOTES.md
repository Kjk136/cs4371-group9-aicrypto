# Review of the existing dataset

The team will continue with the existing `development-0.1` pilot. The proposed
replacement cipher dataset was abandoned at Jeheon's request. The original
questions, references, model responses, and comparison CSV remain unchanged.

The checks below distinguish a **response-scoring decision** from human review
of the question and its reference answer. The dataset's human-review requirement
is not yet complete, and its step counts and labels remain provisional.

## Three incomplete Qwen responses

Jeheon selected the following treatment on 2026-11-29: mark the three listed
Qwen responses as **unscorable** and report scoring coverage. The decision applies
to these Qwen trials, not automatically to Gemini, OpenAI, or the whole question.

| Original question ID | Intended one-block calculation checked by Codex | Stored answer |
| --- | --- | --- |
| `crypto-cbc-1-004` | `1 XOR F = E`; `S(E) = 1` | `1` |
| `crypto-cbc-1-019` | `3 XOR 1 = 2`; `S(2) = 6` | `6` |
| `crypto-cbc-1-021` | `C XOR B = 7`; `S(7) = D` | `D` |

These responses belong to `qwen9b-all-180-20261129T224728Z-6558d6`, model
`ollama/qwen3.5:9b`, trial 1. Each has successful request execution but no
`Final answer:` marker. The [response dispositions](review/response_dispositions.csv)
record the selected treatment; blank answer and correctness fields indicate no
score, not an incorrect answer. The original response JSONL has not been edited.

The original cipher template says “plaintext blocks P1 onward = ...”. Some Qwen
responses interpreted a single listed value as continuing beyond P1. The first
flagged response also incorrectly states `1 XOR F = C`, so wording alone does
not explain every error. These observations do not by themselves establish a
model's accuracy or settle whether a question is fit for comparison.

## Downstream handling

- The existing comparison CSV exports answer text; it **does not score** the
  responses and does not automatically apply the disposition file. The teammate
  responsible for evaluation should decide how to consume or reproduce the
  documented response-specific decision.
- In an evaluated record for one of these three Qwen trials, preserve
  `execution_status: "success"` and use `extracted_answer: null` and
  `correctness: null`, with an unscorable reason. Do not count it as incorrect.
- Report the planned number of questions, scored count, unscorable count and
  conditional accuracy separately for each model. Qwen can have **at most 177
  scored answers out of 180** under this decision; further invalid or unreviewed
  items may reduce that number. A final-answer marker alone does not establish
  that a response is valid or correct.
- Compare models on a clearly specified common set of scored question IDs when
  making paired claims. If a question is judged invalid for all models, the team
  should document and consistently apply its exclusion across models. Do not
  silently change the comparison sample after looking at favorable results.
- Changing only a review note does not alter saved outputs. Changing an answer,
  a question's eligibility, or a step label can change correctness, denominators,
  categories, graphs, and conclusions. If the team changes a reference or label,
  record the decision and re-evaluate the original responses consistently.
  Changing a prompt is a different question and cannot be represented as the
  prompt used to obtain existing responses.

## Review materials

`review/review_queue.csv` lists all 180 original questions, source answers and
evidence, preliminary flags, and blank fields for two human reviewers. The three
Qwen entries record Jeheon's response-scoring decision in `notes`; this is not
an approval of the questions or answers. The queue may contain multiline cells.

`review/review_manifest.json` records hashes of the original inputs, Qwen response
file, and initial review artifacts. An edited review queue will naturally have a
different hash. `python -m data.review_queue --output-dir NEW_DIRECTORY` creates
a fresh queue; it refuses to overwrite existing files so human work is protected.
Do not replace a queue that contains reviews with a fresh one.

Before looking at the included reference answer, each reviewer should solve the
question independently. Then record their name, decision and evidence. Suggested
decisions are `accept`, `needs_review`, and `exclude_proposed`. The second person
should review independently and the team should reconcile disagreements. Record
only checks people actually performed in `AI_AUDIT.md`.

## Questions requiring human review

The following are preliminary AI flags, not final exclusions or answer changes:

| ID | Issue |
| --- | --- |
| `gsm8k-test-0952` | The prompt says 100 **pages** per inch, while the reference treats them as 100 **sheets** per inch and doubles the count. |
| `gsm8k-test-0653` | “Each hour after that is twice the cost” may mean $15, $30, $30 or $15, $30, $60. The reference uses the former. |
| `gsm8k-test-1110` | The question identifies six women but asks for the average at the whole party, without excluding other attendees. |
| `gsm8k-test-1164` | Changing a mask twice may mean two replacements in addition to an initial mask; the reference counts two masks per outing. |
| `gsm8k-test-1202` | “Red stripes and blue stripes” can imply an intersection, while the reference adds red fish and a blue subgroup of the remainder. |
| `gsm8k-test-0411`, `0414`, `0158`, `0921`, `1030` | Some reasoning in the source solution is unmarked and therefore omitted by the current marked-operation count. |

These flags are not an exhaustive human review of the 90 GSM8K questions. The
current rubric counts operations in marked expressions; it does not count all
implicit or unmarked reasoning and does not establish minimum necessary steps.
Any reclassification requires an agreed, documented rubric.
