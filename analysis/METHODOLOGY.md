# Research methodology

## Question and hypothesis

**Question:** How does LLM accuracy change as cryptographic problems require
increasing numbers of reasoning steps, compared with general mathematical
reasoning problems?

**Hypothesis:** LLM accuracy will generally decrease as the number of required
reasoning steps increases. This is a proposed association, not an established
finding or a claim that step count alone causes errors.

## Variables and study design

The analysis groups trials by the supplied reasoning step count, complexity
category, dataset (GSM8K or Cryptography), and model/version. The dependent
variable is correctness supplied by the evaluation component, summarized as accuracy.
Request failures and unscored responses are separate operational measures.

Use the same question set for every model within each dataset. Balance distinct
questions across complexity levels and record topic, answer format, numerical
size, and required background knowledge. Compare datasets within model and
complexity first; pooled averages can change when group composition changes.
GSM8K provides an arithmetic baseline, not a difficulty-matched control by default.

## Complexity classification

Dataset Development should define and verify a solution before any model runs.
Count necessary inferential or computational operations under a written rubric,
not tokens, sentences, or the model's reported reasoning. Two reviewers should
classify questions independently and reconcile disagreements before evaluation.

The current development pilot in `data/prepared/` uses *provisional* counts of
marked arithmetic operations or prescribed XOR/lookup operations. These are not
verified counts of necessary steps and have not undergone independent human
review. See `data/README.md` for the operational rules and important limits.
The team must reconcile those rules with this study design before drawing any
conclusions about necessary reasoning steps.

The pilot assigns Simple to 1–2 counted operations, Intermediate to 3–5, and
Complex to 6 or more. Dataset preparation applies these project-specific cutoffs.
The analysis uses the supplied labels and exact counts.
The dataset owner and researcher still need to approve and freeze the rubric
for the study.

## Sampling and controls

The `development-0.1` pilot contains 30 distinct questions in each of the six
dataset/complexity cells (180 total). For the study, use a separate, reviewed
set and aim for at least the pilot's coverage. The team has selected one local
model, `qwen3.5:9b`, for the current project scope. This single-model design can
describe how Qwen3.5:9b performs across the reviewed questions; it cannot compare
providers or establish that one model is better than another. If time and compute
allow, use three planned trials per question for this model. Prefer 100 questions
per cell when feasible; more distinct questions usually add more coverage than
additional repetitions. These are planning targets, not a completed power
analysis or a guarantee of significance. For independent binary observations,
the approximate worst-case 95% margin is `1.96 * sqrt(0.25 / n)`: about 18
percentage points at 30 questions and 10 points at 100. Repeated trials do not
multiply independent n; this approximation is not a confidence interval for the
pooled repeated-trial metric implemented here.

Freeze question selection, exclusion rules, scoring rubric, prompts, model
versions, sampling settings, trial count, and retry policy before the main study.
Record dataset/rubric versions, prompt text, temperature, top-p, token limit,
reasoning effort if supported, seed if supported, tools permitted, date, and
provider model identifier. Use a separate development set for prompt tuning.

Use a consistent prompt structure and requested answer format across datasets,
without reference answers or difficulty labels. Use fresh conversations, fixed
budgets, and a consistent tool policy. Record unsupported settings rather than
assuming providers implement equivalent controls. Randomize or interleave question
order to reduce time/provider drift. Never retry selectively until a correct answer
appears. Transport retries must follow a fixed policy and yield one final record
per planned trial; planned repeated trials have distinct trial numbers.

## Accuracy and repeated trials

For each question/model pair, calculate `a(q,m) = correct scored trials / scored
trials`. Then `accuracy = mean(a(q,m))` across pairs with at least one scored trial.
Within one model, this weights questions equally. Across models, the pooled
accuracy weights observed question/model pairs equally; it is not an equal-weight
average of models when coverage differs. Report per-model figures as primary.

The exported `trial_accuracy = correct_count / scored_count` is a secondary,
trial-weighted diagnostic. It may differ when questions have unequal repetitions.
Report unique questions, question/model pairs, scored trials, incorrect answers,
failed requests, and unevaluated responses with every summary. Do not count each
trial or each model's response to the same question as an independent question.

