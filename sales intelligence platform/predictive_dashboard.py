
import streamlit as st
import pandas as pd
import io
import re

from intelligence import (
    recommend_solutions,
    recommend_personas
)

from repository import initialize_repository


# ============================================================
# COLUMN ALIASES
# ============================================================

COLUMN_ALIASES = {

    "company": [
        "company",
        "company name",
        "companyname",
        "organization",
        "organisation",
        "organization name",
        "organisation name",
        "account",
        "account name",
        "accountname",
        "employer",
        "business name",
        "customer",
        "customer name",
        "client name",
        "current company",
        "company legal name",
        "company / organization"
    ],

    "name": [
        "name",
        "full name",
        "contact name",
        "lead name",
        "employee name",
        "person name"
    ],

    "title": [
        "title",
        "designation",
        "job title",
        "role",
        "persona",
        "position",
        "job designation",
        "current title",
        "current designation"
    ],

    "email": [
        "email",
        "email address",
        "email id",
        "work email",
        "business email",
        "corporate email",
        "official email"
    ],

    "industry": [
        "industry",
        "sector",
        "vertical",
        "industry type",
        "business sector",
        "company industry"
    ],

    "technologies": [
        "technologies",
        "technology",
        "tech stack",
        "technographics",
        "technology stack",
        "infrastructure",
        "existing technology",
        "technology used",
        "technologies used",
        "current technologies",
        "technology intelligence"
    ],

    "employee_count": [
        "employee count",
        "employees",
        "company size",
        "number of employees",
        "headcount",
        "total employees"
    ],

    "country": [
        "country",
        "location",
        "company country",
        "company location"
    ],

    "lead_status": [
        "lead status",
        "status",
        "contact status",
        "lead stage"
    ],

    "domain": [
        "domain",
        "website",
        "company website",
        "company domain",
        "website url"
    ],

    "linkedin": [
        "linkedin",
        "linkedin url",
        "linkedin profile",
        "linkedin id",
        "linkedin profile url"
    ],

    "product": [
        "product",
        "product name",
        "purchased product",
        "solution purchased"
    ],

    "category": [
        "category",
        "product category",
        "solution category"
    ],

    "vendor": [
        "vendor",
        "brand",
        "manufacturer",
        "oem"
    ]
}


# ============================================================
# COLUMN NORMALIZATION
# ============================================================

def clean_column_name(name):

    name = str(name).strip().lower()

    return re.sub(r"[^a-z0-9]", "", name)


def normalize_columns(df):

    df = df.copy()

    df.columns = [
        str(col).strip()
        for col in df.columns
    ]

    # Remove duplicate column headers
    df = df.loc[:, ~df.columns.duplicated()].copy()

    normalized_aliases = {}

    for standard, aliases in COLUMN_ALIASES.items():

        for alias in aliases + [standard]:

            normalized_aliases[
                clean_column_name(alias)
            ] = standard

    for standard in COLUMN_ALIASES:

        matching = [
            col for col in df.columns
            if normalized_aliases.get(
                clean_column_name(col)
            ) == standard
        ]

        if matching:

            values = df[matching].replace(
                r"^\s*$",
                pd.NA,
                regex=True
            )

            merged = values.bfill(axis=1).iloc[:, 0]

            df = df.drop(columns=matching)

            df[standard] = merged

    return df.fillna("")


# ============================================================
# MANUAL COLUMN MAPPING
# ============================================================

