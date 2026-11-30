# Software tests

Run from the repository root:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Use `python` in an activated environment or on Linux. Tests use the standard-library
`unittest` runner. No API, external service, or real experiment is invoked.
`test_analysis.py` uses synthetic records only. `test_dataset.py` checks the pinned
GSM8K source and development selection plus original toy-cipher records; it does
not evaluate any model or replace the required human review. `test_experiment.py`
uses fake providers to check runner selection, prompt privacy, output/error records,
metadata, and OpenAI API request construction; it makes no network/API calls and
requires no API key.

`fixtures/synthetic_evaluated.jsonl` contains ten artificial evaluated records,
identified by run ID `SYNTHETIC_TEST_ONLY`. They are arithmetic fixtures, not dataset
questions or model findings. Additional edge cases are constructed in test functions.
Generated exports go to temporary directories and are removed by the tests.

The expected values can be checked by hand:

| Synthetic grouping | Correct/scored trials | Expected accuracy |
| --- | --- | --- |
| Overall | 6/10 | 60% |
| model-a | 3/6 | 50% |
| model-b | 3/4 | 75% |
| GSM8K | 4/5 | 80% |
| Cryptography | 2/5 | 40% |
| Simple / step 1 | 3/4 | 75% |
| Intermediate / step 3 | 1/2 | 50% |
| Complex / step 6 | 2/4 | 50% |

There are six distinct questions and ten question/model pairs; each pair in this
fixture has one trial. Intermediate minus Simple is -25 percentage points.
A separate repetition test gives one question three correct trials and a second
question one incorrect trial: primary accuracy is `(1 + 0) / 2 = 50%`, while pooled
trial accuracy is `3 / 4 = 75%`. Tests also cover within-question mixed scores,
empty/all-failed input, missing/invalid fields, malformed JSON, duplicate trials,
metadata conflicts, run selection, missing steps, export preservation, and CLI exits.
These are manually verifiable expectations; human review of the tests is pending.

**Recorded verification:** 27 tests passed on Windows with Python 3.14.3 on
2026-11-26. Further component tests belong here as those components are developed.
On 2026-11-28, all 33 analysis and dataset tests passed on Windows with Python
3.13.7 and the declared dependencies.

On 2026-11-29, all 13 runner tests and all 6 dataset tests passed on macOS with
Python 3.14.3. A full run in that environment had four analysis test failures or
errors because Matplotlib was not installed; the project requirements were not
installed in that environment. The [class report](../report/report.md) describes
the saved model runs. This automated suite uses fake providers.
