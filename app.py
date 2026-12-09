import streamlit as st
from data_logic import DataManager
from transformers import pipeline

st.set_page_config(page_title="Data Quality Checker", layout="wide")
st.title("Data Quality Checker")
st.caption("Analyze and clean CSV files locally. Cleaning changes are previewed before download.")

@st.cache_resource
def load_ai():
    return pipeline("text2text-generation", model="google/flan-t5-base")

uploaded_file = st.file_uploader("Upload your CSV file", type=["csv"])

if uploaded_file is not None:
    dm = DataManager(uploaded_file)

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
    if st.button("Preview cleaned CSV"):
        try:
            numeric_fill_value = float(numeric_fill)
        except ValueError:
            numeric_fill_value = numeric_fill
        cleaned_df = dm.clean_data(
            numeric_fill_value=numeric_fill_value,
            text_fill_value=text_fill,
        )
        st.success("Preview the result, then download it if it looks right.")
        st.dataframe(cleaned_df.head())
        st.download_button(
            "Download cleaned CSV",
            data=cleaned_df.to_csv(index=False),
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
            with st.spinner("Loading the local model and generating a suggestion..."):
                ai_brain = load_ai()
                prompt = (
                    f"These CSV columns have missing values: {missing_summary}. "
                    "Give a short, cautious data-cleaning suggestion without assuming "
                    "that zero or an average is always appropriate."
                )
                insight = ai_brain(prompt, max_length=100)[0]["generated_text"]
            st.info(insight)