def render_column_mapping(df):

    df = df.copy()

    fields = {
        "company": "Company Name",
        "name": "Contact Name",
        "title": "Job Title / Designation",
        "email": "Email Address",
        "industry": "Industry",
        "technologies": "Technologies / Tech Stack",
        "employee_count": "Employee Count",
        "country": "Country",
        "lead_status": "Lead Status",
        "domain": "Company Domain",
        "linkedin": "LinkedIn Profile"
    }

    missing_fields = [
        field for field in fields
        if field not in df.columns
    ]

    if not missing_fields:
        return df

    with st.expander(
        "Dataset Column Mapping",
        expanded="company" not in df.columns
    ):

        st.caption(
            "Map any unrecognized Excel columns "
            "to the corresponding intelligence fields."
        )

        st.write(
            "Detected columns:",
            df.columns.tolist()
        )

        # Protect already recognized fields
        available_columns = [
            col for col in df.columns
            if col not in fields
        ]

        used_columns = set()

        for field in missing_fields:

            options = ["-- Not Available --"] + [
                col for col in available_columns
                if col not in used_columns
            ]

            selected = st.selectbox(

                fields[field] + (
                    " (Required)"
                    if field == "company"
                    else " (Optional)"
                ),

                options=options,

                key=f"predictive_mapping_{field}"
            )

            if selected != "-- Not Available --":

                used_columns.add(selected)

                df = df.rename(
                    columns={selected: field}
                )

                st.caption(
                    f"{selected} mapped to {field}"
                )

    return df


# ============================================================
# DATA CLEANING
# ============================================================

def clean_value(value):

    if pd.isna(value):
        return ""

    value = str(value).strip()

    if value.lower() in [
        "",
        "nan",
        "none",
        "null",
        "n/a",
        "na",
        "not available",
        "unknown",
        "-"
    ]:
        return ""

    return value


def combine_values(df, column):

    if column not in df.columns:
        return ""

    values = [
        clean_value(value)
        for value in df[column].tolist()
    ]

    values = [
        value for value in values
        if value
    ]

    unique_values = {}

    for value in values:

        unique_values.setdefault(
            value.casefold(),
            value
        )

    return ", ".join(unique_values.values())


def company_key(value):

    value = clean_value(value)

    return re.sub(
        r"\s+",
        " ",
        value
    ).casefold()


# ============================================================
# CUSTOMER PURCHASE HISTORY
# ============================================================

def get_purchase_history(company):

    purchases = st.session_state.get(
        "purchase_history",
        pd.DataFrame()
    )

    if purchases.empty:
        return ""

    purchases = normalize_columns(purchases)

    if "company" not in purchases.columns:
        return ""

    matched = purchases[
        purchases["company"]
        .apply(company_key)
        .eq(company_key(company))
    ]

    values = [

        combine_values(matched, "product"),

        combine_values(matched, "category"),

        combine_values(matched, "vendor")

    ]

    return ", ".join(
        value for value in values
        if value
    )


# ============================================================
# BULK PREDICTIVE INTELLIGENCE ENGINE
# ============================================================

