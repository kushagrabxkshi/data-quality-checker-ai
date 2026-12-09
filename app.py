import hashlib
import json

import pandas as pd
import streamlit as st
from data_logic import DataManager

st.set_page_config(page_title="Data Quality Checker", layout="wide")
st.title("Data Quality Checker")
st.caption("Analyze and clean CSV files locally. Cleaning changes are previewed before download.")

@st.cache_resource
def load_ai():
    from transformers import pipeline

    return pipeline("text2text-generation", model="google/flan-t5-base")

uploaded_file = st.file_uploader("Upload your CSV file", type=["csv"])

if uploaded_file is not None:
    try:
        dm = DataManager(uploaded_file)
    except (
        UnicodeDecodeError,
        pd.errors.EmptyDataError,
        pd.errors.ParserError,
    ) as exc:
        st.error(f"Could not read uploaded CSV: {exc}")
        st.stop()

    st.subheader("CSV preview")
    st.dataframe(dm.df.head())

    st.subheader("Quality report")
    issues = dm.analyze_issues()

    col1, col2, col3 = st.columns(3)
    col1.metric("Rows", issues["rows"])
    col2.metric("Duplicates", issues["duplicates"])
    col3.metric("Columns with missing values", len(issues["missing"]))
    if issues['missing']:
        st.dataframe(
            [{"Column": column, "Missing values": count} for column, count in issues["missing"].items()]
        )
    else:
        st.success("No missing values found.")

    st.subheader("Clean a copy")
    numeric_fill = st.text_input("Fill missing numeric cells with", value="0")
    text_fill = st.text_input("Fill missing text cells with", value="Unknown")
    uploaded_bytes = uploaded_file.getvalue()
    preview_signature = (
        uploaded_file.name,
        hashlib.sha256(uploaded_bytes).hexdigest(),
        numeric_fill,
        text_fill,
    )

    if st.button("Preview cleaned CSV"):
        try:
            numeric_fill_value = float(numeric_fill)
        except ValueError:
            numeric_fill_value = numeric_fill
        cleaned_df = dm.clean_data(
            numeric_fill_value=numeric_fill_value,
            text_fill_value=text_fill,
        )
        st.session_state["cleaned_preview"] = {
            "signature": preview_signature,
            "csv": cleaned_df.to_csv(index=False),
            "head": cleaned_df.head(),
        }

    cleaned_preview = st.session_state.get("cleaned_preview")
    if cleaned_preview and cleaned_preview["signature"] != preview_signature:
        del st.session_state["cleaned_preview"]
        cleaned_preview = None

    if cleaned_preview:
        st.success("Preview the result, then download it if it looks right.")
        st.dataframe(cleaned_preview["head"])
        st.download_button(
            "Download cleaned CSV",
            data=cleaned_preview["csv"],
            file_name=f"{uploaded_file.name.rsplit('.', 1)[0]}-cleaned.csv",
            mime="text/csv",
        )

    st.subheader("Optional local AI suggestion")
    st.caption(
        "The model is downloaded from Hugging Face on first use and runs locally. "
        "Only column names and missing-value counts are included in its prompt."
    )
    if st.button("Generate suggestion"):
        missing_summary = ", ".join(
            f"{column}: {count}" for column, count in issues["missing"].items()
        )
        if not missing_summary:
            st.info("There are no missing values to make a suggestion about.")
        else:
            try:
                with st.spinner("Loading the local model and generating a suggestion..."):
                    ai_brain = load_ai()
                    prompt = (
                        f"These CSV columns have missing values: {missing_summary}. "
                        "Give a short, cautious data-cleaning suggestion without assuming "
                        "that zero or an average is always appropriate."
                    )
                    insight = ai_brain(prompt, max_length=100)[0]["generated_text"]
                st.info(insight)
            except ModuleNotFoundError as exc:
                if exc.name not in {"transformers", "torch"}:
                    raise
                st.error(
                    "AI dependencies are not installed. Install them with "
                    "`python -m pip install '.[app,ai]'`."
                )

    st.download_button(
        "Download quality report (JSON)",
        data=json.dumps(
            {
                "source": uploaded_file.name,
                "analysis": issues,
            },
            indent=2,
            ensure_ascii=False,
        ),
        file_name=f"{uploaded_file.name.rsplit('.', 1)[0]}-quality-report.json",
        mime="application/json",
    )