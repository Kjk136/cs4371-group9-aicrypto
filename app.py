"""Minimal dashboard for the CS 4371 Group 9 research project."""

# AI-assisted scaffolding: OpenAI Codex. Verification is recorded in AI_AUDIT.md.

import streamlit as st

st.set_page_config(page_title="AICrypto | Group 9", layout="wide")

st.title("AICrypto: Reasoning Complexity and LLM Accuracy")
st.caption("CS 4371 · Computer System Security · Group 9")
st.write(
    "Investigate how LLM accuracy changes as cryptographic problems require "
    "more reasoning steps, using GSM8K as a mathematical reasoning baseline."
)
st.info(
    "Dashboard foundation: datasets, LLM integration, experiment execution, "
    "and answer evaluation are not implemented. Standalone statistical analysis "
    "is available through the CLI; dashboard integration is pending."
)

st.subheader("Experiment setup")
dataset_column, model_column, complexity_column = st.columns(3)
with dataset_column:
    st.selectbox("Dataset", ["GSM8K", "Cryptography"])
with model_column:
    st.selectbox("LLM", ["Not configured"], disabled=True)
with complexity_column:
    st.selectbox("Reasoning complexity", ["Simple", "Intermediate", "Complex", "All"])

# Enable this only when the team integrates a real experiment runner.
st.button("Run Experiment", disabled=True, type="primary")
st.caption("Selections are UI placeholders. No data is loaded and no experiments run.")

st.subheader("Results")
# Empty columns describe the proposed output; no sample results are generated.
st.dataframe(
    {
        "Question ID": [],
        "Model identifier": [],
        "Dataset": [],
        "Complexity level": [],
        "Extracted answer": [],
        "Expected answer": [],
        "Correctness": [],
    },
    hide_index=True,
    width="stretch",
)
st.caption("No experimental results are available.")

graph_column, findings_column = st.columns(2)
with graph_column:
    st.subheader("Accuracy graphs")
    st.info("Dashboard integration pending. No evaluated results have been loaded.")
with findings_column:
    st.subheader("Statistical findings")
    st.info("Actual experimental findings are pending. See analysis/ for the standalone tool.")