def generate_bulk_intelligence(leads):

    leads = normalize_columns(leads)

    if "company" not in leads.columns:

        raise ValueError(
            "Company column is missing. "
            "Please complete the column mapping."
        )

    leads["company"] = (
        leads["company"].apply(clean_value)
    )

    leads = leads[
        leads["company"] != ""
    ].copy()

    leads["_company_key"] = (
        leads["company"].apply(company_key)
    )

    all_opportunities = []

    all_personas = []

    company_profiles = []

    grouped = leads.groupby("_company_key")

    for _, company_leads in grouped:

        company = company_leads[
            "company"
        ].iloc[0]

        # ----------------------------------------------------
        # Extract company information
        # ----------------------------------------------------

        industry = combine_values(
            company_leads,
            "industry"
        )

        technologies = combine_values(
            company_leads,
            "technologies"
        )

        country = combine_values(
            company_leads,
            "country"
        )

        employees = combine_values(
            company_leads,
            "employee_count"
        )

        domain = combine_values(
            company_leads,
            "domain"
        )

        existing_titles = []

        if "title" in company_leads.columns:

            existing_titles = [

                clean_value(title)

                for title in company_leads[
                    "title"
                ].tolist()

                if clean_value(title)

            ]

        purchases = get_purchase_history(company)

        # ----------------------------------------------------
        # Lead engagement analysis
        # ----------------------------------------------------

        interested_leads = 0

        contacted_leads = 0

        if "lead_status" in company_leads.columns:

            statuses = (
                company_leads["lead_status"]
                .astype(str)
                .str.strip()
                .str.lower()
            )

            interested_leads = int(
                statuses.isin([
                    "interested",
                    "qualified",
                    "positive response",
                    "meeting booked",
                    "opportunity"
                ]).sum()
            )

            contacted_leads = int(
                statuses.isin([
                    "contacted",
                    "follow up",
                    "follow-up",
                    "engaged",
                    "replied"
                ]).sum()
            )

        # ----------------------------------------------------
        # Generate solution recommendations
        # ----------------------------------------------------

        opportunities = recommend_solutions(

            company=company,

            technologies=technologies,

            industry=industry,

            purchases=purchases

        )

        if not opportunities.empty:

            opportunities = opportunities.copy()

            opportunities["Industry"] = (
                industry or "Unknown"
            )

            opportunities["Country"] = (
                country or "Unknown"
            )

            opportunities["Domain"] = domain

            opportunities["Total Leads"] = len(
                company_leads
            )

            opportunities["Interested Leads"] = (
                interested_leads
            )

            opportunities["Contacted Leads"] = (
                contacted_leads
            )

            opportunities["Existing Technologies"] = (
                technologies or "Not available"
            )

            opportunities["Purchase History"] = (
                purchases or "Not available"
            )

            # Engagement contributes to account priority,
            # not to the technical suitability of a product.

            engagement_bonus = min(
                15,
                interested_leads * 5 +
                contacted_leads * 2
            )

            opportunities["Engagement Bonus"] = (
                engagement_bonus
            )

            opportunities["Account Priority Score"] = (

                opportunities["Opportunity Score"]

                + engagement_bonus

            ).clip(upper=100)

            opportunities["Account Priority"] = (

                opportunities["Account Priority Score"]

                .apply(
                    lambda score:
                    "High" if score >= 75
                    else "Medium" if score >= 50
                    else "Low"
                )

            )

            # Evidence quality is not a probability

            if technologies and purchases:

                evidence_quality = (
                    "Technology + Purchase Evidence"
                )

            elif technologies:

                evidence_quality = (
                    "Technology Evidence"
                )

            elif purchases:

                evidence_quality = (
                    "Purchase Evidence"
                )

            else:

                evidence_quality = (
                    "Industry Evidence Only"
                )

            opportunities["Evidence Quality"] = (
                evidence_quality
            )

            all_opportunities.append(opportunities)

            # ------------------------------------------------
            # Next-best persona intelligence
            # ------------------------------------------------

            personas = recommend_personas(

                opportunities,

                existing_titles

            )

            if not personas.empty:

                personas["Industry"] = industry

                personas["Country"] = country

                personas["Domain"] = domain

                personas["Total Existing Leads"] = (
                    len(company_leads)
                )

                personas["Existing Personas"] = (
                    ", ".join(
                        sorted(set(existing_titles))
                    )
                )

                personas["Recommended Action"] = (

                    personas["Status"].apply(

                        lambda status:

                        "Identify and prospect this persona"

                        if status == "New Persona to Prospect"

                        else "Engage existing contact"

                    )

                )

                all_personas.append(personas)

        # ----------------------------------------------------
        # Company-level profile
        # ----------------------------------------------------

        top_score = 0

        top_solution = "More enrichment required"

        if not opportunities.empty:

            top_opportunity = (
                opportunities.sort_values(
                    "Account Priority Score",
                    ascending=False
                ).iloc[0]
            )

            top_score = int(
                top_opportunity[
                    "Account Priority Score"
                ]
            )

            top_solution = top_opportunity[
                "Product"
            ]

        company_profiles.append({

            "Company": company,

            "Industry": industry or "Unknown",

            "Country": country or "Unknown",

            "Domain": domain or "Not available",

            "Employees": employees or "Unknown",

            "Total Leads": len(company_leads),

            "Interested Leads": interested_leads,

            "Contacted Leads": contacted_leads,

            "Existing Personas": ", ".join(
                sorted(set(existing_titles))
            ),

            "Technologies": (
                technologies or "Not available"
            ),

            "Purchase History": (
                purchases or "Not available"
            ),

            "Identified Opportunities": len(
                opportunities
            ),

            "Top Recommended Product": top_solution,

            "Top Opportunity Score": top_score,

            "Intelligence Status": (

                "Recommendations Available"

                if not opportunities.empty

                else "More Enrichment Required"

            )

        })

    # ========================================================
    # COMBINE ALL COMPANY RESULTS
    # ========================================================

    profiles_df = pd.DataFrame(company_profiles)

    opportunities_df = (

        pd.concat(
            all_opportunities,
            ignore_index=True
        )

        if all_opportunities

        else pd.DataFrame()

    )

    personas_df = (

        pd.concat(
            all_personas,
            ignore_index=True
        )

        if all_personas

        else pd.DataFrame()

    )

    if not opportunities_df.empty:

        opportunities_df = (

            opportunities_df

            .sort_values(
                "Account Priority Score",
                ascending=False
            )

            .reset_index(drop=True)

        )

    if not personas_df.empty:

        personas_df = (

            personas_df

            .drop_duplicates()

            .sort_values(
                "Priority Score",
                ascending=False
            )

            .reset_index(drop=True)

        )

    if not profiles_df.empty:

        profiles_df = (

            profiles_df

            .sort_values(
                "Top Opportunity Score",
                ascending=False
            )

            .reset_index(drop=True)

        )

    return (

        profiles_df,

        opportunities_df,

        personas_df

    )


