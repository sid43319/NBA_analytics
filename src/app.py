from pathlib import Path
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Basketball Analytics Lab", layout="wide")

st.title("Basketball Analytics Lab")
st.write("My first sports analytics tool")

DATA_PATH = Path("data/raw/player_stats_traditional_rs.csv")

if not DATA_PATH.exists():
    st.error(f"Could not find {DATA_PATH}")
    st.stop()

df = pd.read_csv(DATA_PATH)

st.subheader("Dataset Preview")
st.dataframe(df.head(20), use_container_width=True)

st.subheader("Columns")
st.write(df.columns.tolist())

numeric_cols = df.select_dtypes(include="number").columns.tolist()

if numeric_cols:
    selected_col = st.selectbox("Choose a numeric column", numeric_cols)
    st.subheader(f"Summary for {selected_col}")
    st.write(df[selected_col].describe())

    st.line_chart(df[selected_col].dropna().reset_index(drop=True))
else:
    st.warning("No numeric columns found in this dataset.")