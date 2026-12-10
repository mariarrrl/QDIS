
# ==========================================
# QDIS - Streamlit Application
# ==========================================

import streamlit as st

from core.config import APP_NAME, APP_VERSION

from core.data_loader import load_all_dashboard_data

from core.filters import (
    render_global_filters,
    create_filter_context
)

from views.executive import render_executive_dashboard

from views.data_quality import render_data_quality_dashboard

from views.statistical import render_statistical_dashboard

from views.advanced_quality import (
    render_advanced_dashboard,
    ADVANCED_PAGES
)

from views.decision_support import render_decision_support_dashboard

from views.reports import render_reports_dashboard
from views.ml_dashboard import render_ml_dashboard
from views.data_import import render_data_import_dashboard
# ==========================================
# Page Configuration
# ==========================================

st.set_page_config(
    page_title="QDIS | Quality Intelligence",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ==========================================
# Dashboard Data Initialization
# ==========================================

try:

    with st.spinner("Loading QDIS analytical data..."):

        dashboard_data = load_all_dashboard_data()

except Exception as error:

    st.error("Unable to initialize QDIS data.")
    st.exception(error)
    st.stop()


# ==========================================
# Application Sidebar
# ==========================================

with st.sidebar:

    st.title(APP_NAME)

    st.caption(
        "Quality & Data Intelligence System"
    )

    st.divider()

    st.subheader("Navigation")

   
    
    selected_page = st.radio(
        "Select module",
        [
            "Executive Overview",
            "Data Quality",
            "Statistical Quality",
            "Non-Conformities",
            "CAPA Management",
            "FMEA & Risks",
            "Economic Performance",
            "Integrated Quality Score",
            "Process Prioritization",
            "Decision Support",
            "Reports & Export",
            "Machine Learning",
            "Data Import"
        ],
        label_visibility="collapsed"
    )



    st.divider()

    global_filters = render_global_filters(
        dashboard_data["database"]
    )

    st.divider()

    if st.button("Refresh data"):

        st.cache_data.clear()
        st.rerun()

    st.caption(
        f"Application version: {APP_VERSION}"
    )

    st.caption("Synthetic demonstration dataset")


# ==========================================
# Global Filter Context
# ==========================================

filter_context = create_filter_context(
    dashboard_data,
    global_filters
)


# ==========================================
# Main Application
# ==========================================

st.title(selected_page)

st.caption(
    "QDIS | Integrated Quality Engineering "
    "& Decision Support"
)

st.divider()






# ==========================================
# Application Navigation
# ==========================================

if selected_page == "Executive Overview":

    render_executive_dashboard(
        dashboard_data,
        filter_context
    )

elif selected_page == "Data Quality":

    render_data_quality_dashboard(
        dashboard_data,
        filter_context
    )

elif selected_page == "Statistical Quality":

    render_statistical_dashboard(
        dashboard_data,
        filter_context
    )

elif selected_page in ADVANCED_PAGES:

    render_advanced_dashboard(
        selected_page,
        dashboard_data,
        filter_context
    )

elif selected_page == "Decision Support":

    render_decision_support_dashboard(
        dashboard_data,
        filter_context
    )

elif selected_page == "Reports & Export":

    render_reports_dashboard(
        dashboard_data,
        filter_context
    )

elif selected_page == "Machine Learning":

    render_ml_dashboard(
        dashboard_data,
        filter_context
    )

elif selected_page == "Data Import":

    render_data_import_dashboard(
        dashboard_data,
        filter_context
    )

else:

    st.error("Unknown dashboard module.")


# ==========================================
# Application Footer
# ==========================================

st.divider()

st.caption(
    "QDIS — Quality & Data Intelligence System | "
    "Python · SQL · R · Streamlit"
)
