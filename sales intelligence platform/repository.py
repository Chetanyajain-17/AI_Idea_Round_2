
import streamlit as st
import pandas as pd


def initialize_repository():

    for key in [
        "lead_repository",
        "purchase_history",
        "opportunities",
        "campaign_history"
    ]:
        if key not in st.session_state:
            st.session_state[key] = pd.DataFrame()


def read_uploaded_file(file):

    if file.name.lower().endswith(".csv"):
        df = pd.read_csv(file)
    else:
        df = pd.read_excel(file)

    df.columns = df.columns.str.strip().str.lower()

    return df.fillna("")


def add_leads(df):

    df = df.copy()
    df.columns = df.columns.str.strip().str.lower()

    combined = pd.concat([
        st.session_state.lead_repository,
        df
    ], ignore_index=True).fillna("")

    if "email" in combined.columns:

        combined["email"] = (
            combined["email"]
            .astype(str)
            .str.strip()
            .str.lower()
        )

        valid = combined[combined["email"] != ""]
        missing = combined[combined["email"] == ""]

        combined = pd.concat([
            valid.drop_duplicates(
                subset=["email"],
                keep="last"
            ),
            missing.drop_duplicates()
        ], ignore_index=True)

    else:
        combined = combined.drop_duplicates()

    st.session_state.lead_repository = combined


def render_repository():

    initialize_repository()

    st.header("Organisation-wide Lead Repository")

    uploaded = st.file_uploader(
        "Upload generated leads",
        type=["csv", "xlsx"],
        key="repository_upload"
    )

    if uploaded and st.button("Import Leads"):

        try:
            add_leads(read_uploaded_file(uploaded))
            st.success("Leads imported successfully.")
        except Exception as exc:
            st.error(str(exc))

    df = st.session_state.lead_repository

    st.metric("Total Leads", len(df))

    if not df.empty:

        filtered = df.copy()

        if "company" in df.columns:

            companies = st.multiselect(
                "Filter Companies",
                sorted(df["company"].astype(str).unique())
            )

            if companies:
                filtered = filtered[
                    filtered["company"].isin(companies)
                ]

        st.dataframe(filtered, use_container_width=True)

        st.download_button(
            "Export Leads",
            filtered.to_csv(index=False),
            "lead_repository.csv",
            "text/csv"
        )


def render_purchase_history():

    initialize_repository()

    st.header("Customer Purchase Intelligence")

    st.info(
        "Optional module. Purchase history is not "
        "required to use the intelligence engine."
    )

    template = pd.DataFrame(columns=[
        "company",
        "product",
        "category",
        "vendor",
        "purchase_date",
        "quantity",
        "deal_value"
    ])

    st.download_button(
        "Download Purchase Template",
        template.to_csv(index=False),
        "purchase_template.csv",
        "text/csv"
    )

    uploaded = st.file_uploader(
        "Upload Customer Purchase History",
        type=["csv", "xlsx"],
        key="purchase_upload"
    )

    if uploaded and st.button("Import Purchases"):

        try:
            df = read_uploaded_file(uploaded)

            required = {"company", "product"}

            if not required.issubset(df.columns):
                st.error("Company and product columns are required.")
                return

            st.session_state.purchase_history = (
                pd.concat([
                    st.session_state.purchase_history,
                    df
                ], ignore_index=True)
                .drop_duplicates()
            )

            st.success("Purchase records imported.")

        except Exception as exc:
            st.error(str(exc))

    st.dataframe(
        st.session_state.purchase_history,
        use_container_width=True
    )
