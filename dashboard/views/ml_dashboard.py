
import json
import pandas as pd
import streamlit as st
import plotly.express as px

from core.config import REPORTS_DIR


ML_DIR = REPORTS_DIR / "machine_learning"


def read_ml_table(name):

    return pd.read_csv(
        ML_DIR / f"{name}.csv",
        encoding="utf-8-sig"
    )


def show_download(df, name, key):

    st.download_button(
        "Download CSV",
        df.to_csv(index=False).encode("utf-8-sig"),
        file_name=f"{name}.csv",
        mime="text/csv",
        key=key
    )


def filter_ml_records(df, filter_context):

    database = filter_context["database"]

    if "kpi_id" in df.columns:

        df = df.loc[
            df["kpi_id"].isin(
                database["kpis"]["kpi_id"]
            )
        ]

    elif "capa_id" in df.columns:

        df = df.loc[
            df["capa_id"].isin(
                database["capa"]["capa_id"]
            )
        ]

    return df.copy()


def render_ml_dashboard(dashboard_data, filter_context):

    required_files = [

        "model_metrics.csv",
        "nc_predictions.csv",
        "capa_predictions.csv",
        "feature_importance.csv",
        "anomaly_results.csv",
        "anomaly_summary.csv",
        "ml_metadata.json"

    ]

    missing = [
        name for name in required_files
        if not (ML_DIR / name).is_file()
    ]

    if missing:

        st.warning(
            "Run the Machine Learning training pipeline first."
        )

        st.write(missing)

        return

    metrics = read_ml_table("model_metrics")

    nc = read_ml_table("nc_predictions")

    capa = read_ml_table("capa_predictions")

    importance = read_ml_table("feature_importance")

    anomalies = read_ml_table("anomaly_results")

    anomaly_summary = read_ml_table("anomaly_summary")

    with open(
        ML_DIR / "ml_metadata.json",
        encoding="utf-8"
    ) as file:

        metadata = json.load(file)

    nc = filter_ml_records(nc, filter_context)

    capa = filter_ml_records(capa, filter_context)

    anomalies = filter_ml_records(
        anomalies, filter_context
    )

    st.caption(
        "Predictive Quality Intelligence | "
        "Chronological holdout evaluation"
    )

    st.info(
        "Model performance metrics represent the global "
        "holdout dataset. Prediction explorers respond "
        "to organizational filters."
    )

    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([

        "Model Performance",
        "NC Prediction",
        "Anomaly Detection",
        "CAPA Delay Prediction",
        "Explainability",
        "Export & Metadata"

    ])

    # ======================================
    # Model Performance
    # ======================================

    with tab1:

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Trained Models",
            metadata["total_models"]
        )

        c2.metric("Prediction Tasks", 2)

        c3.metric("Anomaly Models", 1)

        task = st.selectbox(
            "Prediction task",
            metrics["Task"].unique(),
            key="ml_task"
        )

        selected = metrics.loc[
            metrics["Task"].eq(task)
        ]

        metric = st.selectbox(
            "Evaluation metric",
            [
                "PR_AUC",
                "ROC_AUC",
                "F1",
                "Recall",
                "Precision",
                "Balanced_Accuracy",
                "Accuracy",
                "Brier_Score"
            ],
            key="ml_evaluation_metric"
        )

        fig = px.bar(

            selected,

            x="Model",
            y=metric,

            color="Model",

            text_auto=".4f",

            title=f"Holdout Comparison — {metric}"

        )

        fig.update_yaxes(range=[0, 1.05])

        st.plotly_chart(
            fig,
            width="stretch"
        )

        st.caption(
            "For Brier Score, lower values are better. "
            "For the other displayed metrics, "
            "higher values are generally better."
        )

        st.dataframe(
            selected.round(4),
            hide_index=True,
            width="stretch"
        )

        model = st.selectbox(
            "Confusion matrix model",
            selected["Model"].tolist(),
            key="ml_confusion_model"
        )

        row = selected.loc[
            selected["Model"].eq(model)
        ].iloc[0]

        matrix = [

            [row["TN"], row["FP"]],

            [row["FN"], row["TP"]]

        ]

        fig = px.imshow(

            matrix,

            x=["Predicted 0", "Predicted 1"],

            y=["Actual 0", "Actual 1"],

            text_auto=True,

            color_continuous_scale="Blues",

            title="Confusion Matrix"

        )

        st.plotly_chart(
            fig,
            width="stretch"
        )

        st.caption(
            "No model has been selected as production-ready. "
            "Compare results against the dummy baseline."
        )

    # ======================================
    # NC Prediction
    # ======================================

    with tab2:

        render_prediction_explorer(
            nc,
            "Next Measurement OOS",
            "measurement_date",
            "nc"
        )

    # ======================================
    # Anomaly Detection
    # ======================================

    with tab3:

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Evaluated Records",
            len(anomalies)
        )

        c2.metric(
            "Detected Anomalies",
            int(anomalies["Is_Anomaly"].sum())
        )

        c3.metric(
            "OOS Records",
            int(anomalies["current_oos"].sum())
        )

        selected = anomalies.copy()

        only_anomalies = st.checkbox(
            "Show detected anomalies only",
            value=True,
            key="ml_only_anomalies"
        )

        if only_anomalies:

            selected = selected.loc[
                selected["Is_Anomaly"].eq(1)
            ]

        if not selected.empty:

            fig = px.scatter(

                selected,

                x="measurement_date",

                y="Anomaly_Score",

                color="Detection_Category",

                hover_data=[
                    "company_name",
                    "process_name",
                    "kpi_name",
                    "measured_value"
                ],

                title="Anomaly Detection Results"

            )

            st.plotly_chart(
                fig,
                width="stretch"
            )

        st.dataframe(
            selected.sort_values(
                "Anomaly_Score",
                ascending=False
            ),
            hide_index=True,
            width="stretch"
        )

        show_download(
            selected,
            "selected_anomalies",
            "ml_anomaly_download"
        )

        st.caption(
            "Anomaly scores indicate unusual observations. "
            "They do not independently establish defects."
        )

    # ======================================
    # CAPA Delay Prediction
    # ======================================

    with tab4:

        render_prediction_explorer(
            capa,
            "CAPA Delay",
            "opened_date",
            "capa"
        )

    # ======================================
    # Explainability
    # ======================================

    with tab5:

        st.subheader("Permutation Feature Importance")

        if importance.empty:

            st.warning(
                "Feature importance is not available."
            )

        else:

            task = st.selectbox(
                "Select task",
                importance["Task"].unique(),
                key="ml_importance_task"
            )

            selected = importance.loc[
                importance["Task"].eq(task)
            ]

            model = st.selectbox(
                "Select model",
                selected["Model"].unique(),
                key="ml_importance_model"
            )

            selected = selected.loc[
                selected["Model"].eq(model)
            ].sort_values("Importance")

            fig = px.bar(

                selected,

                x="Importance",

                y="Feature",

                orientation="h",

                error_x="Importance_STD",

                color_discrete_sequence=["#31567B"]

            )

            fig.update_layout(height=550)

            st.plotly_chart(
                fig,
                width="stretch"
            )

            st.dataframe(
                selected,
                hide_index=True,
                width="stretch"
            )

        st.caption(
            "Importance measures the change in average "
            "precision when a feature is shuffled. "
            "Negative importance is possible. "
            "Importance does not demonstrate causality."
        )

    # ======================================
    # Export
    # ======================================

    with tab6:

        st.subheader("Training Metadata")

        st.json(metadata)

        st.subheader("Global Anomaly Summary")

        st.dataframe(
            anomaly_summary,
            hide_index=True
        )

        for name in required_files:

            st.download_button(

                f"Download {name}",

                (ML_DIR / name).read_bytes(),

                file_name=name,

                mime=(
                    "application/json"
                    if name.endswith(".json")
                    else "text/csv"
                ),

                key=f"ml_export_{name}"

            )

    st.warning(
        "Demonstration models trained on synthetic data. "
        "Not validated for industrial or operational deployment."
    )


