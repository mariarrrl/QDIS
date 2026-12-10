
# ==========================================
# QDIS - Decision Support Dashboard
# ==========================================

import pandas as pd
import streamlit as st
import plotly.express as px

from core.config import ADVANCED_QUALITY_DIR


PRIORITY_COLORS = {
    "Critical": "#B91C1C",
    "High": "#EA580C",
    "Medium": "#D4A72C",
    "Low": "#33966B"
}

PRIORITY_ORDER = [
    "Critical", "High", "Medium", "Low"
]


def download_table(df, filename, key):

    st.download_button(
        "Download CSV",
        df.to_csv(index=False).encode("utf-8-sig"),
        file_name=f"{filename}.csv",
        mime="text/csv",
        key=key
    )


def render_decision_support_dashboard(
    dashboard_data,
    filter_context
):

    advanced = dashboard_data["advanced_quality"]

    scope = filter_context["scope"]

    recommendations = advanced["dss_recommendations"]

    recommendations = recommendations.loc[
        recommendations["Process_ID"].isin(
            scope["process_ids"]
        )
    ].copy()

    actions = advanced["integrated_action_plan"]

    actions = actions.loc[
        actions["Process_ID"].isin(
            scope["process_ids"]
        )
    ].copy()

    st.caption(
        "Analytical reference date: "
        + dashboard_data["metadata"]["reference_date"]
    )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Recommendations",
        len(recommendations)
    )

    c2.metric(
        "Critical Recommendations",
        int(
            recommendations["Recommendation_Priority"]
            .eq("Critical").sum()
        )
    )

    c3.metric(
        "Action Packages",
        len(actions)
    )

    c4.metric(
        "Critical Packages",
        int(
            actions["Action_Priority"]
            .eq("Critical").sum()
        )
    )

    reduction = (
        100 * (1 - len(actions) / len(recommendations))
        if len(recommendations) > 0 else None
    )

    st.caption(
        f"Consolidation rate: {reduction:.2f}%"
        if reduction is not None
        else "Consolidation rate: N/A"
    )

    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "Overview",
        "Recommendations",
        "Action Plan",
        "Action Explorer",
        "Decision Rules"
    ])

    # ======================================
    # Overview
    # ======================================

    with tab1:

        left, right = st.columns(2)

        for column, dataframe, field, title in [

            (
                left,
                recommendations,
                "Recommendation_Priority",
                "Recommendation Priorities"
            ),

            (
                right,
                actions,
                "Action_Priority",
                "Action Package Priorities"
            )

        ]:

            with column:

                counts = (
                    dataframe[field]
                    .value_counts()
                    .rename_axis("Priority")
                    .reset_index(name="Count")
                )

                fig = px.pie(
                    counts,
                    names="Priority",
                    values="Count",
                    hole=0.55,
                    title=title,
                    color="Priority",
                    color_discrete_map=PRIORITY_COLORS
                )

                fig.update_traces(
                    textinfo="value+percent"
                )

                st.plotly_chart(
                    fig,
                    width="stretch"
                )

        comparison = pd.concat(
            [
                recommendations["Category"]
                .value_counts()
                .rename("Recommendations"),

                actions["Action_Category"]
                .value_counts()
                .rename("Action Packages")
            ],
            axis=1
        ).fillna(0)

        comparison.index.name = "Category"

        comparison = comparison.reset_index()

        fig = px.bar(
            comparison,
            x="Category",
            y=["Recommendations", "Action Packages"],
            barmode="group",
            title="Recommendation Consolidation",
            color_discrete_sequence=[
                "#94A3B8", "#31567B"
            ]
        )

        st.plotly_chart(fig, width="stretch")

        workload = (
            actions.groupby(
                [
                    "Suggested_Responsible",
                    "Action_Priority"
                ]
            )
            .size()
            .reset_index(name="Packages")
        )

        fig = px.bar(
            workload,
            x="Packages",
            y="Suggested_Responsible",
            color="Action_Priority",
            orientation="h",
            color_discrete_map=PRIORITY_COLORS,
            title="Proposed Workload by Responsible Role"
        )

        st.plotly_chart(fig, width="stretch")

        st.caption(
            "Package counts do not represent "
            "estimated working hours."
        )

    # ======================================
    # Recommendations
    # ======================================

    with tab2:

        priorities = st.multiselect(
            "Recommendation priority",
            PRIORITY_ORDER,
            default=PRIORITY_ORDER,
            key="dss_rec_priority"
        )

        categories = sorted(
            recommendations["Category"]
            .dropna().unique()
        )

        selected_categories = st.multiselect(
            "Recommendation category",
            categories,
            default=categories,
            key="dss_rec_categories"
        )

        selected = recommendations.loc[
            recommendations["Recommendation_Priority"]
            .isin(priorities)
            & recommendations["Category"]
            .isin(selected_categories)
        ]

        st.metric(
            "Matching Recommendations",
            len(selected)
        )

        st.dataframe(
            selected,
            hide_index=True,
            width="stretch"
        )

        download_table(
            selected,
            "selected_recommendations",
            "dss_rec_download"
        )

    # ======================================
    # Action Plan
    # ======================================

    with tab3:

        priorities = st.multiselect(
            "Action priority",
            PRIORITY_ORDER,
            default=PRIORITY_ORDER,
            key="dss_action_priority"
        )

        roles = sorted(
            actions["Suggested_Responsible"]
            .dropna().unique()
        )

        selected_roles = st.multiselect(
            "Suggested responsible",
            roles,
            default=roles,
            key="dss_action_roles"
        )

        selected_actions = actions.loc[
            actions["Action_Priority"].isin(priorities)
            & actions["Suggested_Responsible"]
            .isin(selected_roles)
        ]

        st.metric(
            "Matching Action Packages",
            len(selected_actions)
        )

        columns = [
            "Action_ID",
            "Company",
            "Process",
            "Action_Category",
            "Action_Priority",
            "Recommendation_Count",
            "Suggested_Responsible",
            "Proposed_Review_Date",
            "Approval_Status",
            "Execution_Status"
        ]

        st.dataframe(
            selected_actions[columns],
            hide_index=True,
            width="stretch"
        )

        download_table(
            selected_actions,
            "selected_action_plan",
            "dss_action_download"
        )

        st.info(
            "Review dates are proposed targets based "
            "on the historical analytical reference date."
        )

    # ======================================
    # Action Explorer
    # ======================================

    with tab4:

        if actions.empty:

            st.warning(
                "No action packages in the selected scope."
            )

        else:

            labels = actions.set_index(
                "Action_ID"
            ).apply(
                lambda row: (
                    f"{row['Process']} | "
                    f"{row['Action_Category']}"
                ),
                axis=1
            ).to_dict()

            selected_id = st.selectbox(
                "Select action package",
                actions["Action_ID"].tolist(),
                format_func=lambda value: (
                    f"{value} | {labels[value]}"
                ),
                key="dss_action_explorer"
            )

            row = actions.loc[
                actions["Action_ID"].eq(selected_id)
            ].iloc[0]

            st.subheader(
                str(row["Action_Category"])
            )

            st.caption(
                f"{row['Company']} | "
                f"{row['Department']} | "
                f"{row['Process']}"
            )

            c1, c2, c3 = st.columns(3)

            c1.metric(
                "Priority",
                row["Action_Priority"]
            )

            c2.metric(
                "Recommendations",
                int(row["Recommendation_Count"])
            )

            c3.metric(
                "Review Target",
                f"{row['Review_Target_Days']} days"
            )

            fields = [
                "Consolidated_Findings",
                "Supporting_Evidence",
                "Proposed_Actions",
                "Suggested_Responsible",
                "Contributing_Roles",
                "Source_Rules",
                "Source_Recommendation_IDs",
                "Proposed_Review_Date",
                "Approval_Status",
                "Execution_Status"
            ]

            for field in fields:

                st.markdown(
                    f"**{field.replace('_', ' ')}**"
                )

                st.write(row[field])

            st.divider()

            st.subheader("Source Recommendations")

            source_ids = [
                value.strip()
                for value in str(
                    row["Source_Recommendation_IDs"]
                ).split("|")
            ]

            source = recommendations.loc[
                recommendations["Recommendation_ID"]
                .isin(source_ids)
            ]

            st.dataframe(
                source,
                hide_index=True,
                width="stretch"
            )

            # Draft human review

            st.subheader("Human Review Draft")

            decision = st.selectbox(
                "Proposed review decision",
                [
                    "Pending Review",
                    "Approve",
                    "Request Revision",
                    "Reject"
                ],
                key=f"dss_review_{selected_id}"
            )

            reviewer = st.text_input(
                "Reviewer",
                key=f"dss_reviewer_{selected_id}"
            )

            notes = st.text_area(
                "Review notes",
                key=f"dss_notes_{selected_id}"
            )

            review = pd.DataFrame([{
                "Action_ID": selected_id,
                "Process_ID": row["Process_ID"],
                "Review_Decision": decision,
                "Reviewer": reviewer,
                "Review_Notes": notes,
                "Draft_Created_At": (
                    pd.Timestamp.now().isoformat()
                )
            }])

            download_table(
                review,
                f"review_{selected_id}",
                f"dss_review_download_{selected_id}"
            )

            st.warning(
                "Review drafts are exported as CSV. "
                "They do not modify the original action "
                "plan or the SQLite database."
            )

    # ======================================
    # Decision Rules
    # ======================================

    with tab5:

        rules = advanced["dss_rule_analysis"][[
            "Rule_ID",
            "Rule_Description",
            "Priority"
        ]].copy()

        activations = (
            recommendations["Rule_ID"]
            .value_counts()
        )

        rules["Selected_Activations"] = (
            rules["Rule_ID"]
            .map(activations)
            .fillna(0)
            .astype(int)
        )

        fig = px.bar(
            rules.sort_values("Selected_Activations"),
            x="Selected_Activations",
            y="Rule_ID",
            orientation="h",
            color="Priority",
            color_discrete_map=PRIORITY_COLORS,
            hover_data=["Rule_Description"],
            text_auto=True,
            title="Decision Rule Activations"
        )

        st.plotly_chart(fig, width="stretch")

        st.dataframe(
            rules,
            hide_index=True,
            width="stretch"
        )

        download_table(
            rules,
            "selected_decision_rules",
            "dss_rules_download"
        )

    st.caption(
        "All recommendations require human review, "
        "approval and effectiveness verification."
    )
