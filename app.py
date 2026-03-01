import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import os
from datetime import datetime
from auth import create_user_table, signup_user, login_user

# ---------------- PAGE CONFIG ----------------
st.set_page_config(
    page_title="Data Quality Assurance Analyzer",
    page_icon="📊",
    layout="wide"
)

# ---------------- CSS (FINAL DROPDOWN + LOGIN FIX) ----------------
st.markdown("""
<style>

/* APP BACKGROUND */
.stApp {
    background: linear-gradient(135deg, #f3e8ff, #ede9fe);
}

/* FORCE TEXT BLACK */
* {
    color: #000000 !important;
}

/* SIDEBAR */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #c4b5fd, #a78bfa);
}

/* BUTTONS */
.stButton > button {
    background: linear-gradient(90deg, #7c3aed, #a78bfa);
    color: white !important;
    border-radius: 12px;
    padding: 8px 22px;
    border: none;
}

/* ---------- INPUTS (LOGIN EMAIL / PASSWORD) ---------- */
div[data-baseweb="input"] {
    background-color: #ffffff !important;
    border-radius: 12px !important;
    border: 1px solid #a78bfa !important;
}
div[data-baseweb="input"] input {
    background-color: #ffffff !important;
    color: #000000 !important;
}

/* ---------- SELECTBOX (DROPDOWN FIX) ---------- */
div[data-baseweb="select"] > div {
    background-color: #ffffff !important;
    color: #000000 !important;
    border: 1px solid #a78bfa !important;
    border-radius: 10px !important;
}

/* DROPDOWN MENU */
div[data-baseweb="popover"],
ul[role="listbox"] {
    background-color: #ffffff !important;
}

/* DROPDOWN OPTIONS */
li[role="option"] {
    background-color: #ffffff !important;
    color: #000000 !important;
}
li[role="option"]:hover {
    background-color: #ede9fe !important;
}

/* FILE UPLOADER */
[data-testid="stFileUploader"],
[data-testid="stFileUploaderDropzone"] {
    background-color: #faf5ff !important;
    border-radius: 14px !important;
    border: 2px dashed #a78bfa !important;
}
[data-testid="stFileUploader"] button {
    background-color: #ffffff !important;
    color: #000000 !important;
    border: 1px solid #a78bfa !important;
}

</style>
""", unsafe_allow_html=True)

# ---------------- INIT ----------------
create_user_table()

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if "datasets" not in st.session_state:
    st.session_state.datasets = {}

# ---------------- AUTH PAGE ----------------


def auth_page():
    st.title("📊 Data Quality Assurance Analyzer")

    tab1, tab2 = st.tabs(["🔐 Login", "📝 Sign Up"])

    with tab1:
        email = st.text_input("Email")
        password = st.text_input("Password", type="password")
        if st.button("Login"):
            if login_user(email, password):
                st.session_state.logged_in = True
                st.rerun()
            else:
                st.error("Invalid email or password")

    with tab2:
        email = st.text_input("Email", key="s1")
        password = st.text_input("Password", type="password", key="s2")
        confirm = st.text_input("Confirm Password", type="password", key="s3")
        if st.button("Create Account"):
            if password != confirm:
                st.error("Passwords do not match")
            elif signup_user(email, password):
                st.success("Account created successfully. Please login.")
            else:
                st.error("Email already exists")

# ---------------- DASHBOARD ----------------


def dashboard():
    st.title("📊 Data Quality Assurance Analyzer")

    menu = st.sidebar.radio(
        "Dashboard Menu",
        [
            "Upload Dataset",
            "Missing Values",
            "Duplicate Rows",
            "Visualizations",
            "Data Quality Score",
            "Clean Dataset"
        ]
    )

    if st.sidebar.button("Logout"):
        st.session_state.logged_in = False
        st.session_state.datasets.clear()
        st.rerun()

    uploaded_files = st.file_uploader(
        "Upload CSV or Excel files",
        type=["csv", "xlsx"],
        accept_multiple_files=True
    )

    if uploaded_files:
        for file in uploaded_files:
            if file.name not in st.session_state.datasets:
                df = pd.read_csv(file) if file.name.endswith(
                    ".csv") else pd.read_excel(file)
                st.session_state.datasets[file.name] = df

    if not st.session_state.datasets:
        st.info("Please upload at least one dataset to continue")
        return

    dataset_name = st.selectbox(
        "Select Dataset", list(st.session_state.datasets.keys()))
    df = st.session_state.datasets[dataset_name]

    if menu == "Upload Dataset":
        st.dataframe(df.head())

    elif menu == "Missing Values":
        st.dataframe(df.isnull().sum())

    elif menu == "Duplicate Rows":
        st.write("Duplicate rows:", df.duplicated().sum())

    elif menu == "Visualizations":
        chart = st.selectbox(
            "Chart Type", ["Pie Chart", "Bar Chart", "Histogram", "Line Graph"])

        if chart in ["Pie Chart", "Bar Chart"]:
            col = st.selectbox("Categorical Column",
                               df.select_dtypes(include="object").columns)
            counts = df[col].value_counts().head(10)
            fig, ax = plt.subplots()
            if chart == "Pie Chart":
                ax.pie(counts, labels=counts.index, autopct="%1.1f%%")
            else:
                counts.plot(kind="bar", ax=ax)
            st.pyplot(fig)
        else:
            col = st.selectbox("Numerical Column",
                               df.select_dtypes(include=np.number).columns)
            fig, ax = plt.subplots()
            if chart == "Histogram":
                ax.hist(df[col].dropna(), bins=20)
            else:
                ax.plot(df[col].dropna().reset_index(drop=True))
            st.pyplot(fig)

    elif menu == "Data Quality Score":
        total = df.size
        missing = df.isnull().sum().sum()
        duplicates = df.duplicated().sum()
        score = max(0, int(100 - ((missing + duplicates) / total) * 100))
        st.progress(score / 100)
        st.success(f"Data Quality Score: {score} / 100")

    elif menu == "Clean Dataset":
        if st.button("Clean Dataset"):
            clean = df.copy()

            for col in ["age", "visit_cost", "blood_pressure"]:
                if col in clean.columns:
                    clean[col] = pd.to_numeric(clean[col], errors="coerce")
                    clean.loc[clean[col] < 0, col] = np.nan
                    clean[col].fillna(clean[col].median(), inplace=True)

            clean.drop_duplicates(inplace=True)

            os.makedirs("versions", exist_ok=True)
            filename = f"cleaned_{dataset_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            path = os.path.join("versions", filename)
            clean.to_csv(path, index=False)

            st.success("Dataset cleaned successfully")
            with open(path, "rb") as f:
                st.download_button(
                    "Download Cleaned Dataset (CSV)",
                    f,
                    file_name=filename,
                    mime="text/csv"
                )


# ---------------- MAIN ----------------
if not st.session_state.logged_in:
    auth_page()
else:
    dashboard()
