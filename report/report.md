# AICrypto · Does reasoning length predict model accuracy?

**CS 4371 Computer System Security · Group 9**

We expected models to make more mistakes as the number of reasoning steps increased. We gave three models the same 180 questions, half toy cryptography and half grade-school math. **The pilot showed no consistent decline from Simple to Complex.** It also showed why coverage matters. Two models had perfect exact-match rates on the Simple cryptography answers they supplied, but both left questions in that group without a usable answer.

## 1. What we tested

The [development pilot](../data/README.md) has 30 questions in each dataset and difficulty group. We used the same questions and prompt for all three models. The prompt asked for brief reasoning and a line starting with `Final answer:`. The runner sent the question text and these instructions. The reference answer, step count, and difficulty label stayed in the dataset.

| Dataset | Questions | How we counted steps |
| --- | ---: | --- |
| Toy cryptography | 90 | One four-bit XOR and one substitution-table lookup per block. The one-, two-, and three-block questions have 2, 4, and 6 prescribed operations. |
| GSM8K | 90 | Counted binary arithmetic operations in the marked calculations from the reference solution. |

For example, in `crypto-cbc-1-001`, XORing the plaintext digit `C` with the starting value `9` gives `5`. The supplied substitution table maps `5` to `0`, so `0` is the final ciphertext digit. That is one XOR and one lookup.

We grouped 1–2 operations as **Simple**, 3–5 as **Intermediate**, and 6 or more as **Complex**. These counts describe the reference procedure. They are provisional estimates of complexity, and an alternative solution can take a different number of steps. [Dataset manifest](../data/prepared/manifest.json) · [Study methodology](../analysis/METHODOLOGY.md)

## 2. How we collected and compared answers

Qwen ran on a local machine through Ollama. Gemini and GPT ran through their hosted APIs. Each final response file contains one record per question. We aligned the runs by question ID, extracted each final answer, and kept the raw responses and run settings for inspection.

| Model | Settings and run notes |
| --- | --- |
| Qwen 3.5 9B | Thinking disabled, temperature 0, and a 1,024-token output limit. Fifteen responses were replaced after rerunning those questions with a 2,048-token limit. [Run metadata](../results/runs/qwen9b-all-180-20261129T224728Z-6558d6/metadata.json) · [Repair manifest](../results/runs/qwen9b-all-180-20261129T224728Z-6558d6/repair_manifest.json) |
| Gemini 3.5 Flash-Lite | 4,096-token output limit with provider-default settings. The initial full run saved 23 answers and hit rate limits on the other 157 requests. The recovery run paced requests at 12 per minute and collected all 157 missing answers. [Run metadata](../results/runs/gemini-20261130T023701Z-91a7d5/metadata.json) |
| GPT-6.1 Terra | 4,096-token output limit with provider-default settings. The saved full run completed 180 requests. [Run metadata](../results/runs/openai-20261130T030900Z-829264/metadata.json) |

The analysis uses the [checked-in cleaned CSV](../results/all-models-180-final.csv). It includes manual formatting edits across models, such as dropping units and normalizing numeric forms. The comparison checks whether each nonblank cleaned answer equals the stored reference string. The separate [raw answer export](../results/all-models-180.csv) shows the extracted answers before cleaning.

- **Coverage** is the number of nonblank answers divided by the 180 questions planned.
- **Exact-match rate** is the number of matches divided by the nonblank answers for that model or group.
- **Blanks** are tracked separately. Three Qwen responses had no final answer and were marked unscorable. Six OpenAI responses had a final-answer line but said that the result could not be determined. The cleaned CSV leaves those cells blank. All nine blanks are in Simple cryptography. [Review notes](../data/REVIEW_NOTES.md)

## 3. What we found

| Model | Answers included | Blank | Exact matches | Match rate among included answers |
| --- | ---: | ---: | ---: | ---: |
| Gemini 3.5 Flash-Lite | 180 / 180 | 0 | 172 | 95.6% |
| Qwen 3.5 9B | 177 / 180 | 3 | 167 | 94.4% |
| GPT-6.1 Terra | 174 / 180 | 6 | 171 | 98.3% |

![Answer coverage by model showing 180 Gemini, 177 Qwen, and 174 GPT answers.](../results/model-comparison/answer_coverage.png)