# ==========================================
# Shared Prediction Explorer
# ==========================================

def render_prediction_explorer(
    df,
    title,
    date_column,
    prefix
):

    st.subheader(title)

    if df.empty:

        st.warning("No predictions for the selected scope.")

        return

    models = [
        name for name in df["Model"].unique()
        if name != "Dummy Baseline"
    ]

    model = st.selectbox(
        "Model",
        models,
        key=f"ml_{prefix}_model"
    )

    selected = df.loc[
        df["Model"].eq(model)
    ].copy()

    threshold = st.slider(

        "Model score threshold",

        min_value=0.0,

        max_value=1.0,

        value=0.5,

        step=0.05,

        key=f"ml_{prefix}_threshold"

    )

    selected["Above_Threshold"] = (
        selected["Estimated_Risk"].ge(threshold)
    ).astype(int)

    flagged = selected.loc[
        selected["Above_Threshold"].eq(1)
    ]

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Evaluated Records",
        len(selected)
    )

    c2.metric(
        "Above Threshold",
        len(flagged)
    )

    c3.metric(
        "Observed Positive Outcomes",
        int(selected["Actual"].sum())
    )

    fig = px.histogram(

        selected,

        x="Estimated_Risk",

        color=selected["Actual"].astype(str),

        nbins=25,

        barmode="overlay",

        title="Model Score Distribution",

        labels={
            "color": "Actual Outcome",
            "Estimated_Risk": "Uncalibrated Model Score"
        }

    )

    fig.add_vline(
        x=threshold,
        line_color="#B91C1C",
        line_dash="dash"
    )

    st.plotly_chart(
        fig,
        width="stretch"
    )

    selected = selected.sort_values(
        "Estimated_Risk",
        ascending=False
    )

    columns = [

        date_column,

        "company_name",

        "process_name",

        "Estimated_Risk",

        "Actual",

        "Above_Threshold"

    ]

    st.dataframe(
        selected[columns],
        hide_index=True,
        width="stretch"
    )

    show_download(
        selected,
        f"{prefix}_predictions",
        f"ml_{prefix}_download"
    )

    st.caption(
        "These are historical holdout predictions. "
        "Changing the threshold is exploratory and "
        "does not retrain the model."
    )
