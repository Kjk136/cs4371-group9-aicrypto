"""Explore the team's saved, preliminary model comparison without API calls."""

import csv

import pandas as pd
import streamlit as st

from analysis.compare_models_csv import (
    DATASETS,
    DEFAULT_INPUT,
    DIFFICULTIES,
    dataset_for,
    read_data,
    summarize,
)


def answer_details(rows, models):
    """Show each saved answer, including blanks excluded from the match rate."""
    details = []
    for row in rows:
        reference = (row.get("verified_answer") or "").strip()
        for model in models:
            answer = (row.get(model) or "").strip()
            outcome = "Unscored" if not answer else "Match" if answer == reference else "Different"
            details.append({
                "Question ID": row["question_id"],
                "Dataset": dataset_for(row["question_id"]),
                "Difficulty": row["difficulty"],
                "Model": model.removesuffix("_answer"),
                "Reference answer": reference,
                "Model answer": answer,
                "Outcome": outcome,
            })
    return details


st.set_page_config(page_title="AICrypto | Group 9", layout="wide")
st.title("AICrypto: Model comparison")
st.caption("CS 4371 · Computer System Security · Group 9")
st.write("Explore the team's saved cryptography and GSM8K results by model and difficulty.")
st.info(
    "These are preliminary exact-match results from the manually cleaned CSV. "
    "Reference answers and step labels still need review. The dashboard displays "
    "saved responses and does not run models or require API keys."
)

try:
    all_rows, all_models = read_data(DEFAULT_INPUT)
    if not all_rows:
        raise ValueError("The results file contains no questions.")
    if any(dataset_for(row["question_id"]) == "Unknown" for row in all_rows):
        raise ValueError("A question ID does not identify a known dataset.")
    if any(not (row.get("verified_answer") or "").strip() for row in all_rows):
        raise ValueError("A question is missing its reference answer.")
except (OSError, ValueError, csv.Error) as exc:
    st.error(f"Could not load saved results: {exc}")
    st.stop()

dataset_column, model_column, difficulty_column = st.columns(3)
with dataset_column:
    dataset = st.selectbox("Dataset", ("All", *DATASETS))
with model_column:
    model_names = [model.removesuffix("_answer") for model in all_models]
    selected_model = st.selectbox("Model", ("All", *model_names))
with difficulty_column:
    difficulty = st.selectbox("Difficulty", ("All", *DIFFICULTIES))

rows = [
    row for row in all_rows
    if (dataset == "All" or dataset_for(row["question_id"]) == dataset)
    and (difficulty == "All" or row["difficulty"] == difficulty)
]
models = [
    model for model in all_models
    if selected_model == "All" or model.removesuffix("_answer") == selected_model
]
# Reuse the CLI calculation so the dashboard and exported tables agree.
overall, breakdown, _ = summarize(rows, models)

st.subheader("Comparison")
st.caption(
    "Exact-match rate = matching nonblank answers ÷ nonblank answers. "
    "Unscored responses are shown in coverage and excluded from the rate. "
    "Matching compares the saved answer strings exactly after trimming whitespace."
)
summary = pd.DataFrame([
    {
        "Model": result["model"],
        "Matches": result["matches"],
        "Answered": result["answered"],
        "Unscored": result["blank"],
        "Questions": result["total_questions"],
        "Match rate (%)": round(result["match_rate"] * 100, 1)
        if result["match_rate"] is not None else None,
    }
    for result in overall
])
st.dataframe(summary, hide_index=True, width="stretch")
chart_data = summary.dropna(subset=["Match rate (%)"]).set_index("Model")[["Match rate (%)"]]
if chart_data.empty:
    st.info("No answered responses are available for these filters.")
else:
    st.bar_chart(chart_data, y_label="Exact-match rate (%)")

st.subheader("Results by dataset and difficulty")
groups = [
    {
        "Model": item["model"], "Dataset": item["dataset"],
        "Difficulty": item["difficulty"], "Matches": item["matches"],
        "Answered": item["answered"],
        "Unscored": item["total_questions"] - item["answered"],
        "Questions": item["total_questions"],
        "Match rate (%)": round(item["match_rate"] * 100, 1)
        if item["match_rate"] is not None else None,
    }
    for item in breakdown if item["total_questions"]
]
st.dataframe(pd.DataFrame(groups), hide_index=True, width="stretch")

st.subheader("Saved answers")
st.caption("A different answer is an exact-string mismatch and may require human interpretation.")
st.dataframe(pd.DataFrame(answer_details(rows, models)), hide_index=True, width="stretch")
