
# ==========================================
# QDIS - Global Dashboard Filters
# ==========================================

import streamlit as st
import pandas as pd


# ==========================================
# Global Filter Interface
# ==========================================

def render_global_filters(database):

    companies = database["companies"].copy()
    departments = database["departments"].copy()
    processes = database["processes"].copy()

    st.sidebar.subheader("Global Filters")

    # ======================================
    # Company Filter
    # ======================================

    company_options = [None] + (
        companies.sort_values("company_name")
        ["company_id"].tolist()
    )

    company_names = companies.set_index(
        "company_id"
    )["company_name"].to_dict()

    selected_company = st.sidebar.selectbox(
        "Company",
        options=company_options,
        format_func=lambda value: (
            "All companies"
            if value is None
            else company_names[value]
        ),
        key="global_company"
    )

    # ======================================
    # Filter Available Departments
    # ======================================

    if selected_company is not None:

        departments = departments.loc[
            departments["company_id"].eq(
                selected_company
            )
        ]

    department_options = [None] + (
        departments.sort_values("department_name")
        ["department_id"].tolist()
    )

    department_names = departments.set_index(
        "department_id"
    )["department_name"].to_dict()

    if st.session_state.get(
        "global_department"
    ) not in department_options:

        st.session_state["global_department"] = None

    selected_department = st.sidebar.selectbox(
        "Department",
        options=department_options,
        format_func=lambda value: (
            "All departments"
            if value is None
            else department_names[value]
        ),
        key="global_department"
    )

    # ======================================
    # Filter Available Processes
    # ======================================

    processes = processes.loc[
        processes["department_id"].isin(
            departments["department_id"]
        )
    ]

    if selected_department is not None:

        processes = processes.loc[
            processes["department_id"].eq(
                selected_department
            )
        ]

    process_options = [None] + (
        processes.sort_values("process_name")
        ["process_id"].tolist()
    )

    process_names = processes.set_index(
        "process_id"
    )["process_name"].to_dict()

    if st.session_state.get(
        "global_process"
    ) not in process_options:

        st.session_state["global_process"] = None

    selected_process = st.sidebar.selectbox(
        "Process",
        options=process_options,
        format_func=lambda value: (
            "All processes"
            if value is None
            else process_names[value]
        ),
        key="global_process"
    )

    # ======================================
    # Reset Filters
    # ======================================

    def reset_filters():

        st.session_state["global_company"] = None
        st.session_state["global_department"] = None
        st.session_state["global_process"] = None

    st.sidebar.button(
        "Reset filters",
        on_click=reset_filters
    )

    return {
        "company_id": selected_company,
        "department_id": selected_department,
        "process_id": selected_process
    }


# ==========================================
# Resolve Organizational Filter Scope
# ==========================================

def resolve_filter_scope(database, filters):

    companies = database["companies"].copy()
    departments = database["departments"].copy()
    processes = database["processes"].copy()
    kpis = database["kpis"].copy()

    if filters["company_id"] is not None:

        companies = companies.loc[
            companies["company_id"].eq(
                filters["company_id"]
            )
        ]

    departments = departments.loc[
        departments["company_id"].isin(
            companies["company_id"]
        )
    ]

    if filters["department_id"] is not None:

        departments = departments.loc[
            departments["department_id"].eq(
                filters["department_id"]
            )
        ]

    processes = processes.loc[
        processes["department_id"].isin(
            departments["department_id"]
        )
    ]

    if filters["process_id"] is not None:

        processes = processes.loc[
            processes["process_id"].eq(
                filters["process_id"]
            )
        ]

    kpis = kpis.loc[
        kpis["process_id"].isin(
            processes["process_id"]
        )
    ]

    # Resolve parent organizations

    departments = departments.loc[
        departments["department_id"].isin(
            processes["department_id"]
        )
    ]

    companies = companies.loc[
        companies["company_id"].isin(
            departments["company_id"]
        )
    ]

    return {
        "company_ids": companies["company_id"].tolist(),
        "department_ids": departments["department_id"].tolist(),
        "process_ids": processes["process_id"].tolist(),
        "kpi_ids": kpis["kpi_id"].tolist()
    }


# ==========================================
# Filter SQLite Database Tables
# ==========================================

def filter_database(database, scope):

    filtered = {}

    filtered["companies"] = database["companies"].loc[
        database["companies"]["company_id"].isin(
            scope["company_ids"]
        )
    ].copy()

    filtered["departments"] = database["departments"].loc[
        database["departments"]["department_id"].isin(
            scope["department_ids"]
        )
    ].copy()

    filtered["processes"] = database["processes"].loc[
        database["processes"]["process_id"].isin(
            scope["process_ids"]
        )
    ].copy()

    filtered["kpis"] = database["kpis"].loc[
        database["kpis"]["kpi_id"].isin(
            scope["kpi_ids"]
        )
    ].copy()

    filtered["measurements"] = database["measurements"].loc[
        database["measurements"]["kpi_id"].isin(
            scope["kpi_ids"]
        )
    ].copy()

    filtered["non_conformities"] = (
        database["non_conformities"].loc[
            database["non_conformities"]["process_id"].isin(
                scope["process_ids"]
            )
        ].copy()
    )

    nc_ids = filtered["non_conformities"]["nc_id"]

    filtered["capa"] = database["capa"].loc[
        database["capa"]["nc_id"].isin(nc_ids)
    ].copy()

    filtered["risks"] = database["risks"].loc[
        database["risks"]["process_id"].isin(
            scope["process_ids"]
        )
    ].copy()

    return filtered


# ==========================================
# Filter Statistical Quality Results
# ==========================================

def filter_statistical_results(statistical, scope):

    return statistical.loc[
        statistical["KPI_ID"].isin(
            scope["kpi_ids"]
        )
    ].copy()


# ==========================================
# Integrated Dashboard Filter Context
# ==========================================

def create_filter_context(dashboard_data, filters):

    database = dashboard_data["database"]

    scope = resolve_filter_scope(
        database,
        filters
    )

    filtered_database = filter_database(
        database,
        scope
    )

    filtered_statistical = filter_statistical_results(
        dashboard_data["statistical"],
        scope
    )

    return {
        "filters": filters,
        "scope": scope,
        "database": filtered_database,
        "statistical": filtered_statistical
    }