*Figure 1. Gemini had the broadest coverage. GPT had the highest match rate among answers included in its score.*

### Difficulty and dataset

![Grouped bars comparing exact-match rates by model and difficulty in cryptography and GSM8K.](../results/model-comparison/match_rate_by_dataset_difficulty.png)

*Figure 2. Each label shows matches over answers included. There were 30 planned questions in each group.*

Qwen’s cryptography match rate was flat from Simple to Intermediate, then declined from 30/30 at Intermediate to 28/30 at Complex. The other model and dataset combinations stayed flat, rose, or changed direction. All three models matched the reference on all 30 Intermediate cryptography questions. On GSM8K, all three matched more Complex answers than Intermediate answers.

The Simple cryptography group illustrates the effect of the denominator. Qwen matched 27 of the 27 included answers, and GPT matched 24 of 24. Against all 30 planned questions, those counts are 27/30 and 24/30. Gemini supplied answers for all 30 and matched 28. [Group-level counts](../results/model-comparison/difficulty_summary.csv)

![Heatmap of exact-match rates with matched and included counts for each model, dataset, and difficulty.](../results/model-comparison/match_rate_heatmap.png)

*Figure 3. The heatmap is a compact view of the same group-level comparison.*

### Comparing the same answered questions

As a check on the different denominators, we counted matches again using the **171 questions with a nonblank answer from all three models**. This shows how the scores compare on shared coverage. It excludes the nine Simple cryptography questions with a blank in at least one model column.

| Model | Exact matches on the shared 171 | Exact-match rate |
| --- | ---: | ---: |
| Gemini 3.5 Flash-Lite | 164 / 171 | 95.9% |
| Qwen 3.5 9B | 161 / 171 | 94.2% |
| GPT-6.1 Terra | 168 / 171 | 98.2% |

## 4. What the pilot can tell us

The pilot does not show a steady drop as the number of counted operations rises. The models were close to the ceiling in many groups, and the wording and answer format mattered. The phrase “P1 onward” prompted some models to question how many plaintext blocks they were supposed to use. That concentrated all missing scores in the nominally easiest cipher group.

The results are descriptive. Each group has 30 questions, and the pilot records a single retained answer per model and question. The cipher problems share a template and have only 16 possible outputs. GSM8K is a public arithmetic baseline with a different step-count rule. The models’ token limits and thinking settings differed, and the references still need full human review. These factors limit what we can attribute to reasoning length or generalize to other models.

For a stronger follow-up, we would clarify the finite block count, independently review the reference answers and step labels, agree on normalization rules before scoring, and compare models on the same set of eligible questions. The Streamlit dashboard shows the saved answers, coverage, and exact-match comparisons with dataset, model, and difficulty filters. New experiments run through the CLI. A full evaluator that produces scored JSONL remains to be integrated. [Application status and setup](../README.md#what-works-in-this-version)

## 5. Where the study came from

The original AICrypto benchmark inspired our choice to evaluate cryptographic reasoning. Its §3.3 cites Kulal et al.’s **SPoC** (2019) when introducing a multi-attempt success metric. **CREBench** (2026) explicitly follows AICrypto’s agent framework in §4.1 and applies it to cryptographic binary reverse engineering. Our pilot compares final-answer matches across reasoning categories. [Research lineage and verified citations](../ARCHAEOLOGY.md)

## Class walkthrough

| Time | What to show |
| --- | --- |
| 2 min | Introduce the hypothesis and explain how XOR plus lookup produces a two-operation cipher block. |
| 2 min | Show how the three models received the same questions and how we extracted final answers. |
| 4 min | Use Figure 1 and the overall table to explain coverage, then Figure 2 to show why the difficulty trend is mixed. |
| 2 min | Discuss the “P1 onward” example and the 171-question comparison. Close with what we would change before a larger study. |

For a live demo, launch the dashboard and filter to **Cryptography → Simple**. Show how the match rates change when you account for the blanks in that group. The dashboard and plot generator use the checked-in data without model calls.

```bash
python -m streamlit run app.py --server.address 127.0.0.1
python -m analysis.compare_models_csv --input results/all-models-180-final.csv --output-dir .local-analysis/class-demo
```