# ============================================================
# EXCEL EXPORT
# ============================================================

def export_intelligence(

    profiles,

    opportunities,

    personas

):

    output = io.BytesIO()

    with pd.ExcelWriter(

        output,

        engine="openpyxl"

    ) as writer:

        sheets = {

            "Company Intelligence": profiles,

            "Solution Opportunities": opportunities,

            "Next Best Personas": personas

        }

        for sheet_name, dataframe in sheets.items():

            dataframe.to_excel(

                writer,

                sheet_name=sheet_name,

                index=False

            )

            worksheet = writer.sheets[sheet_name]

            worksheet.freeze_panes = "A2"

            if not dataframe.empty:

                worksheet.auto_filter.ref = (
                    worksheet.dimensions
                )

            # Adjust Excel column widths

            for column_cells in worksheet.columns:

                column_letter = (
                    column_cells[0].column_letter
                )

                max_length = max(

                    len(str(cell.value or ""))

                    for cell in column_cells

                )

                worksheet.column_dimensions[
                    column_letter
                ].width = min(
                    max(max_length + 3, 15),
                    55
                )

    return output.getvalue()


# ============================================================
# STREAMLIT PREDICTIVE DASHBOARD
# ============================================================

def render_predictive_dashboard():

    initialize_repository()

    st.header("Predictive Sales Intelligence")

    st.caption(

        "Automatically analyse organisation-wide "
        "uploaded leads to identify potential "
        "solutions, priority accounts and "
        "next-best personas."

    )

    # ========================================================
    # LOAD LEAD REPOSITORY
    # ========================================================

    raw_leads = st.session_state.get(

        "lead_repository",

        pd.DataFrame()

    )

    if raw_leads.empty:

        st.warning(

            "No leads available. Please upload "
            "an Excel or CSV file in the "
            "Lead Repository first."

        )

        return

    leads = normalize_columns(raw_leads)

    # ========================================================
    # AUTOMATIC AND MANUAL COLUMN MAPPING
    # ========================================================

    if "company" not in leads.columns:

        st.warning(

            "Company column could not be "
            "detected automatically. Please map "
            "the company column below."

        )

    leads = render_column_mapping(leads)

    if "company" not in leads.columns:

        st.info(

            "Select the column containing company "
            "names to continue."

        )

        return

    # ========================================================
    # VALIDATE DATASET
    # ========================================================

    leads["company"] = (

        leads["company"]

        .apply(clean_value)

    )

    valid_leads = leads[

        leads["company"] != ""

    ].copy()

    if valid_leads.empty:

        st.error(

            "The selected company column does "
            "not contain valid company names."

        )

        return

    invalid_count = len(leads) - len(valid_leads)

    if invalid_count:

        st.warning(

            f"{invalid_count} records without valid "
            "company names will be skipped."

        )

    company_count = (

        valid_leads["company"]

        .apply(company_key)

        .nunique()

    )

    purchases = st.session_state.get(

        "purchase_history",

        pd.DataFrame()

    )

    # ========================================================
    # SOURCE DATA SUMMARY
    # ========================================================

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(

        "Uploaded Leads",

        len(raw_leads)

    )

    c2.metric(

        "Valid Leads",

        len(valid_leads)

    )

    c3.metric(

        "Unique Companies",

        company_count

    )

    c4.metric(

        "Purchase Records",

        len(purchases)

    )

    # ========================================================
    # DATA AVAILABILITY
    # ========================================================

    has_technologies = (

        "technologies" in valid_leads.columns

        and valid_leads["technologies"]

        .apply(clean_value)

        .ne("")

        .any()

    )

    has_industry = (

        "industry" in valid_leads.columns

        and valid_leads["industry"]

        .apply(clean_value)

        .ne("")

        .any()

    )

    if not has_technologies:

        st.info(

            "Technology information is unavailable. "
            "The engine will use available industry "
            "and purchase history signals."

        )

    if not has_industry:

        st.info(

            "Industry information is unavailable "
            "for the uploaded leads."

        )

    if (

        not has_technologies

        and not has_industry

        and purchases.empty

    ):

        st.warning(

            "The dataset contains insufficient "
            "solution-related evidence. Company "
            "profiles can still be generated, but "
            "solution recommendations may be empty. "
            "Apollo enrichment will be required."

        )

    with st.expander("Preview Normalized Dataset"):

        st.dataframe(

            valid_leads.head(100),

            use_container_width=True

        )

    # ========================================================
    # GENERATE PREDICTIVE INTELLIGENCE
    # ========================================================

    if st.button(

        "Generate Intelligence for All Companies",

        type="primary",

        key="generate_bulk_intelligence"

    ):

        try:

            with st.spinner(

                "Analysing uploaded leads and "
                "generating recommendations..."

            ):

                profiles, opportunities, personas = (

                    generate_bulk_intelligence(
                        valid_leads
                    )

                )

                st.session_state[

                    "bulk_company_profiles"

                ] = profiles

                st.session_state[

                    "opportunities"

                ] = opportunities

                st.session_state[

                    "bulk_persona_intelligence"

                ] = personas

                st.session_state[

                    "intelligence_lead_snapshot"

                ] = valid_leads.copy()

                st.session_state[

                    "intelligence_purchase_snapshot"

                ] = purchases.copy()

            st.success(

                "Predictive intelligence generated "
                "successfully."

            )

        except Exception as exc:

            st.error(

                f"Intelligence generation failed: {exc}"

            )

            return

    # ========================================================
    # CHECK EXISTING RESULTS
    # ========================================================

    if "bulk_company_profiles" not in st.session_state:

        return

    # Prevent displaying outdated results

    if (

        not valid_leads.equals(

            st.session_state.get(

                "intelligence_lead_snapshot",

                pd.DataFrame()

            )

        )

        or not purchases.equals(

            st.session_state.get(

                "intelligence_purchase_snapshot",

                pd.DataFrame()

            )

        )

    ):

        st.warning(

            "The lead dataset, column mapping or "
            "purchase history has changed. Please "
            "generate intelligence again."

        )

        return

    profiles = st.session_state[

        "bulk_company_profiles"

    ]

    opportunities = st.session_state[

        "opportunities"

    ]

    personas = st.session_state[

        "bulk_persona_intelligence"

    ]

    if profiles.empty:

        st.info("No valid company profiles found.")

        return

    # ========================================================
    # KPI DASHBOARD
    # ========================================================

    st.divider()

    st.subheader("Intelligence Overview")

    high_priority = 0

    missing_personas = 0

    accounts_with_opportunities = 0

    if not opportunities.empty:

        high_priority = len(

            opportunities[

                opportunities["Account Priority"]

                == "High"

            ]

        )

        accounts_with_opportunities = (

            opportunities["Company"].nunique()

        )

    if not personas.empty:

        missing_personas = len(

            personas[

                personas["Status"]

                == "New Persona to Prospect"

            ][["Company", "Persona"]]

            .drop_duplicates()

        )

    k1, k2, k3 = st.columns(3)

    k1.metric(

        "Companies Analysed",

        len(profiles)

    )

    k2.metric(

        "Solution Opportunities",

        len(opportunities)

    )

    k3.metric(

        "High Priority Opportunities",

        high_priority

    )

    k4, k5, k6 = st.columns(3)

    k4.metric(

        "New Personas to Prospect",

        missing_personas

    )

    k5.metric(

        "Accounts with Opportunities",

        accounts_with_opportunities

    )

    k6.metric(

        "Accounts Requiring Enrichment",

        len(profiles) - accounts_with_opportunities

    )

    # ========================================================
    # COMPANY FILTER
    # ========================================================

    selected_company = st.selectbox(

        "Filter by Company",

        ["All Companies"] +

        sorted(

            profiles["Company"]

            .unique()

            .tolist()

        ),

        key="predictive_company_filter"

    )

    filtered_profiles = profiles.copy()

    filtered_opportunities = opportunities.copy()

    filtered_personas = personas.copy()

    if selected_company != "All Companies":

        filtered_profiles = profiles[

            profiles["Company"]

            == selected_company

        ]

        if not opportunities.empty:

            filtered_opportunities = opportunities[

                opportunities["Company"]

                == selected_company

            ]

        if not personas.empty:

            filtered_personas = personas[

                personas["Company"]

                == selected_company

            ]

    # ========================================================
    # INTELLIGENCE TABS
    # ========================================================

    tab1, tab2, tab3, tab4, tab5 = st.tabs([

        "Company Intelligence",

        "Solution Intelligence",

        "Next-Best Personas",

        "Opportunity Analytics",

        "Data Quality"

    ])

    # ========================================================
    # TAB 1: COMPANY INTELLIGENCE
    # ========================================================

    with tab1:

        st.subheader("Company Intelligence Profiles")

        st.dataframe(

            filtered_profiles,

            use_container_width=True

        )

        st.download_button(

            "Download Company Profiles",

            filtered_profiles.to_csv(index=False),

            "company_intelligence.csv",

            "text/csv",

            key="download_company_profiles"

        )

    # ========================================================
    # TAB 2: SOLUTION INTELLIGENCE
    # ========================================================

    with tab2:

        st.subheader("Recommended Solutions")

        if filtered_opportunities.empty:

            st.info(

                "Insufficient evidence to recommend "
                "solutions for the selected accounts."

            )

        else:

            priorities = st.multiselect(

                "Filter Account Priority",

                ["High", "Medium", "Low"],

                default=["High", "Medium", "Low"],

                key="predictive_priority_filter"

            )

            result = filtered_opportunities[

                filtered_opportunities[

                    "Account Priority"

                ].isin(priorities)

            ].copy()

            minimum_score = st.slider(

                "Minimum Account Priority Score",

                min_value=0,

                max_value=100,

                value=0,

                key="predictive_score_filter"

            )

            result = result[

                result["Account Priority Score"]

                >= minimum_score

            ]

            st.dataframe(

                result,

                use_container_width=True

            )

            st.download_button(

                "Download Solution Opportunities",

                result.to_csv(index=False),

                "solution_opportunities.csv",

                "text/csv",

                key="download_solution_opportunities"

            )

    # ========================================================
    # TAB 3: NEXT-BEST PERSONAS
    # ========================================================

    with tab3:

        st.subheader("Next-Best Persona Recommendations")

        if filtered_personas.empty:

            st.info(

                "No persona recommendations available."

            )

        else:

            only_missing = st.checkbox(

                "Show only new personas to prospect",

                value=True,

                key="predictive_missing_personas"

            )

            persona_result = filtered_personas.copy()

            if only_missing:

                persona_result = persona_result[

                    persona_result["Status"]

                    == "New Persona to Prospect"

                ]

            st.dataframe(

                persona_result,

                use_container_width=True

            )

            st.download_button(

                "Download Persona Intelligence",

                persona_result.to_csv(index=False),

                "next_best_personas.csv",

                "text/csv",

                key="download_next_best_personas"

            )

    # ========================================================
    # TAB 4: OPPORTUNITY ANALYTICS
    # ========================================================

    with tab4:

        st.subheader("Opportunity Analytics")

        if not filtered_opportunities.empty:

            st.write("Opportunities by Solution")

            solution_counts = (

                filtered_opportunities["Solution"]

                .value_counts()

            )

            st.bar_chart(solution_counts)

            st.write("Top Priority Accounts")

            company_scores = (

                filtered_opportunities

                .groupby("Company")[

                    "Account Priority Score"

                ]

                .max()

                .sort_values(ascending=False)

                .head(20)

            )

            st.bar_chart(company_scores)

            st.write("Recommended Fortinet Products")

            product_counts = (

                filtered_opportunities["Product"]

                .value_counts()

            )

            st.bar_chart(product_counts)

            st.write("Opportunity Priority Distribution")

            priority_counts = (

                filtered_opportunities[

                    "Account Priority"

                ].value_counts()

            )

            st.bar_chart(priority_counts)

        else:

            st.info(

                "No solution opportunities to analyse."

            )

        if not filtered_personas.empty:

            st.write("Most Recommended Personas")

            persona_counts = (

                filtered_personas["Persona"]

                .value_counts()

                .head(15)

            )

            st.bar_chart(persona_counts)

    # ========================================================
    # TAB 5: DATA QUALITY
    # ========================================================

    with tab5:

        st.subheader("Dataset Quality and Enrichment")

        quality_rows = []

        for field in [

            "company",

            "name",

            "title",

            "email",

            "industry",

            "technologies",

            "domain",

            "country",

            "employee_count",

            "lead_status"

        ]:

            available = 0

            if field in valid_leads.columns:

                available = int(

                    valid_leads[field]

                    .apply(clean_value)

                    .ne("")

                    .sum()

                )

            coverage = round(

                available / len(valid_leads) * 100,

                2

            )

            quality_rows.append({

                "Field": field,

                "Available Records": available,

                "Missing Records": (

                    len(valid_leads) - available

                ),

                "Coverage (%)": coverage

            })

        quality_df = pd.DataFrame(quality_rows)

        st.dataframe(

            quality_df,

            use_container_width=True

        )

        st.write("Accounts Requiring Additional Enrichment")

        enrichment_required = filtered_profiles[

            filtered_profiles["Intelligence Status"]

            == "More Enrichment Required"

        ]

        if enrichment_required.empty:

            st.success(

                "All selected accounts have at least "
                "one rule-based recommendation."

            )

        else:

            st.dataframe(

                enrichment_required,

                use_container_width=True

            )

    # ========================================================
    # COMPLETE EXCEL REPORT
    # ========================================================

    st.divider()

    st.subheader("Export Intelligence Report")

    try:

        excel_data = export_intelligence(

            filtered_profiles,

            filtered_opportunities,

            filtered_personas

        )

        st.download_button(

            label="Download Complete Intelligence Report",

            data=excel_data,

            file_name="predictive_intelligence.xlsx",

            mime=(

                "application/vnd.openxmlformats-"

                "officedocument.spreadsheetml.sheet"

            ),

            key="download_predictive_report"

        )

    except Exception as exc:

        st.warning(

            f"Excel export unavailable: {exc}"

        )

    st.caption(

        "Recommendations are generated using available "
        "company evidence and configurable business rules. "
        "Opportunity scores represent technical relevance, "
        "while account priority scores additionally "
        "consider lead engagement. Neither score is a "
        "calibrated purchase probability."

    )