`success` plus Boolean correctness is scored. `success` plus null correctness is
unevaluated. `error` plus null correctness is a failed request. Incorrect answers
have correctness false; failed requests must never be recoded as incorrect answers.
Exclude failures and unevaluated responses from answer-accuracy denominators and
report their counts. This conditional accuracy may be biased if failures depend
on difficulty. An all-failed or empty group has unavailable accuracy, not 0%.

## Comparisons and interpretation

Inspect accuracy by model, dataset, complexity, and exact step count. Compare
Simple to Intermediate, Intermediate to Complex, and Simple to Complex within each
model/dataset. A reported difference is `100 * (later_accuracy - earlier_accuracy)`
percentage points. Dataset differences are `100 * (Cryptography - GSM8K)` within
model/complexity; a negative difference means lower cryptography accuracy.

These are descriptive, unpaired group differences. Compare models on the same
questions and document coverage mismatches before ranking them. Never infer a
complexity trend from a pooled average alone. Review exact-step groups for sparse
sample sizes. Missing step counts only remove observations from step-based summaries.
Use one run/configuration at a time; the CLI refuses to silently pool multiple runs.

In the pilot, the two datasets share exact counts of 2, 4, and 6 operations.
Every Complex cipher question uses 6 operations, while Complex GSM8K questions
span 6–10. Read the exact-step summaries alongside the category comparison.
For the cipher, adding a block adds two operations and lengthens the message.
All blocks use the same table and each question has only 16 possible answers.

No significance tests, regression, or confidence intervals are currently
implemented. Before adding inferential analysis, agree on a primary contrast and
power plan. Any bootstrap should resample distinct question clusters, keeping
their repeated trials together; paired model comparisons should retain shared
question identities. Related question templates may require larger clusters.
Avoid choosing tests or exclusions after seeing favorable results.

## Bias, limitations, and security relevance

### Why use a local model, and what this study can say

The team chose a local model partly to explore an accessible alternative that
can run on a user's own hardware without per-request API billing or dependence
on a hosted provider. The team is also interested in the possibility that
hosted AI services' access rules or moderation may constrain some cryptography
requests. Treat that possibility as motivation for the project, not as a result
of this experiment. If the presentation states that commercial services are
becoming more restricted, support that claim with separate, current evidence.

This study runs only `qwen3.5:9b`; it does not test hosted providers, compare
moderation policies, measure access restrictions, or establish whether local
models are an adequate replacement for other services. Its results can describe
this model's answer accuracy on the reviewed question set as reasoning-step
counts vary. They cannot support claims about all local models, commercial model
performance, or provider restrictions. Keep this distinction clear in the
presentation and conclusions.

Public GSM8K questions or solutions may have appeared in training or tuning data.
The [GSM1k study by Zhang et al. (2024)](https://arxiv.org/html/2405.00332v1)
investigates overfitting to GSM8K and finds that it varies across models. It does
not establish contamination for the models in this project. Record provenance
and model release information, keep study questions out of prompt tuning and
worked examples, and describe GSM8K as a potentially exposed baseline. A held-out
split does not prove that an LLM has never seen the material. No additional
dataset is obtained here.

Cryptography requires domain knowledge and notation beyond arithmetic. Equal step
counts do not guarantee equal difficulty. Topic imbalance, ambiguous reference
answers, subjective step counting, scoring errors, refusals, output truncation,
model updates, correlated templates, small samples, and uneven request failures
can affect comparisons. The analysis cannot validate answers or infer missing
planned requests from observed records; those checks belong upstream. Partial
reports with rejected records must be reviewed before use.

Results may help assess when AI-assisted cryptographic reasoning needs independent
verification in security education, code review, and protocol analysis. Classroom
question accuracy does not prove that a model can safely design cryptography,
validate a security proof, or break a deployed system. The study complements the
capability-benchmarking approach in AICrypto without reproducing its full benchmark.
Actual conclusions remain pending real experiments.
