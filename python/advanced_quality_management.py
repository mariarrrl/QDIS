
# ==========================================
# QDIS - Advanced Quality Management
# ==========================================

from pathlib import Path

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

from data_quality import load_data
from advanced_quality_report import (
    export_advanced_quality_data,
    validate_advanced_quality_exports
)

# ==========================================
# Project configuration
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

QUALITY_DIR = (
    BASE_DIR / "reports" / "advanced_quality"
)

QUALITY_DIR.mkdir(
    parents=True,
    exist_ok=True
)

REFERENCE_DATE = pd.Timestamp("2026-11-25")
# ==========================================
# Integrated Quality Score Configuration
# ==========================================

IQS_WEIGHTS = {
    "Conformity_Score": 0.25,
    "Stability_Score": 0.20,
    "NC_Management_Score": 0.15,
    "CAPA_Performance_Score": 0.15,
    "Risk_Management_Score": 0.15,
    "Economic_Score": 0.10
}

IQS_COPQ_REFERENCE = 30000.0

# ==========================================
# Process Priority Score Configuration
# ==========================================

PPS_WEIGHTS = {
    "Non_Conformity_Priority": 0.20,
    "Instability_Priority": 0.20,
    "Pending_Severity_Priority": 0.15,
    "CAPA_Priority": 0.15,
    "FMEA_Priority": 0.20,
    "Economic_Priority": 0.10
}

PPS_OOS_REFERENCE = 5.0

PPS_COPQ_REFERENCE = 30000.0
PPS_RPN_REFERENCE = 200.0
# ==========================================
# Decision Support Configuration
# ==========================================

DSS_OOS_THRESHOLD = 3.0

DSS_COPQ_THRESHOLD = 30000.0

DSS_PRIORITY_ORDER = {
    "Critical": 1,
    "High": 2,
    "Medium": 3,
    "Low": 4
}
DSS_REVIEW_TARGET_DAYS = {
    "Critical": 1,
    "High": 7,
    "Medium": 30,
    "Low": 90
}
# ==========================================
# Prepare Non-Conformity Data
# ==========================================

def prepare_nc_data(data):

    nc_data = (

        data["non_conformities"]

        .merge(
            data["processes"][
                [
                    "process_id",
                    "department_id",
                    "process_name"
                ]
            ],
            on="process_id",
            how="left",
            validate="many_to_one"
        )

        .merge(
            data["departments"][
                [
                    "department_id",
                    "company_id",
                    "department_name"
                ]
            ],
            on="department_id",
            how="left",
            validate="many_to_one"
        )

        .merge(
            data["companies"][
                [
                    "company_id",
                    "company_name",
                    "industry"
                ]
            ],
            on="company_id",
            how="left",
            validate="many_to_one"
        )

    )

    # Convert dates

    nc_data["detected_date"] = pd.to_datetime(
        nc_data["detected_date"],
        errors="coerce"
    )

    nc_data["closed_date"] = pd.to_datetime(
        nc_data["closed_date"],
        errors="coerce"
    )

    # Severity ranking

    severity_weights = {
        "Low": 1,
        "Medium": 2,
        "High": 3,
        "Critical": 4
    }

    nc_data["severity_weight"] = (
        nc_data["severity"]
        .map(severity_weights)
    )

    # Status classification

    nc_data["is_closed"] = (
        nc_data["status"] == "Closed"
    )

    nc_data["is_pending"] = (
        nc_data["status"].isin(
            ["Open", "In Progress"]
        )
    )

    nc_data["is_high_priority"] = (
        nc_data["severity"].isin(
            ["High", "Critical"]
        )
    )

    # Resolution time for closed NCs

    nc_data["resolution_days"] = (
        nc_data["closed_date"] -
        nc_data["detected_date"]
    ).dt.days.where(nc_data["is_closed"])

    # Age of pending NCs

    nc_data["pending_age_days"] = (
        REFERENCE_DATE -
        nc_data["detected_date"]
    ).dt.days.where(nc_data["is_pending"])

    # Sort by detection date

    nc_data = (

        nc_data.sort_values(
            ["detected_date", "nc_id"]
        )

        .reset_index(drop=True)

    )

    return nc_data


# ==========================================
# Non-Conformity Global Overview
# ==========================================

def non_conformity_overview(nc_data):

    print("\n" + "=" * 75)
    print("QDIS - NON-CONFORMITY GLOBAL OVERVIEW")
    print("=" * 75)

    total_nc = len(nc_data)

    closed_nc = int(
        nc_data["is_closed"].sum()
    )

    pending_nc = int(
        nc_data["is_pending"].sum()
    )

    critical_nc = int(
        nc_data["severity"].eq("Critical").sum()
    )

    high_nc = int(
        nc_data["severity"].eq("High").sum()
    )

    high_priority_pending = int(

        (
            nc_data["is_high_priority"] &
            nc_data["is_pending"]
        ).sum()

    )

    closure_rate = (
        100 * closed_nc / total_nc
        if total_nc > 0 else np.nan
    )

    average_resolution = (
        nc_data["resolution_days"].mean()
    )

    median_resolution = (
        nc_data["resolution_days"].median()
    )

    average_pending_age = (
        nc_data["pending_age_days"].mean()
    )

    oldest_pending = (
        nc_data["pending_age_days"].max()
    )

    total_cost = nc_data["cost"].sum()

    average_cost = nc_data["cost"].mean()

    pending_cost = nc_data.loc[
        nc_data["is_pending"],
        "cost"
    ].sum()

    # Build summary table

    summary_df = pd.DataFrame({

        "Metric": [

            "Total non-conformities",
            "Closed non-conformities",
            "Pending non-conformities",
            "Closure rate (%)",
            "Critical non-conformities",
            "High non-conformities",
            "High/Critical pending NCs",
            "Average resolution time (days)",
            "Median resolution time (days)",
            "Average pending age (days)",
            "Oldest pending NC (days)",
            "Total COPQ (EUR)",
            "Average cost per NC (EUR)",
            "Recorded cost of pending NCs (EUR)"

        ],

        "Value": [

            total_nc,
            closed_nc,
            pending_nc,
            closure_rate,
            critical_nc,
            high_nc,
            high_priority_pending,
            average_resolution,
            median_resolution,
            average_pending_age,
            oldest_pending,
            total_cost,
            average_cost,
            pending_cost

        ]

    })

    print(
        "\nReference date:",
        REFERENCE_DATE.date()
    )

    print(
        summary_df.round(2)
        .to_string(index=False)
    )

    return summary_df


# ==========================================
# Main Program
# ==========================================

# ==========================================
# Non-Conformities by Severity
# ==========================================

def nc_severity_analysis(nc_data):

    summary = (

        nc_data.groupby("severity")

        .agg(

            Total_NCs=("nc_id", "count"),

            Closed_NCs=("is_closed", "sum"),

            Pending_NCs=("is_pending", "sum"),

            Average_Resolution_Days=(
                "resolution_days", "mean"
            ),

            Average_Pending_Age=(
                "pending_age_days", "mean"
            ),

            Total_COPQ=("cost", "sum"),

            Average_Cost=("cost", "mean")

        )

        .reset_index()

    )

    summary["Closure_Rate"] = (

        100 * summary["Closed_NCs"] /
        summary["Total_NCs"]

    )

    summary["NC_Share"] = (

        100 * summary["Total_NCs"] /
        len(nc_data)

    )

    severity_order = {

        "Critical": 1,
        "High": 2,
        "Medium": 3,
        "Low": 4

    }

    summary["Sort_Order"] = (

        summary["severity"]
        .map(severity_order)

    )

    summary = (

        summary.sort_values("Sort_Order")

        .drop(columns="Sort_Order")

        .reset_index(drop=True)

    )

    print("\n" + "=" * 75)
    print("QDIS - NON-CONFORMITIES BY SEVERITY")
    print("=" * 75)

    print(
        summary.round(2)
        .to_string(index=False)
    )

    return summary

# ==========================================
# Company Non-Conformity Performance
# ==========================================

def nc_company_analysis(nc_data):

    df = nc_data.copy()

    df["high_priority_pending"] = (

        df["is_high_priority"] &
        df["is_pending"]

    )

    df["pending_cost"] = (

        df["cost"].where(
            df["is_pending"],
            0
        )

    )

    summary = (

        df.groupby(
            ["company_name", "industry"]
        )

        .agg(

            Total_NCs=("nc_id", "count"),

            Closed_NCs=("is_closed", "sum"),

            Pending_NCs=("is_pending", "sum"),

            High_Priority_NCs=(
                "is_high_priority", "sum"
            ),

            High_Priority_Pending=(
                "high_priority_pending", "sum"
            ),

            Average_Resolution_Days=(
                "resolution_days", "mean"
            ),

            Average_Pending_Age=(
                "pending_age_days", "mean"
            ),

            Total_COPQ=("cost", "sum"),

            Pending_NC_Cost=(
                "pending_cost", "sum"
            )

        )

        .reset_index()

    )

    summary["Closure_Rate"] = (

        100 * summary["Closed_NCs"] /
        summary["Total_NCs"]

    )

    summary["COPQ_Share"] = (

        100 * summary["Total_COPQ"] /
        summary["Total_COPQ"].sum()

        if summary["Total_COPQ"].sum() > 0
        else np.nan

    )

    summary = (

        summary.sort_values(
            "Total_COPQ",
            ascending=False
        )

        .reset_index(drop=True)

    )

    print("\n" + "=" * 75)
    print("QDIS - COMPANY NC PERFORMANCE")
    print("=" * 75)

    print(
        summary.round(2)
        .to_string(index=False)
    )

    return summary

# ==========================================
# Non-Conformity Aging Analysis
# ==========================================

def nc_aging_analysis(nc_data):

    pending = nc_data.loc[
        nc_data["is_pending"]
    ].copy()

    aging_labels = [

        "0-30 days",

        "31-60 days",

        "61-90 days",

        "91-180 days",

        ">180 days"

    ]

    pending["Aging_Category"] = pd.cut(

        pending["pending_age_days"],

        bins=[
            -1,
            30,
            60,
            90,
            180,
            np.inf
        ],

        labels=aging_labels

    )

    summary = (

        pending.groupby(
            "Aging_Category",
            observed=False,
            dropna=False
        )

        .agg(

            Pending_NCs=("nc_id", "count"),

            High_Priority_NCs=(
                "is_high_priority", "sum"
            ),

            Recorded_Cost=("cost", "sum")

        )

        .reset_index()

    )

    summary["Pending_Share"] = (

        100 * summary["Pending_NCs"] /
        len(pending)

        if len(pending) > 0
        else np.nan

    )

    print("\n" + "=" * 75)
    print("QDIS - NON-CONFORMITY AGING ANALYSIS")
    print("=" * 75)

    print(
        summary.round(2)
        .to_string(index=False)
    )

    return summary

# ==========================================
# High-Priority Pending Non-Conformities
# ==========================================

def nc_priority_analysis(nc_data, top_n=10):

    priorities = nc_data.loc[

        nc_data["is_pending"] &

        nc_data["is_high_priority"]

    ].copy()

    priorities = priorities.sort_values(

        [
            "severity_weight",
            "pending_age_days",
            "cost",
            "nc_id"
        ],

        ascending=[
            False,
            False,
            False,
            True
        ]

    )

    priorities = priorities[[

        "nc_id",

        "company_name",

        "department_name",

        "process_name",

        "severity",

        "status",

        "detected_date",

        "pending_age_days",

        "root_cause",

        "cost"

    ]]

    priorities = (

        priorities.head(top_n)

        .reset_index(drop=True)

    )

    print("\n" + "=" * 75)
    print("QDIS - HIGH-PRIORITY PENDING NCs")
    print("=" * 75)

    print(
    priorities.to_string(
        index=False,
        float_format=lambda x: f"{x:.2f}"
    )
)

    return priorities


# ==========================================
# Non-Conformity Visualization
# ==========================================

def plot_nc_analysis(
    severity_df,
    company_df,
    aging_df,
    priority_df
):

    charts_dir = (
        QUALITY_DIR / "charts"
        / "non_conformities"
    )

    charts_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    sns.set_theme(style="whitegrid")

    severity_colors = [
        "#B91C1C",
        "#EA580C",
        "#D4A72C",
        "#648BBB"
    ]

    # ======================================
    # Chart 1 - NC Status by Severity
    # ======================================

    fig, ax = plt.subplots(
        figsize=(11, 6)
    )

    ax.bar(
        severity_df["severity"],
        severity_df["Closed_NCs"],
        label="Closed",
        color="#33966B"
    )

    ax.bar(
        severity_df["severity"],
        severity_df["Pending_NCs"],
        bottom=severity_df["Closed_NCs"],
        label="Pending",
        color="#D97706"
    )

    for container in ax.containers:

        labels = [
            str(int(value)) if value > 0 else ""
            for value in container.datavalues
        ]

        ax.bar_label(
            container,
            labels=labels,
            label_type="center",
            color="white",
            fontweight="bold"
        )

    ax.set_title(
        "Non-Conformities by Severity and Status",
        fontsize=16,
        fontweight="bold"
    )

    ax.set_xlabel("Severity")
    ax.set_ylabel("Number of Non-Conformities")
    ax.legend()

    fig.tight_layout()

    fig.savefig(
        charts_dir / "nc_severity_status.png",
        dpi=300,
        bbox_inches="tight"
    )

    plt.close(fig)


    # ======================================
    # Chart 2 - COPQ by Severity
    # ======================================

    fig, ax = plt.subplots(
        figsize=(11, 6)
    )

    bars = ax.bar(
        severity_df["severity"],
        severity_df["Total_COPQ"],
        color=severity_colors[
            :len(severity_df)
        ]
    )

    ax.bar_label(
        bars,
        labels=[
            f"EUR {value:,.2f}"
            for value in severity_df["Total_COPQ"]
        ],
        padding=5
    )

    ax.margins(y=0.15)

    ax.set_title(
        "Cost of Poor Quality by Severity",
        fontsize=16,
        fontweight="bold"
    )

    ax.set_xlabel("Severity")
    ax.set_ylabel("Recorded COPQ (EUR)")

    fig.tight_layout()

    fig.savefig(
        charts_dir / "nc_copq_severity.png",
        dpi=300,
        bbox_inches="tight"
    )

    plt.close(fig)


    # ======================================
    # Chart 3 - Company Closure Rate
    # ======================================

    company_plot = company_df.sort_values(
        "Closure_Rate"
    )

    fig, ax = plt.subplots(
        figsize=(11, 6)
    )

    bars = ax.barh(
        company_plot["company_name"],
        company_plot["Closure_Rate"],
        color="#648BBB"
    )

    ax.bar_label(
        bars,
        labels=[
            f"{value:.2f}%"
            for value in company_plot["Closure_Rate"]
        ],
        padding=5
    )

    ax.set_xlim(0, 110)

    ax.set_xticks(
        np.arange(0, 101, 20)
    )

    ax.set_title(
        "Non-Conformity Closure Rate by Company",
        fontsize=16,
        fontweight="bold"
    )

    ax.set_xlabel("Closure Rate (%)")
    ax.set_ylabel("Company")

    fig.tight_layout()

    fig.savefig(
        charts_dir / "nc_company_closure_rate.png",
        dpi=300,
        bbox_inches="tight"
    )

    plt.close(fig)


    # ======================================
    # Chart 4 - Aging Analysis
    # ======================================

    aging_colors = [
        "#33966B",
        "#83A65A",
        "#D4A72C",
        "#D97706",
        "#B91C1C"
    ]

    fig, ax = plt.subplots(
        figsize=(11, 6)
    )

    bars = ax.bar(

        aging_df["Aging_Category"]
        .astype(str),

        aging_df["Pending_NCs"],

        color=aging_colors[
            :len(aging_df)
        ]

    )

    ax.bar_label(
        bars,
        padding=5
    )

    ax.margins(y=0.15)

    ax.set_title(
        "Pending Non-Conformity Aging Analysis",
        fontsize=16,
        fontweight="bold"
    )

    ax.set_xlabel("Aging Category")
    ax.set_ylabel("Pending Non-Conformities")

    fig.tight_layout()

    fig.savefig(
        charts_dir / "nc_aging_analysis.png",
        dpi=300,
        bbox_inches="tight"
    )

    plt.close(fig)


    # ======================================
    # Chart 5 - High-Priority Pending NCs
    # ======================================

    priority_plot = (
        priority_df.copy()
        .iloc[::-1]
    )

    priority_plot["NC_Label"] = (

        "NC " +

        priority_plot["nc_id"]
        .astype(str) +

        " | " +

        priority_plot["process_name"]

    )

    priority_colors = (
        priority_plot["severity"]
        .map({
            "Critical": "#B91C1C",
            "High": "#EA580C"
        })
    )

    fig, ax = plt.subplots(
        figsize=(13, 8)
    )

    bars = ax.barh(

        priority_plot["NC_Label"],

        priority_plot["pending_age_days"],

        color=priority_colors

    )

    ax.bar_label(
        bars,
        labels=[
            f"{value:.0f} days"
            for value in
            priority_plot["pending_age_days"]
        ],
        padding=5
    )

    ax.margins(x=0.20)

    from matplotlib.patches import Patch

    ax.legend(
        handles=[
            Patch(
                color="#B91C1C",
                label="Critical"
            ),
            Patch(
                color="#EA580C",
                label="High"
            )
        ],
        loc="lower right"
    )

    ax.set_title(
        "High-Priority Pending Non-Conformities",
        fontsize=16,
        fontweight="bold"
    )

    ax.set_xlabel("Pending Age (Days)")
    ax.set_ylabel("Non-Conformity")

    fig.tight_layout()

    fig.savefig(
        charts_dir / "nc_investigation_priorities.png",
        dpi=300,
        bbox_inches="tight"
    )

    plt.close(fig)


    # ======================================
    # Execution Summary
    # ======================================

    print("\n" + "=" * 75)
    print("QDIS - NON-CONFORMITY CHARTS")
    print("=" * 75)

    print("\nCharts generated: 5")

    print("\nOutput directory:")
    print(charts_dir)

    return charts_dir


# ==========================================
# Root Cause Analysis
# ==========================================

def root_cause_analysis(nc_data):

    df = nc_data.copy()

    # Normalize recorded root causes

    df["root_cause"] = (

        df["root_cause"]
        .astype("string")
        .str.strip()
        .replace("", pd.NA)
        .fillna("Not recorded")

    )

    # Identify pending high-priority NCs

    df["high_priority_pending"] = (

        df["is_high_priority"] &
        df["is_pending"]

    )

    df["is_critical"] = (
        df["severity"].eq("Critical")
    )

    # Aggregate by recorded root cause

    summary = (

        df.groupby("root_cause")

        .agg(

            Total_NCs=("nc_id", "count"),

            Closed_NCs=("is_closed", "sum"),

            Pending_NCs=("is_pending", "sum"),

            Critical_NCs=("is_critical", "sum"),

            High_Priority_NCs=(
                "is_high_priority", "sum"
            ),

            High_Priority_Pending=(
                "high_priority_pending", "sum"
            ),

            Affected_Companies=(
                "company_id", "nunique"
            ),

            Affected_Processes=(
                "process_id", "nunique"
            ),

            Average_Resolution_Days=(
                "resolution_days", "mean"
            ),

            Total_COPQ=("cost", "sum"),

            Average_Cost=("cost", "mean")

        )

        .reset_index()

    )

    # Frequency percentage

    summary["Frequency_Share"] = (

        100 * summary["Total_NCs"] /
        len(df)

        if len(df) > 0 else np.nan

    )

    # Closure rate

    summary["Closure_Rate"] = (

        100 * summary["Closed_NCs"] /
        summary["Total_NCs"]

    )

    # Economic impact

    total_copq = summary["Total_COPQ"].sum()

    summary["COPQ_Share"] = (

        100 * summary["Total_COPQ"] /
        total_copq

        if total_copq > 0 else np.nan

    )

    # High-priority incidence rate

    summary["High_Priority_Rate"] = (

        100 * summary["High_Priority_NCs"] /
        summary["Total_NCs"]

    )

    # Sort by frequency and economic impact

    summary = (

        summary.sort_values(

            [
                "Total_NCs",
                "Total_COPQ",
                "root_cause"
            ],

            ascending=[
                False,
                False,
                True
            ]

        )

        .reset_index(drop=True)

    )

    print("\n" + "=" * 75)
    print("QDIS - ROOT CAUSE ANALYSIS")
    print("=" * 75)

    print(
        summary.round(2)
        .to_string(index=False)
    )

    print(
        "\nRecorded cause categories:",
        len(summary)
    )

    return summary

# ==========================================
# Root Cause Distribution by Company
# ==========================================

def root_cause_company_analysis(nc_data):

    df = nc_data.copy()

    df["root_cause"] = (

        df["root_cause"]
        .astype("string")
        .str.strip()
        .replace("", pd.NA)
        .fillna("Not recorded")

    )

    # Build frequency matrix

    frequency_matrix = pd.crosstab(

        df["root_cause"],

        df["company_name"],

        margins=True,

        margins_name="Total"

    )

    # Build economic impact matrix

    cost_matrix = pd.pivot_table(

        df,

        index="root_cause",

        columns="company_name",

        values="cost",

        aggfunc="sum",

        fill_value=0,

        margins=True,

        margins_name="Total"

    )

    print("\n" + "=" * 75)
    print("QDIS - ROOT CAUSE FREQUENCY MATRIX")
    print("=" * 75)

    print(frequency_matrix.to_string())

    print("\n" + "=" * 75)
    print("QDIS - ROOT CAUSE COPQ MATRIX")
    print("=" * 75)

    print(
        cost_matrix.round(2)
        .to_string()
    )

    return frequency_matrix, cost_matrix

# ==========================================
# Root Cause Pareto Analysis
# ==========================================

def root_cause_pareto_analysis(
    root_cause_df,
    metric="Total_NCs",
    threshold=80
):

    valid_metrics = [
        "Total_NCs",
        "Total_COPQ"
    ]

    if metric not in valid_metrics:

        raise ValueError(
            "Invalid Pareto metric."
        )

    if not 0 < threshold <= 100:

        raise ValueError(
            "Threshold must be between 0 and 100."
        )

    pareto_df = (

        root_cause_df[
            ["root_cause", metric]
        ]

        .copy()

        .sort_values(

            [metric, "root_cause"],

            ascending=[False, True]

        )

        .reset_index(drop=True)

    )

    total = pareto_df[metric].sum()

    if total <= 0:

        raise ValueError(
            "Pareto analysis requires a positive total."
        )

    # Individual contribution

    pareto_df["Percentage"] = (

        100 * pareto_df[metric] /
        total

    )

    # Cumulative values

    pareto_df["Cumulative_Value"] = (

        pareto_df[metric].cumsum()

    )

    pareto_df["Cumulative_Percentage"] = (

        100 *
        pareto_df["Cumulative_Value"] /
        total

    ).clip(upper=100)

    # Percentage before including each category

    previous_percentage = (

        pareto_df["Cumulative_Percentage"]

        .shift(1, fill_value=0)

    )

    # Include the category crossing the threshold

    pareto_df["Priority_Group"] = np.where(

        previous_percentage < threshold,

        "Priority",

        "Remaining"

    )

    priority_df = pareto_df.loc[

        pareto_df["Priority_Group"] ==
        "Priority"

    ]

    priority_categories = len(priority_df)

    total_categories = len(pareto_df)

    category_share = (

        100 * priority_categories /
        total_categories

    )

    covered_share = (

        100 * priority_df[metric].sum() /
        total

    )

    # Print analysis

    analysis_name = (

        "FREQUENCY"

        if metric == "Total_NCs"

        else "ECONOMIC IMPACT"

    )

    print("\n" + "=" * 75)

    print(
        f"QDIS - ROOT CAUSE PARETO "
        f"({analysis_name})"
    )

    print("=" * 75)

    print(
        pareto_df.round(2)
        .to_string(index=False)
    )

    print(
        f"\nPareto threshold: {threshold}%"
    )

    print(
        f"Priority categories: "
        f"{priority_categories}/{total_categories}"
    )

    print(
        f"Share of categories: "
        f"{category_share:.2f}%"
    )

    print(
        f"Cumulative contribution: "
        f"{covered_share:.2f}%"
    )

    return pareto_df

# ==========================================
# Root Cause Pareto Visualization
# ==========================================

def plot_root_cause_pareto(
    pareto_df,
    metric="Total_NCs",
    threshold=80
):

    charts_dir = (
        QUALITY_DIR / "charts" / "root_causes"
    )

    charts_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    is_frequency = metric == "Total_NCs"

    title = (

        "Root Cause Pareto - Frequency"

        if is_frequency

        else "Root Cause Pareto - Economic Impact"

    )

    ylabel = (

        "Number of Non-Conformities"

        if is_frequency

        else "Recorded COPQ (EUR)"

    )

    colors = (

        pareto_df["Priority_Group"]

        .map({

            "Priority": "#648BBB",

            "Remaining": "#B8C6D8"

        })

    )

    fig, ax1 = plt.subplots(
        figsize=(14, 8)
    )

    x = np.arange(len(pareto_df))

    # Bars

    bars = ax1.bar(

        x,

        pareto_df[metric],

        color=colors,

        width=0.65

    )

    labels = [

        f"{value:.0f}"

        if is_frequency

        else f"EUR {value:,.0f}"

        for value in pareto_df[metric]

    ]

    ax1.bar_label(

        bars,

        labels=labels,

        padding=4,

        fontsize=9

    )

    ax1.set_xticks(x)

    ax1.set_xticklabels(

        pareto_df["root_cause"],

        rotation=35,

        ha="right"

    )

    ax1.set_ylabel(ylabel)

    ax1.margins(y=0.20)

    # Secondary percentage axis

    ax2 = ax1.twinx()

    ax2.plot(

        x,

        pareto_df["Cumulative_Percentage"],

        color="#D97706",

        marker="o",

        linewidth=2.5,

        label="Cumulative percentage"

    )

    ax2.axhline(

        y=threshold,

        color="#B91C1C",

        linestyle="--",

        linewidth=1.5,

        label=f"{threshold}% threshold"

    )

    ax2.set_ylim(0, 110)

    ax2.set_yticks(
        np.arange(0, 101, 20)
    )

    ax2.set_ylabel(
        "Cumulative Percentage (%)"
    )

    ax2.grid(False)

    for position, percentage in zip(

        x,

        pareto_df["Cumulative_Percentage"]

    ):

        ax2.annotate(

            f"{percentage:.1f}%",

            (position, percentage),

            xytext=(0, 10),

            textcoords="offset points",

            ha="center",

            fontsize=9,

            color="#D97706"

        )

    ax2.legend(
        loc="lower right"
    )

    ax1.set_title(

        title,

        fontsize=17,

        fontweight="bold"

    )

    fig.tight_layout()

    filename = (

        "root_cause_pareto_frequency.png"

        if is_frequency

        else "root_cause_pareto_copq.png"

    )

    output_path = charts_dir / filename

    fig.savefig(

        output_path,

        dpi=300,

        bbox_inches="tight"

    )

    plt.close(fig)

    print(
        "\nPareto chart saved:",
        output_path
    )

    return output_path

# ==========================================
# Root Cause Heatmaps
# ==========================================

def plot_root_cause_heatmaps(
    frequency_matrix,
    cost_matrix
):

    charts_dir = (
        QUALITY_DIR / "charts" / "root_causes"
    )

    charts_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    # Remove aggregate rows and columns

    frequency_data = frequency_matrix.drop(

        index="Total",

        columns="Total",

        errors="ignore"

    )

    cost_data = cost_matrix.drop(

        index="Total",

        columns="Total",

        errors="ignore"

    )

    # ======================================
    # Frequency Heatmap
    # ======================================

    fig, ax = plt.subplots(
        figsize=(13, 8)
    )

    sns.heatmap(

        frequency_data,

        annot=True,

        fmt="d",

        cmap="Blues",

        linewidths=0.5,

        cbar_kws={
            "label": "Number of NCs"
        },

        ax=ax

    )

    ax.set_title(

        "Root Cause Frequency by Company",

        fontsize=16,

        fontweight="bold"

    )

    ax.set_xlabel("Company")

    ax.set_ylabel("Recorded Root Cause")

    plt.setp(

        ax.get_xticklabels(),

        rotation=30,

        ha="right"

    )

    fig.tight_layout()

    fig.savefig(

        charts_dir /
        "root_cause_frequency_heatmap.png",

        dpi=300,

        bbox_inches="tight"

    )

    plt.close(fig)

    # ======================================
    # Economic Impact Heatmap
    # ======================================

    fig, ax = plt.subplots(
        figsize=(13, 8)
    )

    sns.heatmap(

        cost_data,

        annot=True,

        fmt=",.0f",

        cmap="YlOrRd",

        linewidths=0.5,

        cbar_kws={
            "label": "Recorded COPQ (EUR)"
        },

        ax=ax

    )

    ax.set_title(

        "Root Cause Economic Impact by Company",

        fontsize=16,

        fontweight="bold"

    )

    ax.set_xlabel("Company")

    ax.set_ylabel("Recorded Root Cause")

    plt.setp(

        ax.get_xticklabels(),

        rotation=30,

        ha="right"

    )

    fig.tight_layout()

    fig.savefig(

        charts_dir /
        "root_cause_copq_heatmap.png",

        dpi=300,

        bbox_inches="tight"

    )

    plt.close(fig)

    print("\n" + "=" * 75)

    print("QDIS - ROOT CAUSE HEATMAPS")

    print("=" * 75)

    print("\nHeatmaps generated: 2")

    print("Output directory:")

    print(charts_dir)

    return charts_dir


# ==========================================
# Prepare CAPA Data
# ==========================================

def prepare_capa_data(data, nc_data):

    # Connect CAPA with non-conformities
    # and organizational information

    capa_data = data["capa"].merge(

        nc_data[[

            "nc_id",
            "process_id",
            "process_name",
            "department_id",
            "department_name",
            "company_id",
            "company_name",
            "industry",
            "severity",
            "severity_weight",
            "root_cause",
            "detected_date",
            "status",
            "closed_date"

        ]].rename(columns={

            "status": "nc_status",

            "closed_date": "nc_closed_date"

        }),

        on="nc_id",

        how="left",

        validate="many_to_one"

    )

    # ======================================
    # Convert dates
    # ======================================

    date_columns = [

        "opened_date",
        "due_date",
        "closed_date",
        "detected_date",
        "nc_closed_date"

    ]

    for column in date_columns:

        capa_data[column] = pd.to_datetime(

            capa_data[column],

            errors="coerce"

        )

    # ======================================
    # Status flags
    # ======================================

    capa_data["is_closed"] = (

        capa_data["status"].eq("Closed")

    )

    capa_data["is_pending"] = (

        capa_data["status"].isin(

            ["Open", "In Progress"]

        )

    )

    capa_data["is_corrective"] = (

        capa_data["action_type"]
        .eq("Corrective")

    )

    capa_data["is_preventive"] = (

        capa_data["action_type"]
        .eq("Preventive")

    )

    capa_data["is_high_priority"] = (

        capa_data["severity"].isin(

            ["High", "Critical"]

        )

    )

    # ======================================
    # Time indicators
    # ======================================

    capa_data["planned_duration_days"] = (

        capa_data["due_date"] -

        capa_data["opened_date"]

    ).dt.days

    capa_data["completion_days"] = (

        capa_data["closed_date"] -

        capa_data["opened_date"]

    ).dt.days.where(

        capa_data["is_closed"]

    )

    capa_data["pending_age_days"] = (

        REFERENCE_DATE -

        capa_data["opened_date"]

    ).dt.days.where(

        capa_data["is_pending"]

    )

    capa_data["days_to_due"] = (

        capa_data["due_date"] -

        REFERENCE_DATE

    ).dt.days.where(

        capa_data["is_pending"]

    )

    # ======================================
    # Overdue CAPA
    # ======================================

    capa_data["is_overdue"] = (

        capa_data["is_pending"] &

        capa_data["due_date"].notna() &

        (capa_data["due_date"] < REFERENCE_DATE)

    )

    capa_data["overdue_days"] = (

        REFERENCE_DATE -

        capa_data["due_date"]

    ).dt.days.where(

        capa_data["is_overdue"]

    )

    # ======================================
    # Closed CAPA deadline compliance
    # ======================================

    capa_data["deadline_evaluable"] = (

        capa_data["is_closed"] &

        capa_data["due_date"].notna() &

        capa_data["closed_date"].notna()

    )

    capa_data["closed_on_time"] = (

        capa_data["deadline_evaluable"] &

        (

            capa_data["closed_date"] <=

            capa_data["due_date"]

        )

    )

    capa_data["closed_late"] = (

        capa_data["deadline_evaluable"] &

        (

            capa_data["closed_date"] >

            capa_data["due_date"]

        )

    )

    capa_data["completion_delay_days"] = (

        capa_data["closed_date"] -

        capa_data["due_date"]

    ).dt.days.where(

        capa_data["closed_late"]

    )

    # ======================================
    # Business consistency indicators
    # ======================================

    capa_data["nc_closed_capa_pending"] = (

        capa_data["nc_status"].eq("Closed") &

        capa_data["is_pending"] &

        capa_data["is_corrective"]

    )

    capa_data["nc_closed_before_capa"] = (

        capa_data["nc_status"].eq("Closed") &

        capa_data["is_closed"] &

        capa_data["is_corrective"] &

        (

            capa_data["nc_closed_date"] <

            capa_data["closed_date"]

        )

    )

    return capa_data

# ==========================================
# CAPA Global Overview
# ==========================================

def capa_global_overview(capa_data):

    total_capa = len(capa_data)

    closed = int(
        capa_data["is_closed"].sum()
    )

    pending = int(
        capa_data["is_pending"].sum()
    )

    corrective = int(
        capa_data["is_corrective"].sum()
    )

    preventive = int(
        capa_data["is_preventive"].sum()
    )

    overdue = int(
        capa_data["is_overdue"].sum()
    )

    evaluable = int(
        capa_data["deadline_evaluable"].sum()
    )

    on_time = int(
        capa_data["closed_on_time"].sum()
    )

    late = int(
        capa_data["closed_late"].sum()
    )

    high_priority_overdue = int(

        (

            capa_data["is_high_priority"] &

            capa_data["is_overdue"]

        ).sum()

    )

    # ======================================
    # Performance rates
    # ======================================

    closure_rate = (

        100 * closed / total_capa

        if total_capa > 0 else np.nan

    )

    overdue_rate = (

        100 * overdue / pending

        if pending > 0 else np.nan

    )

    on_time_rate = (

        100 * on_time / evaluable

        if evaluable > 0 else np.nan

    )

    late_rate = (

        100 * late / evaluable

        if evaluable > 0 else np.nan

    )

    # ======================================
    # Time performance
    # ======================================

    average_planned_duration = (

        capa_data["planned_duration_days"]
        .mean()

    )

    average_completion = (

        capa_data["completion_days"]
        .mean()

    )

    median_completion = (

        capa_data["completion_days"]
        .median()

    )

    average_pending_age = (

        capa_data["pending_age_days"]
        .mean()

    )

    average_overdue_days = (

        capa_data["overdue_days"]
        .mean()

    )

    maximum_overdue_days = (

        capa_data["overdue_days"]
        .max()

    )

    average_late_completion = (

        capa_data["completion_delay_days"]
        .mean()

    )

    # ======================================
    # Summary table
    # ======================================

    summary = pd.DataFrame({

        "Metric": [

            "Total CAPA",

            "Corrective actions",

            "Preventive actions",

            "Closed CAPA",

            "Pending CAPA",

            "Closure rate (%)",

            "Overdue pending CAPA",

            "Overdue rate among pending (%)",

            "Deadline-evaluable closed CAPA",

            "Closed on time",

            "Closed late",

            "On-time completion rate (%)",

            "Late completion rate (%)",

            "High/Critical overdue CAPA",

            "Average planned duration (days)",

            "Average completion time (days)",

            "Median completion time (days)",

            "Average pending age (days)",

            "Average overdue delay (days)",

            "Maximum overdue delay (days)",

            "Average late completion delay (days)"

        ],

        "Value": [

            total_capa,

            corrective,

            preventive,

            closed,

            pending,

            closure_rate,

            overdue,

            overdue_rate,

            evaluable,

            on_time,

            late,

            on_time_rate,

            late_rate,

            high_priority_overdue,

            average_planned_duration,

            average_completion,

            median_completion,

            average_pending_age,

            average_overdue_days,

            maximum_overdue_days,

            average_late_completion

        ]

    })

    print("\n" + "=" * 75)

    print("QDIS - CAPA GLOBAL OVERVIEW")

    print("=" * 75)

    print(
        "\nReference date:",
        REFERENCE_DATE.date()
    )

    print(

        summary.round(2)

        .to_string(index=False)

    )

    return summary

# ==========================================
# Generic CAPA Performance Analysis
# ==========================================

def capa_group_performance(
    capa_data,
    group_columns,
    title
):

    df = capa_data.copy()

    df["high_priority_overdue"] = (
        df["is_high_priority"] &
        df["is_overdue"]
    )

    summary = (

        df.groupby(
            group_columns,
            dropna=False
        )

        .agg(

            Total_CAPA=("capa_id", "count"),

            Corrective_Actions=(
                "is_corrective", "sum"
            ),

            Preventive_Actions=(
                "is_preventive", "sum"
            ),

            Closed_CAPA=("is_closed", "sum"),

            Pending_CAPA=("is_pending", "sum"),

            Overdue_CAPA=("is_overdue", "sum"),

            High_Priority_Overdue=(
                "high_priority_overdue", "sum"
            ),

            Deadline_Evaluable=(
                "deadline_evaluable", "sum"
            ),

            Closed_On_Time=(
                "closed_on_time", "sum"
            ),

            Closed_Late=(
                "closed_late", "sum"
            ),

            Average_Planned_Duration=(
                "planned_duration_days", "mean"
            ),

            Average_Completion_Days=(
                "completion_days", "mean"
            ),

            Average_Overdue_Days=(
                "overdue_days", "mean"
            ),

            Average_Late_Delay=(
                "completion_delay_days", "mean"
            )

        )

        .reset_index()

    )

    # Closure rate

    summary["Closure_Rate"] = (

        100 * summary["Closed_CAPA"] /

        summary["Total_CAPA"].replace(
            0, np.nan
        )

    )

    # On-time completion rate

    summary["On_Time_Rate"] = (

        100 * summary["Closed_On_Time"] /

        summary["Deadline_Evaluable"].replace(
            0, np.nan
        )

    )

    # Overdue rate

    summary["Overdue_Rate"] = (

        100 * summary["Overdue_CAPA"] /

        summary["Pending_CAPA"].replace(
            0, np.nan
        )

    )

    # Sort by investigation priority

    summary = (

        summary.sort_values(

            [
                "High_Priority_Overdue",
                "Overdue_CAPA",
                "On_Time_Rate"
            ],

            ascending=[
                False,
                False,
                True
            ]

        )

        .reset_index(drop=True)

    )

    print("\n" + "=" * 75)

    print(title)

    print("=" * 75)

    print(
        summary.round(2)
        .to_string(index=False)
    )

    return summary

# ==========================================
# Overdue CAPA Priorities
# ==========================================

def capa_priority_analysis(
    capa_data,
    top_n=15
):

    priorities = capa_data.loc[
        capa_data["is_overdue"]
    ].copy()

    priorities = priorities.sort_values(

        [
            "severity_weight",
            "overdue_days",
            "is_corrective",
            "capa_id"
        ],

        ascending=[
            False,
            False,
            False,
            True
        ]

    )

    priorities = priorities[[

        "capa_id",

        "nc_id",

        "company_name",

        "department_name",

        "process_name",

        "action_type",

        "responsible",

        "severity",

        "status",

        "opened_date",

        "due_date",

        "pending_age_days",

        "overdue_days",

        "nc_status"

    ]]

    priorities = (

        priorities.head(top_n)

        .reset_index(drop=True)

    )

    print("\n" + "=" * 75)

    print("QDIS - OVERDUE CAPA PRIORITIES")

    print("=" * 75)

    print(

        priorities.to_string(

            index=False,

            float_format=lambda x: f"{x:.2f}"

        )

    )

    return priorities

# ==========================================
# NC-CAPA Business Consistency
# ==========================================

def nc_capa_consistency_analysis(
    nc_data,
    capa_data
):

    # ======================================
    # Scenario 1
    # Closed NC with pending corrective CAPA
    # ======================================

    pending_corrective = capa_data.loc[
        capa_data["nc_closed_capa_pending"]
    ].copy()

    # ======================================
    # Scenario 2
    # NC closed before corrective CAPA
    # ======================================

    premature_closure = capa_data.loc[
        capa_data["nc_closed_before_capa"]
    ].copy()

    premature_closure["Closure_Gap_Days"] = (

        premature_closure["closed_date"] -

        premature_closure["nc_closed_date"]

    ).dt.days

    # ======================================
    # Scenario 3
    # High/Critical NC without corrective CAPA
    # ======================================

    corrective_nc_ids = capa_data.loc[

        capa_data["is_corrective"],

        "nc_id"

    ].dropna().unique()

    missing_corrective = nc_data.loc[

        nc_data["is_high_priority"] &

        ~nc_data["nc_id"].isin(
            corrective_nc_ids
        )

    ].copy()

    # ======================================
    # Overall CAPA coverage
    # ======================================

    linked_nc_ids = capa_data[
        "nc_id"
    ].dropna().unique()

    nc_with_capa = int(

        nc_data["nc_id"]
        .isin(linked_nc_ids)
        .sum()

    )

    nc_without_capa = (

        len(nc_data) - nc_with_capa

    )

    nc_with_corrective = int(

        nc_data["nc_id"]
        .isin(corrective_nc_ids)
        .sum()

    )

    capa_coverage_rate = (

        100 * nc_with_capa / len(nc_data)

        if len(nc_data) > 0 else np.nan

    )

    # ======================================
    # Unique NCs requiring review
    # ======================================

    affected_nc_ids = set(

        pending_corrective["nc_id"].dropna()

    ) | set(

        premature_closure["nc_id"].dropna()

    ) | set(

        missing_corrective["nc_id"].dropna()

    )

    # ======================================
    # Build summary
    # ======================================

    summary = pd.DataFrame({

        "Metric": [

            "Total non-conformities",

            "NCs with at least one CAPA",

            "NCs without CAPA",

            "CAPA coverage rate (%)",

            "NCs with corrective CAPA",

            "Pending corrective CAPA linked to closed NC",

            "Closed corrective CAPA completed after NC closure",

            "High/Critical NC without corrective CAPA",

            "Unique NCs requiring review"

        ],

        "Value": [

            len(nc_data),

            nc_with_capa,

            nc_without_capa,

            capa_coverage_rate,

            nc_with_corrective,

            len(pending_corrective),

            len(premature_closure),

            len(missing_corrective),

            len(affected_nc_ids)

        ]

    })

    print("\n" + "=" * 75)

    print("QDIS - NC-CAPA BUSINESS CONSISTENCY")

    print("=" * 75)

    print(

        summary.round(2)

        .to_string(index=False)

    )

    # Store detailed review records

    review_details = {

        "pending_corrective":
            pending_corrective,

        "premature_closure":
            premature_closure,

        "missing_corrective":
            missing_corrective

    }

    return summary, review_details

# ==========================================
# CAPA Effectiveness Assessment
# ==========================================

def capa_effectiveness_assessment(capa_data):

    closed_capa = int(
        capa_data["is_closed"].sum()
    )

    summary = pd.DataFrame({

        "Metric": [

            "Total CAPA",

            "Closed CAPA",

            "CAPA with assessable effectiveness evidence",

            "CAPA without assessable effectiveness evidence",

            "Verified effectiveness rate (%)"

        ],

        "Value": [

            len(capa_data),

            closed_capa,

            0,

            len(capa_data),

            np.nan

        ]

    })

    print("\n" + "=" * 75)

    print("QDIS - CAPA EFFECTIVENESS ASSESSMENT")

    print("=" * 75)

    print(
        summary.to_string(index=False)
    )

    print(
        "\nAssessment status: NOT EVALUABLE"
    )

    print(

        "The current database does not contain "

        "documented effectiveness checks, "

        "acceptance criteria or verification evidence."

    )

    print(

        "Administrative closure does not "

        "demonstrate CAPA effectiveness."

    )

    return summary

# ==========================================
# CAPA Performance Visualization
# ==========================================

def plot_capa_analysis(
    capa_data,
    capa_company_df,
    capa_type_df,
    capa_responsible_df,
    capa_priority_df,
    consistency_df
):

    charts_dir = (
        QUALITY_DIR / "charts" / "capa"
    )

    charts_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    sns.set_theme(style="whitegrid")

    # Common colors

    closed_color = "#33966B"
    overdue_color = "#B91C1C"
    pending_color = "#648BBB"
    late_color = "#D97706"

    # ======================================
    # Chart 1 - CAPA Deadline Status
    # ======================================

    deadline_labels = [

        "Closed on time",
        "Closed late",
        "Closed not evaluable",
        "Pending overdue",
        "Pending within deadline",
        "Pending without deadline"

    ]

    deadline_values = [

        int(capa_data["closed_on_time"].sum()),

        int(capa_data["closed_late"].sum()),

        int(
            (
                capa_data["is_closed"] &
                ~capa_data["deadline_evaluable"]
            ).sum()
        ),

        int(capa_data["is_overdue"].sum()),

        int(
            (
                capa_data["is_pending"] &
                capa_data["due_date"].notna() &
                ~capa_data["is_overdue"]
            ).sum()
        ),

        int(
            (
                capa_data["is_pending"] &
                capa_data["due_date"].isna()
            ).sum()
        )

    ]

    deadline_colors = [

        closed_color,
        late_color,
        "#94A3B8",
        overdue_color,
        pending_color,
        "#64748B"

    ]

    deadline_df = pd.DataFrame({

        "Status": deadline_labels,
        "CAPA": deadline_values,
        "Color": deadline_colors

    })

    deadline_df = deadline_df.loc[
        deadline_df["CAPA"] > 0
    ]

    fig, ax = plt.subplots(
        figsize=(11, 7)
    )

    if not deadline_df.empty:

        ax.pie(

            deadline_df["CAPA"],

            labels=deadline_df["Status"],

            colors=deadline_df["Color"],

            autopct="%1.1f%%",

            startangle=90,

            wedgeprops={
                "width": 0.4,
                "edgecolor": "white"
            }

        )

        ax.text(

            0, 0,

            f"{len(capa_data)}\nTotal CAPA",

            ha="center",
            va="center",
            fontsize=18,
            fontweight="bold"

        )

    else:

        ax.text(
            0.5, 0.5,
            "No CAPA available",
            transform=ax.transAxes,
            ha="center"
        )

    ax.set_title(

        "CAPA Deadline Status Distribution",

        fontsize=16,

        fontweight="bold"

    )

    fig.tight_layout()

    fig.savefig(

        charts_dir / "capa_deadline_status.png",

        dpi=300,

        bbox_inches="tight"

    )

    plt.close(fig)


    # ======================================
    # Chart 2 - Company CAPA Performance
    # ======================================

    company_plot = capa_company_df.sort_values(
        "Closure_Rate"
    )

    fig, ax = plt.subplots(
        figsize=(12, 7)
    )

    x = np.arange(len(company_plot))

    width = 0.35

    bars1 = ax.bar(

        x - width / 2,

        company_plot["Closure_Rate"],

        width,

        label="Closure rate",

        color=closed_color

    )

    bars2 = ax.bar(

        x + width / 2,

        company_plot["On_Time_Rate"],

        width,

        label="On-time completion",

        color=pending_color

    )

    ax.bar_label(
        bars1,
        fmt="%.1f%%",
        padding=3
    )

    ax.bar_label(
        bars2,
        fmt="%.1f%%",
        padding=3
    )

    ax.set_xticks(x)

    ax.set_xticklabels(

        company_plot["company_name"],

        rotation=25,

        ha="right"

    )

    ax.set_ylim(0, 115)

    ax.set_ylabel("Rate (%)")

    ax.set_title(

        "CAPA Performance by Company",

        fontsize=16,

        fontweight="bold"

    )

    ax.legend()

    fig.tight_layout()

    fig.savefig(

        charts_dir /
        "capa_company_performance.png",

        dpi=300,

        bbox_inches="tight"

    )

    plt.close(fig)


    # ======================================
    # Chart 3 - Performance by Action Type
    # ======================================

    fig, ax = plt.subplots(
        figsize=(10, 6)
    )

    ax.bar(

        capa_type_df["action_type"],

        capa_type_df["Closed_On_Time"],

        color=closed_color,

        label="Closed on time"

    )

    ax.bar(

        capa_type_df["action_type"],

        capa_type_df["Closed_Late"],

        bottom=capa_type_df["Closed_On_Time"],

        color=late_color,

        label="Closed late"

    )

    other_closed = (

        capa_type_df["Closed_CAPA"] -

        capa_type_df["Closed_On_Time"] -

        capa_type_df["Closed_Late"]

    )

    ax.bar(

        capa_type_df["action_type"],

        other_closed,

        bottom=(

            capa_type_df["Closed_On_Time"] +

            capa_type_df["Closed_Late"]

        ),

        color="#94A3B8",

        label="Closed not evaluable"

    )

    ax.bar(

        capa_type_df["action_type"],

        capa_type_df["Overdue_CAPA"],

        bottom=capa_type_df["Closed_CAPA"],

        color=overdue_color,

        label="Pending overdue"

    )

    other_pending = (

        capa_type_df["Pending_CAPA"] -

        capa_type_df["Overdue_CAPA"]

    )

    ax.bar(

        capa_type_df["action_type"],

        other_pending,

        bottom=(

            capa_type_df["Closed_CAPA"] +

            capa_type_df["Overdue_CAPA"]

        ),

        color=pending_color,

        label="Other pending"

    )

    for container in ax.containers:

        ax.bar_label(

            container,

            labels=[

                str(int(v)) if v > 0 else ""

                for v in container.datavalues

            ],

            label_type="center",

            color="white",

            fontweight="bold"

        )

    ax.set_title(

        "CAPA Performance by Action Type",

        fontsize=16,

        fontweight="bold"

    )

    ax.set_ylabel("Number of CAPA")

    ax.legend()

    fig.tight_layout()

    fig.savefig(

        charts_dir /
        "capa_action_type_performance.png",

        dpi=300,

        bbox_inches="tight"

    )

    plt.close(fig)


    # ======================================
    # Chart 4 - Responsible CAPA Backlog
    # ======================================

    responsible_plot = (
        capa_responsible_df.sort_values(
            "Overdue_CAPA"
        )
    )

    fig, ax = plt.subplots(
        figsize=(11, 6)
    )

    bars = ax.barh(

        responsible_plot["responsible"],

        responsible_plot["Overdue_CAPA"],

        color=overdue_color

    )

    ax.bar_label(
        bars,
        padding=5
    )

    ax.margins(x=0.15)

    ax.set_title(

        "Overdue CAPA by Responsible Role",

        fontsize=16,

        fontweight="bold"

    )

    ax.set_xlabel("Overdue CAPA")

    ax.set_ylabel("Responsible Role")

    fig.tight_layout()

    fig.savefig(

        charts_dir /
        "capa_responsible_backlog.png",

        dpi=300,

        bbox_inches="tight"

    )

    plt.close(fig)


    # ======================================
    # Chart 5 - CAPA Investigation Priorities
    # ======================================

    priority_plot = (
        capa_priority_df.copy()
        .iloc[::-1]
    )

    priority_plot["CAPA_Label"] = (

        "CAPA " +

        priority_plot["capa_id"].astype(str) +

        " | " +

        priority_plot["process_name"]

    )

    colors = priority_plot["severity"].map({

        "Critical": "#B91C1C",
        "High": "#EA580C",
        "Medium": "#D4A72C",
        "Low": "#648BBB"

    }).fillna("#94A3B8")

    fig, ax = plt.subplots(
        figsize=(13, 9)
    )

    bars = ax.barh(

        priority_plot["CAPA_Label"],

        priority_plot["overdue_days"],

        color=colors

    )

    ax.bar_label(

        bars,

        labels=[

            f"{v:.0f} days"

            for v in priority_plot["overdue_days"]

        ],

        padding=5

    )

    ax.margins(x=0.20)

    ax.set_title(

        "Overdue CAPA Investigation Priorities",

        fontsize=16,

        fontweight="bold"

    )

    ax.set_xlabel("Overdue Delay (Days)")

    from matplotlib.patches import Patch

    ax.legend(

        handles=[

            Patch(color="#B91C1C", label="Critical"),

            Patch(color="#EA580C", label="High"),

            Patch(color="#D4A72C", label="Medium"),

            Patch(color="#648BBB", label="Low")

        ],

        loc="lower right"

    )

    fig.tight_layout()

    fig.savefig(

        charts_dir /
        "capa_investigation_priorities.png",

        dpi=300,

        bbox_inches="tight"

    )

    plt.close(fig)


    # ======================================
    # Chart 6 - NC-CAPA Consistency
    # ======================================

    metrics = consistency_df.set_index(
        "Metric"
    )["Value"]

    consistency_labels = [

        "Closed NC with pending corrective CAPA",

        "Corrective CAPA closed after NC closure",

        "High/Critical NC without corrective CAPA"

    ]

    consistency_values = [

        metrics[
            "Pending corrective CAPA linked to closed NC"
        ],

        metrics[
            "Closed corrective CAPA completed after NC closure"
        ],

        metrics[
            "High/Critical NC without corrective CAPA"
        ]

    ]

    fig, ax = plt.subplots(
        figsize=(13, 6)
    )

    bars = ax.barh(

        consistency_labels,

        consistency_values,

        color=[
            late_color,
            late_color,
            pending_color
        ]

    )

    ax.bar_label(

        bars,

        fmt="%.0f",

        padding=5

    )

    ax.margins(x=0.20)

    ax.set_title(

        "NC-CAPA Business Consistency Review",

        fontsize=16,

        fontweight="bold"

    )

    ax.set_xlabel("Flagged Records")

    ax.invert_yaxis()

    fig.tight_layout()

    fig.savefig(

        charts_dir /
        "nc_capa_consistency.png",

        dpi=300,

        bbox_inches="tight"

    )

    plt.close(fig)


    # ======================================
    # Execution Summary
    # ======================================

    print("\n" + "=" * 75)

    print("QDIS - CAPA PERFORMANCE CHARTS")

    print("=" * 75)

    print("\nCharts generated: 6")

    print("\nOutput directory:")

    print(charts_dir)

    return charts_dir

# ==========================================
# Prepare FMEA Risk Data
# ==========================================

def prepare_risk_data(data):

    risk_data = (

        data["risks"]

        .merge(
            data["processes"][[
                "process_id",
                "department_id",
                "process_name"
            ]],

            on="process_id",
            how="left",
            validate="many_to_one"
        )

        .merge(
            data["departments"][[
                "department_id",
                "company_id",
                "department_name"
            ]],

            on="department_id",
            how="left",
            validate="many_to_one"
        )

        .merge(
            data["companies"][[
                "company_id",
                "company_name",
                "industry"
            ]],

            on="company_id",
            how="left",
            validate="many_to_one"
        )

    )

    # ======================================
    # Validate FMEA scoring
    # ======================================

    score_columns = [

        "severity",

        "occurrence",

        "detection"

    ]

    for column in score_columns:

        risk_data[column] = pd.to_numeric(

            risk_data[column],

            errors="coerce"

        )

    scores = risk_data[score_columns]

    risk_data["valid_scores"] = (

        scores.notna().all(axis=1) &

        scores.ge(1).all(axis=1) &

        scores.le(10).all(axis=1) &

        scores.mod(1).eq(0).all(axis=1)

    )

    # ======================================
    # Recalculate RPN
    # ======================================

    risk_data["calculated_rpn"] = (

        risk_data["severity"] *

        risk_data["occurrence"] *

        risk_data["detection"]

    ).where(

        risk_data["valid_scores"]

    )

    risk_data["rpn_valid"] = (

        risk_data["valid_scores"] &

        risk_data["calculated_rpn"].eq(
            risk_data["rpn"]
        )

    )

    # ======================================
    # Risk classification
    # ======================================

    risk_data["risk_level"] = pd.cut(

        risk_data["calculated_rpn"],

        bins=[

            0,

            49,

            99,

            199,

            1000

        ],

        labels=[

            "Low",

            "Medium",

            "High",

            "Critical"

        ]

    )

    # ======================================
    # Additional risk indicators
    # ======================================

    risk_data["high_severity"] = (

        risk_data["valid_scores"] &

        risk_data["severity"].ge(9)

    )

    risk_data["high_occurrence"] = (

        risk_data["valid_scores"] &

        risk_data["occurrence"].ge(7)

    )

    risk_data["poor_detection"] = (

        risk_data["valid_scores"] &

        risk_data["detection"].ge(7)

    )

    risk_data["high_priority_risk"] = (

        risk_data["risk_level"].isin(

            ["High", "Critical"]

        )

    )

    # Severity-Occurrence score

    risk_data["so_score"] = (

        risk_data["severity"] *

        risk_data["occurrence"]

    ).where(

        risk_data["valid_scores"]

    )

    # ======================================
    # Mitigation documentation
    # ======================================

    mitigation = (

        risk_data["mitigation_action"]

        .astype("string")

        .str.strip()

    )

    risk_data["has_mitigation"] = (

        mitigation.notna() &

        mitigation.ne("").fillna(False)

    )

    # ======================================
    # Sort risks
    # ======================================

    risk_data = (

        risk_data.sort_values(

            [

                "calculated_rpn",

                "severity",

                "risk_id"

            ],

            ascending=[

                False,

                False,

                True

            ]

        )

        .reset_index(drop=True)

    )

    return risk_data

# ==========================================
# FMEA Global Overview
# ==========================================

def fmea_global_overview(risk_data):

    total_risks = len(risk_data)

    valid_scores = int(
        risk_data["valid_scores"].sum()
    )

    invalid_scores = (
        total_risks - valid_scores
    )

    valid_rpn = int(
        risk_data["rpn_valid"].sum()
    )

    invalid_rpn = (
        total_risks - valid_rpn
    )

    # ======================================
    # Risk classification
    # ======================================

    low_risks = int(
        risk_data["risk_level"].eq("Low").sum()
    )

    medium_risks = int(
        risk_data["risk_level"].eq("Medium").sum()
    )

    high_risks = int(
        risk_data["risk_level"].eq("High").sum()
    )

    critical_risks = int(
        risk_data["risk_level"].eq("Critical").sum()
    )

    high_priority_risks = int(
        risk_data["high_priority_risk"].sum()
    )

    high_severity = int(
        risk_data["high_severity"].sum()
    )

    high_occurrence = int(
        risk_data["high_occurrence"].sum()
    )

    poor_detection = int(
        risk_data["poor_detection"].sum()
    )

    # Severe risks not classified as High/Critical

    severe_below_threshold = int(

        (

            risk_data["high_severity"] &

            ~risk_data["high_priority_risk"]

        ).sum()

    )

    # ======================================
    # RPN descriptive statistics
    # ======================================

    average_rpn = (

        risk_data["calculated_rpn"].mean()

    )

    median_rpn = (

        risk_data["calculated_rpn"].median()

    )

    minimum_rpn = (

        risk_data["calculated_rpn"].min()

    )

    maximum_rpn = (

        risk_data["calculated_rpn"].max()

    )

    std_rpn = (

        risk_data["calculated_rpn"].std()

    )

    # ======================================
    # Mitigation coverage
    # ======================================

    with_mitigation = int(

        risk_data["has_mitigation"].sum()

    )

    without_mitigation = (

        total_risks - with_mitigation

    )

    mitigation_coverage = (

        100 * with_mitigation / total_risks

        if total_risks > 0 else np.nan

    )

    high_priority_without_mitigation = int(

        (

            risk_data["high_priority_risk"] &

            ~risk_data["has_mitigation"]

        ).sum()

    )

    high_priority_rate = (

        100 * high_priority_risks / valid_scores

        if valid_scores > 0 else np.nan

    )

    # ======================================
    # Summary table
    # ======================================

    summary = pd.DataFrame({

        "Metric": [

            "Total FMEA risks",

            "Risks with valid S/O/D scores",

            "Risks with invalid S/O/D scores",

            "Valid stored RPN values",

            "RPN validation failures",

            "Low risks",

            "Medium risks",

            "High risks",

            "Critical risks",

            "High/Critical risks",

            "High-priority risk rate (%)",

            "High-severity risks (S >= 9)",

            "High-occurrence risks (O >= 7)",

            "Poor-detection risks (D >= 7)",

            "High-severity risks below High RPN",

            "Average RPN",

            "Median RPN",

            "Minimum RPN",

            "Maximum RPN",

            "RPN standard deviation",

            "Risks with documented mitigation",

            "Risks without documented mitigation",

            "Mitigation documentation coverage (%)",

            "High/Critical risks without mitigation"

        ],

        "Value": [

            total_risks,

            valid_scores,

            invalid_scores,

            valid_rpn,

            invalid_rpn,

            low_risks,

            medium_risks,

            high_risks,

            critical_risks,

            high_priority_risks,

            high_priority_rate,

            high_severity,

            high_occurrence,

            poor_detection,

            severe_below_threshold,

            average_rpn,

            median_rpn,

            minimum_rpn,

            maximum_rpn,

            std_rpn,

            with_mitigation,

            without_mitigation,

            mitigation_coverage,

            high_priority_without_mitigation

        ]

    })

    print("\n" + "=" * 75)

    print("QDIS - FMEA GLOBAL OVERVIEW")

    print("=" * 75)

    print(

        summary.round(2)

        .to_string(index=False)

    )

    print(

        "\nMitigation documentation does not "

        "demonstrate actual risk reduction."

    )

    return summary

# ==========================================
# Company FMEA Risk Performance
# ==========================================

def fmea_company_analysis(risk_data):
    df = risk_data.copy()
    for level in ['Low', 'Medium', 'High', 'Critical']:
        df[f'{level.lower()}_risk'] = df['risk_level'].eq(level)
    df['severe_below_threshold'] = df['high_severity'] & ~df['high_priority_risk']
    df['requires_investigation'] = df['high_priority_risk'] | df['high_severity']
    for col in ['severity', 'occurrence', 'detection']:
        df[col] = df[col].where(df['valid_scores'])
    summary = df.groupby(['company_name', 'industry'], dropna=False).agg(
        Total_Risks=('risk_id', 'count'),
        Valid_Scores=('valid_scores', 'sum'),
        Valid_RPN=('rpn_valid', 'sum'),
        Low_Risks=('low_risk', 'sum'),
        Medium_Risks=('medium_risk', 'sum'),
        High_Risks=('high_risk', 'sum'),
        Critical_Risks=('critical_risk', 'sum'),
        High_Priority_Risks=('high_priority_risk', 'sum'),
        High_Severity_Risks=('high_severity', 'sum'),
        Poor_Detection_Risks=('poor_detection', 'sum'),
        Severe_Below_Threshold=('severe_below_threshold', 'sum'),
        Investigation_Required=('requires_investigation', 'sum'),
        Average_RPN=('calculated_rpn', 'mean'),
        Median_RPN=('calculated_rpn', 'median'),
        Maximum_RPN=('calculated_rpn', 'max'),
        Average_Severity=('severity', 'mean'),
        Average_Occurrence=('occurrence', 'mean'),
        Average_Detection=('detection', 'mean'),
        Documented_Mitigation=('has_mitigation', 'sum')
    ).reset_index()
    summary['High_Priority_Rate'] = 100 * summary['High_Priority_Risks'] / summary['Valid_Scores'].replace(0, np.nan)
    summary['Investigation_Rate'] = 100 * summary['Investigation_Required'] / summary['Valid_Scores'].replace(0, np.nan)
    summary['Mitigation_Coverage'] = 100 * summary['Documented_Mitigation'] / summary['Total_Risks'].replace(0, np.nan)
    summary = summary.sort_values(['Investigation_Required', 'Critical_Risks', 'Average_RPN'], ascending=False).reset_index(drop=True)
    print('\n' + '=' * 75)
    print('QDIS - COMPANY FMEA PERFORMANCE')
    print('=' * 75)
    print(summary.round(2).to_string(index=False))
    return summary


# ==========================================
# Severity-Occurrence Risk Matrix
# ==========================================

def fmea_risk_matrix(risk_data):
    valid = risk_data.loc[risk_data['valid_scores']].copy()
    score_range = range(1, 11)
    frequency_matrix = pd.crosstab(valid['severity'], valid['occurrence']).reindex(index=score_range, columns=score_range, fill_value=0).astype(int)
    so_matrix = pd.DataFrame(np.outer(np.arange(1, 11), np.arange(1, 11)), index=score_range, columns=score_range)
    for matrix in [frequency_matrix, so_matrix]:
        matrix.index.name = 'Severity'
        matrix.columns.name = 'Occurrence'
    print('\n' + '=' * 75)
    print('QDIS - FMEA SEVERITY-OCCURRENCE MATRIX')
    print('=' * 75)
    print(frequency_matrix.to_string())
    print('\nTotal risks represented:', frequency_matrix.to_numpy().sum())
    print('\nObserved FMEA score ranges:')
    for column in ['severity', 'occurrence', 'detection']:
        print(f'{column.capitalize()}: {valid[column].min()} - {valid[column].max()}')
    return frequency_matrix, so_matrix


# ==========================================
# FMEA Investigation Priorities
# ==========================================

def fmea_priority_analysis(risk_data, top_n=15):
    df = risk_data.copy()
    df['requires_investigation'] = df['high_priority_risk'] | df['high_severity']
    priorities = df.loc[df['requires_investigation']].copy()
    priorities['Investigation_Reason'] = np.select([
        (priorities['high_severity'] & priorities['high_priority_risk']).to_numpy(dtype=bool),
        priorities['high_severity'].to_numpy(dtype=bool),
        priorities['high_priority_risk'].to_numpy(dtype=bool)
    ], ['High severity and high RPN', 'High severity', 'High RPN'], default='Other')
    total_priorities = len(priorities)
    priorities = priorities.sort_values(['severity', 'calculated_rpn', 'detection', 'occurrence', 'risk_id'], ascending=[False, False, False, False, True])
    priorities = priorities[['risk_id', 'company_name', 'department_name', 'process_name', 'description', 'severity', 'occurrence', 'detection', 'calculated_rpn', 'risk_level', 'Investigation_Reason', 'mitigation_action']].head(top_n).reset_index(drop=True)
    print('\n' + '=' * 75)
    print('QDIS - FMEA INVESTIGATION PRIORITIES')
    print('=' * 75)
    print('\nTotal risks requiring investigation:', total_priorities)
    print('\nTop investigation priorities:\n')
    print(priorities.to_string(index=False, float_format=lambda x: f'{x:.2f}'))
    return priorities


# ==========================================
# FMEA Risk Visualization
# ==========================================

def plot_fmea_analysis(risk_data, fmea_company_df, frequency_matrix, so_matrix, fmea_priority_df):
    from matplotlib.patches import Patch
    charts_dir = QUALITY_DIR / 'charts' / 'fmea'
    charts_dir.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style='whitegrid')
    risk_colors = {'Low': '#33966B', 'Medium': '#D4A72C', 'High': '#EA580C', 'Critical': '#B91C1C'}

    def save_chart(fig, filename):
        fig.tight_layout()
        fig.savefig(charts_dir / filename, dpi=300, bbox_inches='tight')
        plt.close(fig)

    # Chart 1 - Risk Distribution
    distribution = risk_data['risk_level'].value_counts().reindex(list(risk_colors), fill_value=0)
    fig, ax = plt.subplots(figsize=(10, 6))
    bars = ax.bar(distribution.index, distribution.values, color=list(risk_colors.values()))
    ax.bar_label(bars, padding=5)
    ax.margins(y=0.15)
    ax.set_title('FMEA Risk Classification', fontsize=16, fontweight='bold')
    ax.set_ylabel('Number of Risks')
    save_chart(fig, 'fmea_risk_distribution.png')

    # Chart 2 - Company Risk Distribution
    fig, ax = plt.subplots(figsize=(12, 7))
    bottom = np.zeros(len(fmea_company_df))
    for level, color in risk_colors.items():
        values = fmea_company_df[f'{level}_Risks'].to_numpy(dtype=float)
        bars = ax.bar(fmea_company_df['company_name'].fillna('Unknown'), values, bottom=bottom, label=level, color=color)
        ax.bar_label(bars, labels=[str(int(v)) if v > 0 else '' for v in values], label_type='center', color='white', fontweight='bold')
        bottom += values
    ax.set_title('FMEA Risk Distribution by Company', fontsize=16, fontweight='bold')
    ax.set_ylabel('Number of Risks')
    ax.legend()
    plt.setp(ax.get_xticklabels(), rotation=25, ha='right')
    save_chart(fig, 'fmea_company_performance.png')

    # Chart 3 - RPN Distribution
    valid_rpn = risk_data['calculated_rpn'].dropna()
    fig, ax = plt.subplots(figsize=(12, 6))
    if not valid_rpn.empty:
        ax.hist(valid_rpn, bins=20, color='#648BBB', edgecolor='white')
        ax.axvline(valid_rpn.mean(), color='#33966B', linewidth=2, label=f'Mean: {valid_rpn.mean():.2f}')
        ax.axvline(valid_rpn.median(), color='#7C3AED', linestyle='--', linewidth=2, label=f'Median: {valid_rpn.median():.2f}')
        for threshold in [50, 100, 200]:
            ax.axvline(threshold, color='#D97706', linestyle=':', linewidth=1.5, label=f'Threshold: {threshold}')
        ax.legend()
    ax.set_title('Distribution of Risk Priority Numbers', fontsize=16, fontweight='bold')
    ax.set_xlabel('RPN')
    ax.set_ylabel('Frequency')
    save_chart(fig, 'fmea_rpn_distribution.png')

    # Chart 4 - Risk Matrix
    fig, ax = plt.subplots(figsize=(11, 9))
    sns.heatmap(so_matrix.iloc[::-1], annot=frequency_matrix.iloc[::-1], fmt='d', cmap='RdYlGn_r', vmin=1, vmax=100, linewidths=0.5, cbar_kws={'label': 'Severity x Occurrence'}, ax=ax)
    ax.set_title('FMEA Severity-Occurrence Risk Matrix\nCell labels = Number of risks', fontsize=16, fontweight='bold')
    ax.set_xlabel('Occurrence')
    ax.set_ylabel('Severity')
    save_chart(fig, 'fmea_risk_matrix.png')

    # Chart 5 - Investigation Priorities
    priority_plot = fmea_priority_df.iloc[::-1].copy()
    priority_plot['Risk_Label'] = 'Risk ' + priority_plot['risk_id'].astype(str) + ' | ' + priority_plot['process_name'].fillna('Unknown')
    colors = [risk_colors.get(str(level), '#94A3B8') for level in priority_plot['risk_level']]
    fig, ax = plt.subplots(figsize=(13, 9))
    if not priority_plot.empty:
        bars = ax.barh(priority_plot['Risk_Label'], priority_plot['calculated_rpn'], color=colors)
        labels = [f'RPN {rpn:.0f} | S={severity:.0f}' for rpn, severity in zip(priority_plot['calculated_rpn'], priority_plot['severity'])]
        ax.bar_label(bars, labels=labels, padding=5, fontsize=9)
        ax.margins(x=0.35)
        ax.legend(handles=[Patch(color=color, label=level) for level, color in risk_colors.items()], loc='lower right')
    else:
        ax.text(0.5, 0.5, 'No risks requiring investigation', transform=ax.transAxes, ha='center')
    ax.set_title('FMEA Investigation Priorities\nRanked by severity, then RPN', fontsize=16, fontweight='bold')
    ax.set_xlabel('Risk Priority Number')
    save_chart(fig, 'fmea_investigation_priorities.png')

    print('\n' + '=' * 75)
    print('QDIS - FMEA RISK CHARTS')
    print('=' * 75)
    print('\nCharts generated: 5')
    print('\nOutput directory:')
    print(charts_dir)
    return charts_dir


# ==========================================
# COPQ Economic Overview
# ==========================================

def copq_economic_overview(nc_data, data):

    total_copq = nc_data["cost"].sum()

    total_nc = len(nc_data)

    total_measurements = len(data["measurements"])

    closed_cost = nc_data.loc[
        nc_data["is_closed"], "cost"
    ].sum()

    pending_cost = nc_data.loc[
        nc_data["is_pending"], "cost"
    ].sum()

    critical_cost = nc_data.loc[
        nc_data["severity"].eq("Critical"), "cost"
    ].sum()

    high_priority_cost = nc_data.loc[
        nc_data["is_high_priority"], "cost"
    ].sum()

    high_priority_pending_cost = nc_data.loc[
        nc_data["is_high_priority"] &
        nc_data["is_pending"],
        "cost"
    ].sum()

    def percentage(value, total):
        return 100 * value / total if total > 0 else np.nan

    summary = pd.DataFrame({

        "Metric": [

            "Total recorded COPQ (EUR)",
            "Total non-conformities",
            "Total measurements",
            "Average cost per NC (EUR)",
            "Median cost per NC (EUR)",
            "Minimum cost per NC (EUR)",
            "Maximum cost per NC (EUR)",
            "Cost standard deviation (EUR)",
            "COPQ per measurement (EUR)",
            "COPQ per 1000 measurements (EUR)",
            "Recorded cost of closed NCs (EUR)",
            "Recorded cost of pending NCs (EUR)",
            "Pending cost share (%)",
            "Critical NC cost (EUR)",
            "Critical cost share (%)",
            "High/Critical NC cost (EUR)",
            "High/Critical cost share (%)",
            "High/Critical pending NC cost (EUR)"

        ],

        "Value": [

            total_copq,
            total_nc,
            total_measurements,
            nc_data["cost"].mean(),
            nc_data["cost"].median(),
            nc_data["cost"].min(),
            nc_data["cost"].max(),
            nc_data["cost"].std(),

            total_copq / total_measurements
            if total_measurements > 0 else np.nan,

            1000 * total_copq / total_measurements
            if total_measurements > 0 else np.nan,

            closed_cost,
            pending_cost,
            percentage(pending_cost, total_copq),
            critical_cost,
            percentage(critical_cost, total_copq),
            high_priority_cost,
            percentage(high_priority_cost, total_copq),
            high_priority_pending_cost

        ]

    })

    print("\n" + "=" * 75)
    print("QDIS - COPQ ECONOMIC OVERVIEW")
    print("=" * 75)

    print(summary.round(2).to_string(index=False))

    return summary

# ==========================================
# Generic COPQ Group Analysis
# ==========================================

def copq_group_analysis(
    nc_data,
    data,
    group_columns,
    title
):

    df = nc_data.copy()

    df["pending_cost"] = df["cost"].where(
        df["is_pending"], 0
    )

    df["high_priority_cost"] = df["cost"].where(
        df["is_high_priority"], 0
    )

    # Prepare measurement exposure independently

    measurement_data = (
        data["measurements"][["measurement_id", "kpi_id"]]

        .merge(
            data["kpis"][["kpi_id", "process_id"]],
            on="kpi_id",
            how="left",
            validate="many_to_one"
        )

        .merge(
            data["processes"][[
                "process_id",
                "process_name",
                "department_id"
            ]],
            on="process_id",
            how="left",
            validate="many_to_one"
        )

        .merge(
            data["departments"][[
                "department_id",
                "department_name",
                "company_id"
            ]],
            on="department_id",
            how="left",
            validate="many_to_one"
        )

        .merge(
            data["companies"][[
                "company_id",
                "company_name",
                "industry"
            ]],
            on="company_id",
            how="left",
            validate="many_to_one"
        )
    )

    # Aggregate measurements

    exposure = (
        measurement_data.groupby(
            group_columns, dropna=False
        )
        .agg(
            Total_Measurements=("measurement_id", "count")
        )
        .reset_index()
    )

    # Aggregate non-conformities separately

    costs = (
        df.groupby(group_columns, dropna=False)
        .agg(
            Total_NCs=("nc_id", "count"),
            Pending_NCs=("is_pending", "sum"),
            Total_COPQ=("cost", "sum"),
            Average_Cost=("cost", "mean"),
            Median_Cost=("cost", "median"),
            Maximum_Cost=("cost", "max"),
            Pending_NC_Cost=("pending_cost", "sum"),
            High_Priority_Cost=("high_priority_cost", "sum")
        )
        .reset_index()
    )

    # Join aggregated results

    summary = exposure.merge(
        costs,
        on=group_columns,
        how="outer",
        validate="one_to_one"
    )

    zero_columns = [
        "Total_Measurements",
        "Total_NCs",
        "Pending_NCs",
        "Total_COPQ",
        "Pending_NC_Cost",
        "High_Priority_Cost"
    ]

    summary[zero_columns] = (
        summary[zero_columns].fillna(0)
    )

    total_copq = summary["Total_COPQ"].sum()

    summary["COPQ_Share"] = (
        100 * summary["Total_COPQ"] / total_copq
        if total_copq > 0 else np.nan
    )

    summary["COPQ_per_1000_Measurements"] = (
        1000 * summary["Total_COPQ"] /
        summary["Total_Measurements"].replace(0, np.nan)
    )

    summary["Pending_Cost_Share"] = (
        100 * summary["Pending_NC_Cost"] /
        summary["Total_COPQ"].replace(0, np.nan)
    )

    summary["High_Priority_Cost_Share"] = (
        100 * summary["High_Priority_Cost"] /
        summary["Total_COPQ"].replace(0, np.nan)
    )

    summary = (
        summary.sort_values(
            "Total_COPQ", ascending=False
        )
        .reset_index(drop=True)
    )

    print("\n" + "=" * 75)
    print(title)
    print("=" * 75)

    print(summary.round(2).to_string(index=False))

    return summary

# ==========================================
# Generic COPQ Group Analysis
# ==========================================

def copq_group_analysis(
    nc_data,
    data,
    group_columns,
    title
):

    df = nc_data.copy()

    df["pending_cost"] = df["cost"].where(
        df["is_pending"], 0
    )

    df["high_priority_cost"] = df["cost"].where(
        df["is_high_priority"], 0
    )

    # Prepare measurement exposure independently

    measurement_data = (
        data["measurements"][["measurement_id", "kpi_id"]]

        .merge(
            data["kpis"][["kpi_id", "process_id"]],
            on="kpi_id",
            how="left",
            validate="many_to_one"
        )

        .merge(
            data["processes"][[
                "process_id",
                "process_name",
                "department_id"
            ]],
            on="process_id",
            how="left",
            validate="many_to_one"
        )

        .merge(
            data["departments"][[
                "department_id",
                "department_name",
                "company_id"
            ]],
            on="department_id",
            how="left",
            validate="many_to_one"
        )

        .merge(
            data["companies"][[
                "company_id",
                "company_name",
                "industry"
            ]],
            on="company_id",
            how="left",
            validate="many_to_one"
        )
    )

    # Aggregate measurements

    exposure = (
        measurement_data.groupby(
            group_columns, dropna=False
        )
        .agg(
            Total_Measurements=("measurement_id", "count")
        )
        .reset_index()
    )

    # Aggregate non-conformities separately

    costs = (
        df.groupby(group_columns, dropna=False)
        .agg(
            Total_NCs=("nc_id", "count"),
            Pending_NCs=("is_pending", "sum"),
            Total_COPQ=("cost", "sum"),
            Average_Cost=("cost", "mean"),
            Median_Cost=("cost", "median"),
            Maximum_Cost=("cost", "max"),
            Pending_NC_Cost=("pending_cost", "sum"),
            High_Priority_Cost=("high_priority_cost", "sum")
        )
        .reset_index()
    )

    # Join aggregated results

    summary = exposure.merge(
        costs,
        on=group_columns,
        how="outer",
        validate="one_to_one"
    )

    zero_columns = [
        "Total_Measurements",
        "Total_NCs",
        "Pending_NCs",
        "Total_COPQ",
        "Pending_NC_Cost",
        "High_Priority_Cost"
    ]

    summary[zero_columns] = (
        summary[zero_columns].fillna(0)
    )

    total_copq = summary["Total_COPQ"].sum()

    summary["COPQ_Share"] = (
        100 * summary["Total_COPQ"] / total_copq
        if total_copq > 0 else np.nan
    )

    summary["COPQ_per_1000_Measurements"] = (
        1000 * summary["Total_COPQ"] /
        summary["Total_Measurements"].replace(0, np.nan)
    )

    summary["Pending_Cost_Share"] = (
        100 * summary["Pending_NC_Cost"] /
        summary["Total_COPQ"].replace(0, np.nan)
    )

    summary["High_Priority_Cost_Share"] = (
        100 * summary["High_Priority_Cost"] /
        summary["Total_COPQ"].replace(0, np.nan)
    )

    summary = (
        summary.sort_values(
            "Total_COPQ", ascending=False
        )
        .reset_index(drop=True)
    )

    print("\n" + "=" * 75)
    print(title)
    print("=" * 75)

    print(summary.round(2).to_string(index=False))

    return summary

# ==========================================
# COPQ Monthly Trend Analysis
# ==========================================

def copq_monthly_analysis(nc_data, data):

    df = nc_data.copy()

    df["Month"] = (
        df["detected_date"]
        .dt.to_period("M")
        .astype("string")
    )

    costs = (
        df.groupby("Month", dropna=False)
        .agg(
            Total_NCs=("nc_id", "count"),
            Total_COPQ=("cost", "sum"),
            Average_Cost=("cost", "mean")
        )
        .reset_index()
    )

    measurements = data["measurements"].copy()

    measurements["measurement_date"] = pd.to_datetime(
        measurements["measurement_date"],
        errors="coerce"
    )

    measurements["Month"] = (
        measurements["measurement_date"]
        .dt.to_period("M")
        .astype("string")
    )

    exposure = (
        measurements.groupby("Month", dropna=False)
        .agg(
            Total_Measurements=("measurement_id", "count")
        )
        .reset_index()
    )

    summary = exposure.merge(
        costs,
        on="Month",
        how="outer",
        validate="one_to_one"
    )

    columns = [
        "Total_Measurements",
        "Total_NCs",
        "Total_COPQ"
    ]

    summary[columns] = summary[columns].fillna(0)

    summary = (
        summary.sort_values("Month")
        .reset_index(drop=True)
    )

    summary["COPQ_per_1000_Measurements"] = (
        1000 * summary["Total_COPQ"] /
        summary["Total_Measurements"].replace(0, np.nan)
    )

    summary["Previous_Month_COPQ"] = (
        summary["Total_COPQ"].shift(1)
    )

    summary["COPQ_Change"] = (
        summary["Total_COPQ"] -
        summary["Previous_Month_COPQ"]
    )

    summary["COPQ_Change_Pct"] = (
        100 * summary["COPQ_Change"] /
        summary["Previous_Month_COPQ"].replace(0, np.nan)
    )

    print("\n" + "=" * 75)
    print("QDIS - COPQ MONTHLY TREND")
    print("=" * 75)

    print(summary.round(2).to_string(index=False))

    return summary

# ==========================================
# COPQ Savings Simulation
# ==========================================

def copq_savings_simulation(
    nc_data,
    reduction_rates=(5, 10, 15, 20, 25, 30, 50),
    investment=5000
):

    if not np.isfinite(investment) or investment < 0:
        raise ValueError("Invalid investment.")

    if any(
        not np.isfinite(rate) or not 0 <= rate <= 100
        for rate in reduction_rates
    ):
        raise ValueError("Reduction rates must be between 0 and 100.")

    total_copq = nc_data["cost"].sum()

    scopes = {

        "All non-conformities":
            total_copq,

        "High/Critical":
            nc_data.loc[
                nc_data["is_high_priority"],
                "cost"
            ].sum(),

        "Critical":
            nc_data.loc[
                nc_data["severity"].eq("Critical"),
                "cost"
            ].sum(),

        "Pending":
            nc_data.loc[
                nc_data["is_pending"],
                "cost"
            ].sum(),

        "High/Critical pending":
            nc_data.loc[
                nc_data["is_high_priority"] &
                nc_data["is_pending"],
                "cost"
            ].sum()
    }

    scenarios = []

    for scope, baseline in scopes.items():

        for rate in reduction_rates:

            gross_savings = baseline * rate / 100

            net_savings = gross_savings - investment

            projected_total = total_copq - gross_savings

            roi = (
                100 * net_savings / investment
                if investment > 0 else np.nan
            )

            break_even = (
                100 * investment / baseline
                if baseline > 0 else np.nan
            )

            scenarios.append({

                "Scope": scope,

                "Baseline_COPQ": baseline,

                "Reduction_Rate": rate,

                "Gross_Potential_Savings": gross_savings,

                "Investment": investment,

                "Net_Potential_Savings": net_savings,

                "Projected_Total_COPQ": projected_total,

                "Hypothetical_ROI": roi,

                "Break_Even_Reduction": break_even

            })

    summary = pd.DataFrame(scenarios)

    print("\n" + "=" * 75)
    print("QDIS - COPQ SAVINGS SIMULATION")
    print("=" * 75)

    print(summary.round(2).to_string(index=False))

    print("\nTotal scenarios:", len(summary))

    print(
        "\nResults are hypothetical scenarios, "
        "not verified savings or financial forecasts."
    )

    return summary

# ==========================================
# COPQ Economic Visualization
# ==========================================

def plot_copq_analysis(
    nc_data,
    copq_company_df,
    copq_department_df,
    copq_process_df,
    copq_monthly_df,
    copq_simulation_df
):

    charts_dir = QUALITY_DIR / "charts" / "copq"
    charts_dir.mkdir(parents=True, exist_ok=True)

    sns.set_theme(style="whitegrid")

    def save_chart(fig, filename):

        fig.tight_layout()

        fig.savefig(
            charts_dir / filename,
            dpi=300,
            bbox_inches="tight"
        )

        plt.close(fig)

    # Generic economic ranking chart

    def ranking_chart(
        df,
        label_column,
        value_column,
        title,
        filename,
        top_n=10
    ):

        plot_df = (
            df.dropna(subset=[value_column])
            .nlargest(top_n, value_column)
            .iloc[::-1]
        )

        fig, ax = plt.subplots(figsize=(13, 7))

        bars = ax.barh(
            plot_df[label_column],
            plot_df[value_column],
            color="#648BBB"
        )

        ax.bar_label(
            bars,
            labels=[
                f"EUR {v:,.2f}"
                for v in plot_df[value_column]
            ],
            padding=5,
            fontsize=9
        )

        ax.margins(x=0.25)

        ax.set_title(
            title,
            fontsize=16,
            fontweight="bold"
        )

        ax.set_xlabel("Recorded Cost (EUR)")

        save_chart(fig, filename)

    # ======================================
    # Chart 1 - Company Normalized COPQ
    # ======================================

    ranking_chart(

        copq_company_df,

        "company_name",

        "COPQ_per_1000_Measurements",

        "COPQ per 1000 Measurements by Company",

        "copq_company_normalized.png"

    )

    # ======================================
    # Chart 2 - Department COPQ
    # ======================================

    departments = copq_department_df.copy()

    departments["Label"] = (
        departments["company_name"] +
        " | " +
        departments["department_name"]
    )

    ranking_chart(

        departments,

        "Label",

        "Total_COPQ",

        "Top 10 Departments by Recorded COPQ",

        "copq_department_ranking.png"

    )

    # ======================================
    # Chart 3 - Process COPQ
    # ======================================

    processes = copq_process_df.copy()

    processes["Label"] = (
        processes["company_name"] +
        " | " +
        processes["process_name"]
    )

    ranking_chart(

        processes,

        "Label",

        "Total_COPQ",

        "Top 10 Processes by Recorded COPQ",

        "copq_process_ranking.png"

    )

    # ======================================
    # Chart 4 - Monthly Economic Trend
    # ======================================

    fig, axes = plt.subplots(
        2, 1, figsize=(12, 10)
    )

    monthly = copq_monthly_df.copy()

    months = monthly["Month"].fillna(
        "Unknown"
    ).astype(str)

    bars = axes[0].bar(
        months,
        monthly["Total_COPQ"],
        color="#648BBB"
    )

    axes[0].bar_label(
        bars,
        labels=[
            f"EUR {v:,.0f}"
            for v in monthly["Total_COPQ"]
        ],
        padding=5
    )

    axes[0].margins(y=0.20)

    axes[0].set_title(
        "Monthly Recorded COPQ",
        fontweight="bold"
    )

    axes[0].set_ylabel("EUR")

    axes[1].plot(
        months,
        monthly["COPQ_per_1000_Measurements"],
        marker="o",
        linewidth=2.5,
        color="#D97706"
    )

    axes[1].set_title(
        "Normalized COPQ per 1000 Measurements",
        fontweight="bold"
    )

    axes[1].set_ylabel("EUR per 1000 measurements")
    axes[1].set_xlabel("Detection / Measurement Month")

    axes[1].set_ylim(bottom=0)

    fig.text(
        0.5, 0.01,
        "Periods may be incomplete. "
        "Costs are attributed to NC detection dates.",
        ha="center",
        fontsize=10
    )

    fig.subplots_adjust(bottom=0.09)

    save_chart(
        fig,
        "copq_monthly_trend.png"
    )

    # ======================================
    # Chart 5 - Individual Cost Distribution
    # ======================================

    costs = nc_data["cost"].dropna()

    fig, ax = plt.subplots(figsize=(12, 7))

    if not costs.empty:

        ax.hist(
            costs,
            bins=25,
            color="#648BBB",
            edgecolor="white"
        )

        ax.axvline(
            costs.mean(),
            color="#B91C1C",
            linewidth=2,
            label=f"Mean: EUR {costs.mean():,.2f}"
        )

        ax.axvline(
            costs.median(),
            color="#33966B",
            linestyle="--",
            linewidth=2,
            label=f"Median: EUR {costs.median():,.2f}"
        )

        ax.legend()

    ax.set_title(
        "Distribution of Individual NC Costs",
        fontsize=16,
        fontweight="bold"
    )

    ax.set_xlabel("Cost per NC (EUR)")
    ax.set_ylabel("Frequency")

    save_chart(
        fig,
        "copq_cost_distribution.png"
    )

    # ======================================
    # Chart 6 - Savings Simulation
    # ======================================

    fig, ax = plt.subplots(figsize=(13, 8))

    for scope, group in copq_simulation_df.groupby(
        "Scope"
    ):

        group = group.sort_values("Reduction_Rate")

        ax.plot(

            group["Reduction_Rate"],

            group["Net_Potential_Savings"],

            marker="o",

            linewidth=2,

            label=scope

        )

    ax.axhline(
        0,
        color="#B91C1C",
        linestyle="--",
        label="Break-even"
    )

    ax.set_title(
        "COPQ Potential Savings Simulation",
        fontsize=16,
        fontweight="bold"
    )

    ax.set_xlabel("Hypothetical Cost Reduction (%)")
    ax.set_ylabel("Net Potential Savings (EUR)")

    ax.legend()

    save_chart(
        fig,
        "copq_savings_simulation.png"
    )

    print("\n" + "=" * 75)
    print("QDIS - COPQ ECONOMIC CHARTS")
    print("=" * 75)

    print("\nCharts generated: 6")

    print("\nOutput directory:")
    print(charts_dir)

    return charts_dir

# ==========================================
# Load R Statistical Quality Results
# ==========================================

def load_statistical_results(data):

    csv_path = (
        BASE_DIR /
        "reports" /
        "statistical_analysis" /
        "all_kpi_statistical_results.csv"
    )

    if not csv_path.exists():

        raise FileNotFoundError(
            f"Statistical results not found: {csv_path}"
        )

    statistical_df = pd.read_csv(
        csv_path,
        encoding="utf-8-sig"
    )

    required_columns = [

        "KPI_ID",
        "Company",
        "Measurements",
        "OOS_Count",
        "Conformity",
        "Stability",
        "Normality",
        "Cpk",
        "Ppk",
        "Interpretation"

    ]

    missing_columns = [

        column for column in required_columns
        if column not in statistical_df.columns

    ]

    if missing_columns:

        raise ValueError(
            f"Missing statistical columns: {missing_columns}"
        )

    if statistical_df["KPI_ID"].isna().any():

        raise ValueError("Missing statistical KPI IDs.")

    if statistical_df["KPI_ID"].duplicated().any():

        raise ValueError("Duplicate KPI IDs in statistical results.")

    # Compare KPI coverage with the current database

    expected_ids = set(data["kpis"]["kpi_id"])

    available_ids = set(statistical_df["KPI_ID"])

    missing_kpis = expected_ids - available_ids

    unexpected_kpis = available_ids - expected_ids

    if missing_kpis or unexpected_kpis:

        raise ValueError(
            "Statistical KPI coverage mismatch. "
            f"Missing: {sorted(missing_kpis)}. "
            f"Unexpected: {sorted(unexpected_kpis)}."
        )

    # Connect statistical results to organizational IDs

    organization = (

        data["kpis"][["kpi_id", "process_id"]]

        .merge(
            data["processes"][[
                "process_id", "department_id"
            ]],
            on="process_id",
            validate="many_to_one"
        )

        .merge(
            data["departments"][[
                "department_id", "company_id"
            ]],
            on="department_id",
            validate="many_to_one"
        )

        .merge(
            data["companies"][[
                "company_id", "company_name", "industry"
            ]],
            on="company_id",
            validate="many_to_one"
        )
    )

    statistical_df = statistical_df.merge(

        organization,

        left_on="KPI_ID",

        right_on="kpi_id",

        how="left",

        validate="one_to_one"
    )

    if statistical_df["company_id"].isna().any():

        raise ValueError("Missing organizational relationships.")

    if not statistical_df["Company"].eq(
        statistical_df["company_name"]
    ).all():

        raise ValueError("Company information mismatch.")

    # Verify measurement counts by KPI

    expected_counts = (

        data["measurements"]
        .groupby("kpi_id")
        .size()

    )

    actual_counts = (

        statistical_df["KPI_ID"]
        .map(expected_counts)
        .fillna(0)

    )

    if not statistical_df["Measurements"].eq(
        actual_counts
    ).all():

        raise ValueError(
            "Measurement count mismatch. "
            "Regenerate the R statistical results."
        )

    print("\n" + "=" * 75)
    print("QDIS - R STATISTICAL RESULTS INTEGRATION")
    print("=" * 75)

    print("\nSource:", csv_path)

    print("Statistical KPIs:", len(statistical_df))

    print(
        "Measurements:",
        statistical_df["Measurements"].sum()
    )

    print("Missing KPIs:", len(missing_kpis))

    print("Unexpected KPIs:", len(unexpected_kpis))

    print("Integration status: SUCCESS")

    return statistical_df

# ==========================================
# Integrated Statistical Company Performance
# ==========================================

def integrated_statistical_performance(statistical_df):

    df = statistical_df.copy()

    df["is_unstable"] = (
        df["Stability"].eq("Signals of instability")
    )

    df["is_stable"] = (
        df["Stability"].eq("No implemented SPC signals")
    )

    df["stability_evaluable"] = (
        df["is_unstable"] | df["is_stable"]
    )

    df["is_non_normal"] = (
        df["Normality"].eq("Normality rejected")
    )

    df["is_exploratory"] = (
        df["Interpretation"].eq("Exploratory results only")
    )

    df["evaluated_measurements"] = (

        df["Measurements"].where(
            df["OOS_Count"].notna(), 0
        )

    )

    summary = (

        df.groupby([

            "company_id",
            "company_name",
            "industry"

        ])

        .agg(

            Total_KPIs=("KPI_ID", "count"),

            Total_Measurements=("Measurements", "sum"),

            Evaluated_Measurements=(
                "evaluated_measurements", "sum"
            ),

            OOS_Count=(
                "OOS_Count",
                lambda s: s.sum(min_count=1)
            ),

            Stable_KPIs=("is_stable", "sum"),

            Unstable_KPIs=("is_unstable", "sum"),

            Stability_Evaluable=(
                "stability_evaluable", "sum"
            ),

            Non_Normal_KPIs=("is_non_normal", "sum"),

            Exploratory_KPIs=("is_exploratory", "sum")

        )

        .reset_index()

    )

    summary["Conformity_Rate"] = (

        100 * (

            1 -

            summary["OOS_Count"] /

            summary["Evaluated_Measurements"].replace(
                0, np.nan
            )

        )

    )

    summary["Stability_Rate"] = (

        100 * summary["Stable_KPIs"] /

        summary["Stability_Evaluable"].replace(
            0, np.nan
        )

    )

    summary["Unstable_KPI_Rate"] = (

        100 * summary["Unstable_KPIs"] /

        summary["Stability_Evaluable"].replace(
            0, np.nan
        )

    )

    summary["Stability_Coverage"] = (

        100 * summary["Stability_Evaluable"] /

        summary["Total_KPIs"].replace(
            0, np.nan
        )

    )

    print("\n" + "=" * 75)
    print("QDIS - INTEGRATED STATISTICAL PERFORMANCE")
    print("=" * 75)

    print(summary.round(2).to_string(index=False))

    return summary

# ==========================================
# Prepare Integrated Quality Indicators
# ==========================================

def prepare_integrated_quality_data(
    integrated_statistical_df,
    nc_data,
    capa_data,
    risk_data,
    copq_company_df
):

    # Statistical indicators

    summary = integrated_statistical_df[[
        "company_id",
        "company_name",
        "industry",
        "Total_KPIs",
        "Total_Measurements",
        "Evaluated_Measurements",
        "OOS_Count",
        "Stable_KPIs",
        "Stability_Evaluable"
    ]].copy()

    # Non-conformity indicators

    nc_summary = (
        nc_data.groupby("company_id")
        .agg(
            Total_NCs=("nc_id", "count"),
            Closed_NCs=("is_closed", "sum"),
            Pending_NCs=("is_pending", "sum")
        )
        .reset_index()
    )

    # CAPA indicators

    capa_summary = (
        capa_data.groupby("company_id")
        .agg(
            Total_CAPA=("capa_id", "count"),
            Closed_CAPA=("is_closed", "sum"),
            Pending_CAPA=("is_pending", "sum"),
            Overdue_CAPA=("is_overdue", "sum"),
            Deadline_Evaluable=(
                "deadline_evaluable", "sum"
            ),
            Closed_On_Time=("closed_on_time", "sum")
        )
        .reset_index()
    )

    # FMEA risk indicators

    risks = risk_data.copy()

    risks["requires_investigation"] = (
        risks["high_priority_risk"] |
        risks["high_severity"]
    )

    risk_summary = (
        risks.groupby("company_id")
        .agg(
            Total_Risks=("risk_id", "count"),
            Valid_Risks=("valid_scores", "sum"),
            Investigation_Required=(
                "requires_investigation", "sum"
            )
        )
        .reset_index()
    )

    # Economic indicators

    economic_summary = copq_company_df[[
        "company_id",
        "Total_COPQ"
    ]].copy()

    # Merge independently aggregated indicators

    for source in [
        nc_summary,
        capa_summary,
        risk_summary,
        economic_summary
    ]:

        summary = summary.merge(
            source,
            on="company_id",
            how="left",
            validate="one_to_one"
        )

    # Missing event counts

    count_columns = [
        "Total_NCs",
        "Closed_NCs",
        "Pending_NCs",
        "Total_CAPA",
        "Closed_CAPA",
        "Pending_CAPA",
        "Overdue_CAPA",
        "Deadline_Evaluable",
        "Closed_On_Time",
        "Total_Risks",
        "Valid_Risks",
        "Investigation_Required"
    ]

    summary[count_columns] = (
        summary[count_columns]
        .fillna(0)
        .astype(int)
    )

    print("\n" + "=" * 75)
    print("QDIS - INTEGRATED QUALITY DATA")
    print("=" * 75)

    print(summary.round(2).to_string(index=False))

    return summary

# ==========================================
# Integrated Quality Score Engine
# ==========================================

def calculate_integrated_quality_score(
    quality_data,
    weights=None,
    copq_reference=IQS_COPQ_REFERENCE
):

    if weights is None:
        weights = IQS_WEIGHTS.copy()

    if set(weights) != set(IQS_WEIGHTS):
        raise ValueError("Invalid IQS dimensions.")

    if any(
        not np.isfinite(w) or w <= 0
        for w in weights.values()
    ):
        raise ValueError("Weights must be positive.")

    if not np.isclose(sum(weights.values()), 1):
        raise ValueError("IQS weights must sum to 1.")

    if (
        not np.isfinite(copq_reference)
        or copq_reference <= 0
    ):
        raise ValueError("Invalid COPQ reference.")

    df = quality_data.copy()

    def rate(numerator, denominator):

        return (
            100 * numerator /
            denominator.replace(0, np.nan)
        )

    # ======================================
    # Dimension 1 - Conformity
    # ======================================

    df["Conformity_Score"] = 100 - rate(
        df["OOS_Count"],
        df["Evaluated_Measurements"]
    )

    # Require complete conformity coverage

    df["Conformity_Score"] = (
        df["Conformity_Score"].where(
            df["Evaluated_Measurements"].eq(
                df["Total_Measurements"]
            )
        )
    )

    # ======================================
    # Dimension 2 - Statistical Stability
    # ======================================

    df["Stability_Score"] = rate(
        df["Stable_KPIs"],
        df["Stability_Evaluable"]
    )

    df["Stability_Score"] = (
        df["Stability_Score"].where(
            df["Stability_Evaluable"].eq(
                df["Total_KPIs"]
            )
        )
    )

    # ======================================
    # Dimension 3 - NC Management
    # ======================================

    df["NC_Management_Score"] = rate(
        df["Closed_NCs"],
        df["Total_NCs"]
    )

    # ======================================
    # Dimension 4 - CAPA Performance
    # ======================================

    df["CAPA_Closure_Rate"] = rate(
        df["Closed_CAPA"],
        df["Total_CAPA"]
    )

    df["CAPA_On_Time_Rate"] = rate(
        df["Closed_On_Time"],
        df["Deadline_Evaluable"]
    )

    df["CAPA_Performance_Score"] = (
        df["CAPA_Closure_Rate"] +
        df["CAPA_On_Time_Rate"]
    ) / 2

    df["CAPA_Performance_Score"] = (
        df["CAPA_Performance_Score"].where(
            df["Deadline_Evaluable"].eq(
                df["Closed_CAPA"]
            )
        )
    )

    # ======================================
    # Dimension 5 - Risk Management
    # ======================================

    df["Risk_Management_Score"] = 100 - rate(
        df["Investigation_Required"],
        df["Valid_Risks"]
    )

    df["Risk_Management_Score"] = (
        df["Risk_Management_Score"].where(
            df["Valid_Risks"].eq(
                df["Total_Risks"]
            )
        )
    )

    # ======================================
    # Dimension 6 - Economic Performance
    # ======================================

    df["COPQ_per_1000_Measurements"] = (
        1000 * df["Total_COPQ"] /
        df["Total_Measurements"].replace(
            0, np.nan
        )
    )

    df["Economic_Score"] = (
        100 * (
            1 -
            df["COPQ_per_1000_Measurements"] /
            copq_reference
        )
    ).clip(lower=0, upper=100)

    # ======================================
    # Validate dimension scores
    # ======================================

    dimension_columns = list(weights)

    for column in dimension_columns:

        invalid = (
            df[column].notna() &
            ~df[column].between(0, 100)
        )

        if invalid.any():
            raise ValueError(
                f"Invalid dimension score: {column}"
            )

    df["Evaluable_Dimensions"] = (
        df[dimension_columns]
        .notna()
        .sum(axis=1)
    )

    df["Dimension_Coverage"] = (
        100 * df["Evaluable_Dimensions"] /
        len(dimension_columns)
    )

    # ======================================
    # Weighted contributions
    # ======================================

    contribution_columns = []

    for dimension, weight in weights.items():

        contribution_name = (
            dimension.replace(
                "_Score", "_Contribution"
            )
        )

        df[contribution_name] = (
            df[dimension] * weight
        )

        contribution_columns.append(
            contribution_name
        )

    # Do not silently ignore missing dimensions

    df["IQS"] = df[contribution_columns].sum(
        axis=1,
        min_count=len(dimension_columns)
    )

    # ======================================
    # IQS classification
    # ======================================

    df["IQS_Classification"] = np.select(
        [
            df["IQS"].isna(),
            df["IQS"].ge(85),
            df["IQS"].ge(70),
            df["IQS"].ge(50)
        ],
        [
            "Not Evaluable",
            "Excellent",
            "Good",
            "Needs Improvement"
        ],
        default="Poor"
    )

    # Identify weakest dimension

    def weakest_dimension(row):

        if row.isna().any():
            return "Not Evaluable"

        return row.idxmin().replace(
            "_Score", ""
        )

    df["Weakest_Dimension"] = (
        df[dimension_columns].apply(
            weakest_dimension,
            axis=1
        )
    )

    # Weighted improvement opportunity

    for dimension, weight in weights.items():

        opportunity_name = dimension.replace(
            "_Score", "_Opportunity"
        )

        df[opportunity_name] = (
            (100 - df[dimension]) * weight
        )

    return df

# ==========================================
# Integrated Company Quality Ranking
# ==========================================

def integrated_company_ranking(quality_scores):

    ranking = quality_scores.copy()

    ranking["Rank"] = (
        ranking["IQS"]
        .rank(
            method="min",
            ascending=False
        )
        .astype("Int64")
    )

    ranking = (
        ranking.sort_values(
            ["IQS", "company_id"],
            ascending=[False, True],
            na_position="last"
        )
        .reset_index(drop=True)
    )

    ranking_columns = [
        "Rank",
        "company_name",
        "industry",
        "Conformity_Score",
        "Stability_Score",
        "NC_Management_Score",
        "CAPA_Performance_Score",
        "Risk_Management_Score",
        "Economic_Score",
        "IQS",
        "IQS_Classification",
        "Weakest_Dimension",
        "Dimension_Coverage"
    ]

    print("\n" + "=" * 75)
    print("QDIS - INTEGRATED COMPANY QUALITY RANKING")
    print("=" * 75)

    print(
        ranking[ranking_columns]
        .round(2)
        .to_string(index=False)
    )

    return ranking

# ==========================================
# Global Integrated Quality Score
# ==========================================

def global_integrated_quality_score(
    integrated_quality_data,
    weights=None,
    copq_reference=IQS_COPQ_REFERENCE
):

    sum_columns = [
        "Total_KPIs",
        "Total_Measurements",
        "Evaluated_Measurements",
        "OOS_Count",
        "Stable_KPIs",
        "Stability_Evaluable",
        "Total_NCs",
        "Closed_NCs",
        "Pending_NCs",
        "Total_CAPA",
        "Closed_CAPA",
        "Pending_CAPA",
        "Overdue_CAPA",
        "Deadline_Evaluable",
        "Closed_On_Time",
        "Total_Risks",
        "Valid_Risks",
        "Investigation_Required",
        "Total_COPQ"
    ]

    global_data = pd.DataFrame([{
        column: (
            integrated_quality_data[column]
            .sum(skipna=False)
        )
        for column in sum_columns
    }])

    global_data["company_name"] = "QDIS Global"

    global_scores = (
        calculate_integrated_quality_score(
            global_data,
            weights=weights,
            copq_reference=copq_reference
        )
    )

    active_weights = (
        IQS_WEIGHTS if weights is None else weights
    )

    dimensions = []

    for dimension, weight in active_weights.items():

        score = global_scores.loc[0, dimension]

        dimensions.append({
            "Dimension": dimension,
            "Score": score,
            "Weight_Pct": weight * 100,
            "Weighted_Contribution": score * weight,
            "Improvement_Opportunity": (
                (100 - score) * weight
            )
        })

    dimension_summary = pd.DataFrame(dimensions)

    print("\n" + "=" * 75)
    print("QDIS - GLOBAL INTEGRATED QUALITY SCORE")
    print("=" * 75)

    print(
        dimension_summary
        .round(2)
        .to_string(index=False)
    )

    print(
        "\nGlobal IQS:",
        round(global_scores.loc[0, "IQS"], 2)
    )

    print(
        "Classification:",
        global_scores.loc[
            0, "IQS_Classification"
        ]
    )

    print(
        "Weakest dimension:",
        global_scores.loc[
            0, "Weakest_Dimension"
        ]
    )

    print(
        "Dimension coverage:",
        global_scores.loc[
            0, "Dimension_Coverage"
        ],
        "%"
    )

    return global_scores, dimension_summary

# ==========================================
# IQS Sensitivity Analysis
# ==========================================

def iqs_sensitivity_analysis(integrated_quality_data):

    dimension_columns = list(IQS_WEIGHTS)

    scenarios = {
        "Base Model": list(IQS_WEIGHTS.values()),
        "Equal Weights": [1 / 6] * 6,
        "Statistical Focus": [
            0.30, 0.35, 0.10, 0.10, 0.10, 0.05
        ],
        "Operational Focus": [
            0.20, 0.10, 0.25, 0.25, 0.10, 0.10
        ],
        "Risk Focus": [
            0.20, 0.15, 0.10, 0.15, 0.30, 0.10
        ],
        "Economic Focus": [
            0.20, 0.10, 0.10, 0.10, 0.15, 0.35
        ]
    }

    results = []

    for scenario_name, scenario_weights in scenarios.items():

        weights = dict(
            zip(dimension_columns, scenario_weights)
        )

        scores = calculate_integrated_quality_score(
            integrated_quality_data,
            weights=weights
        )

        scores["Scenario"] = scenario_name

        scores["Rank"] = scores["IQS"].rank(
            method="min",
            ascending=False
        )

        results.append(
            scores[[
                "Scenario",
                "company_id",
                "company_name",
                "IQS",
                "Rank",
                "IQS_Classification"
            ]]
        )

    sensitivity_df = pd.concat(
        results, ignore_index=True
    )

    # Baseline scores and positions

    baseline = (
        sensitivity_df.loc[
            sensitivity_df["Scenario"].eq("Base Model"),
            ["company_id", "IQS", "Rank"]
        ]
        .rename(columns={
            "IQS": "Base_IQS",
            "Rank": "Base_Rank"
        })
    )

    sensitivity_df = sensitivity_df.merge(
        baseline,
        on="company_id",
        validate="many_to_one"
    )

    sensitivity_df["IQS_Change"] = (
        sensitivity_df["IQS"] -
        sensitivity_df["Base_IQS"]
    )

    sensitivity_df["Rank_Change"] = (
        sensitivity_df["Base_Rank"] -
        sensitivity_df["Rank"]
    )

    # Score comparison matrix

    score_matrix = sensitivity_df.pivot(
        index="company_name",
        columns="Scenario",
        values="IQS"
    ).reindex(columns=list(scenarios))

    # Ranking comparison matrix

    ranking_matrix = sensitivity_df.pivot(
        index="company_name",
        columns="Scenario",
        values="Rank"
    ).reindex(columns=list(scenarios))

    print("\n" + "=" * 75)
    print("QDIS - IQS SENSITIVITY ANALYSIS")
    print("=" * 75)

    print("\nScore comparison:\n")
    print(score_matrix.round(2).to_string())

    print("\nRanking comparison:\n")
    print(ranking_matrix.to_string())

    print("\nTotal scenarios:", len(scenarios))

    print(
        "Total company-scenario evaluations:",
        len(sensitivity_df)
    )

    return sensitivity_df, score_matrix, ranking_matrix

# ==========================================
# IQS Ranking Robustness
# ==========================================

def iqs_robustness_analysis(sensitivity_df):

    df = sensitivity_df.copy()

    df["is_first"] = df["Rank"].eq(1)

    df["is_top_three"] = df["Rank"].le(3)

    summary = (
        df.groupby(["company_id", "company_name"])
        .agg(
            Total_Scenarios=("Scenario", "count"),
            Evaluable_Scenarios=("IQS", "count"),
            Base_IQS=("Base_IQS", "first"),
            Base_Rank=("Base_Rank", "first"),
            Average_IQS=("IQS", "mean"),
            Minimum_IQS=("IQS", "min"),
            Maximum_IQS=("IQS", "max"),
            IQS_Std=("IQS", "std"),
            Average_Rank=("Rank", "mean"),
            Best_Rank=("Rank", "min"),
            Worst_Rank=("Rank", "max"),
            First_Position_Count=("is_first", "sum"),
            Top_Three_Count=("is_top_three", "sum")
        )
        .reset_index()
    )

    summary["IQS_Range"] = (
        summary["Maximum_IQS"] -
        summary["Minimum_IQS"]
    )

    summary["Rank_Range"] = (
        summary["Worst_Rank"] -
        summary["Best_Rank"]
    )

    summary["First_Position_Rate"] = (
        100 * summary["First_Position_Count"] /
        summary["Evaluable_Scenarios"].replace(
            0, np.nan
        )
    )

    summary["Top_Three_Rate"] = (
        100 * summary["Top_Three_Count"] /
        summary["Evaluable_Scenarios"].replace(
            0, np.nan
        )
    )

    summary = summary.sort_values(
        ["Average_Rank", "Average_IQS"],
        ascending=[True, False]
    ).reset_index(drop=True)

    print("\n" + "=" * 75)
    print("QDIS - IQS RANKING ROBUSTNESS")
    print("=" * 75)

    print(summary.round(2).to_string(index=False))

    print(
        "\nRobustness is evaluated only across "
        "the selected weighting scenarios."
    )

    return summary

# ==========================================
# Integrated Quality Score Visualization
# ==========================================

def plot_iqs_analysis(
    company_quality_ranking,
    iqs_dimensions,
    score_matrix,
    ranking_matrix
):

    charts_dir = QUALITY_DIR / "charts" / "iqs"
    charts_dir.mkdir(parents=True, exist_ok=True)

    sns.set_theme(style="whitegrid")

    def save_chart(fig, filename):

        fig.tight_layout()

        fig.savefig(
            charts_dir / filename,
            dpi=300,
            bbox_inches="tight"
        )

        plt.close(fig)

    # ======================================
    # Chart 1 - Company Quality Ranking
    # ======================================

    ranking = (
        company_quality_ranking
        .dropna(subset=["IQS"])
        .sort_values("IQS")
    )

    fig, ax = plt.subplots(figsize=(12, 7))

    colors = ranking["IQS_Classification"].map({
        "Excellent": "#33966B",
        "Good": "#648BBB",
        "Needs Improvement": "#D97706",
        "Poor": "#B91C1C"
    })

    bars = ax.barh(
        ranking["company_name"],
        ranking["IQS"],
        color=colors
    )

    ax.bar_label(
        bars,
        fmt="%.2f",
        padding=5
    )

    for threshold in [50, 70, 85]:

        ax.axvline(
            threshold,
            linestyle="--",
            color="gray",
            alpha=0.6
        )

    ax.set_xlim(0, 110)
    ax.set_xlabel("Integrated Quality Score")
    ax.set_title(
        "Integrated Company Quality Ranking",
        fontsize=16,
        fontweight="bold"
    )

    save_chart(
        fig,
        "iqs_company_ranking.png"
    )

    # ======================================
    # Chart 2 - Company Dimension Heatmap
    # ======================================

    dimension_columns = list(IQS_WEIGHTS)

    dimension_data = (
        company_quality_ranking
        .set_index("company_name")[dimension_columns]
    )

    dimension_data.columns = [
        c.replace("_Score", "").replace("_", " ")
        for c in dimension_columns
    ]

    fig, ax = plt.subplots(figsize=(13, 7))

    sns.heatmap(
        dimension_data,
        annot=True,
        fmt=".2f",
        cmap="RdYlGn",
        vmin=0,
        vmax=100,
        linewidths=0.5,
        cbar_kws={"label": "Dimension Score"},
        ax=ax
    )

    ax.set_title(
        "Company Quality Dimension Comparison",
        fontsize=16,
        fontweight="bold"
    )

    ax.set_xlabel("")
    ax.set_ylabel("Company")

    plt.setp(
        ax.get_xticklabels(),
        rotation=25,
        ha="right"
    )

    save_chart(
        fig,
        "iqs_dimension_heatmap.png"
    )

    # ======================================
    # Chart 3 - Global Quality Radar
    # ======================================

    labels = [
        name.replace("_Score", "").replace("_", " ")
        for name in iqs_dimensions["Dimension"]
    ]

    values = iqs_dimensions["Score"].tolist()

    angles = np.linspace(
        0,
        2 * np.pi,
        len(labels),
        endpoint=False
    ).tolist()

    fig, ax = plt.subplots(
        figsize=(10, 9),
        subplot_kw={"projection": "polar"}
    )

    if all(np.isfinite(values)):

        ax.plot(
            angles + angles[:1],
            values + values[:1],
            color="#648BBB",
            linewidth=2.5
        )

        ax.fill(
            angles + angles[:1],
            values + values[:1],
            color="#648BBB",
            alpha=0.20
        )

    else:

        ax.text(
            0.5, 0.5,
            "Incomplete dimension data",
            transform=ax.transAxes,
            ha="center"
        )

    ax.set_xticks(angles)
    ax.set_xticklabels(labels)
    ax.tick_params(axis="x", pad=18)

    ax.set_ylim(0, 100)
    ax.set_yticks([20, 40, 60, 80, 100])

    ax.set_theta_offset(np.pi / 2)
    ax.set_theta_direction(-1)

    ax.set_title(
        "Global Integrated Quality Profile",
        fontsize=16,
        fontweight="bold",
        pad=35
    )

    save_chart(
        fig,
        "iqs_global_radar.png"
    )

    # ======================================
    # Chart 4 - Improvement Opportunities
    # ======================================

    opportunities = iqs_dimensions.sort_values(
        "Improvement_Opportunity"
    ).copy()

    opportunities["Label"] = (
        opportunities["Dimension"]
        .str.replace("_Score", "", regex=False)
        .str.replace("_", " ", regex=False)
    )

    fig, ax = plt.subplots(figsize=(12, 7))

    bars = ax.barh(
        opportunities["Label"],
        opportunities["Improvement_Opportunity"],
        color="#648BBB"
    )

    ax.bar_label(
        bars,
        fmt="+%.2f",
        padding=5
    )

    ax.margins(x=0.20)

    ax.set_title(
        "Maximum Theoretical IQS Improvement",
        fontsize=16,
        fontweight="bold"
    )

    ax.set_xlabel("Potential Additional IQS Points")

    save_chart(
        fig,
        "iqs_improvement_opportunities.png"
    )

    # ======================================
    # Chart 5 - Sensitivity Heatmap
    # ======================================

    fig, ax = plt.subplots(figsize=(14, 7))

    sns.heatmap(
        score_matrix,
        annot=True,
        fmt=".2f",
        cmap="RdYlGn",
        vmin=0,
        vmax=100,
        linewidths=0.5,
        cbar_kws={"label": "IQS"},
        ax=ax
    )

    ax.set_title(
        "IQS Weighting Sensitivity Analysis",
        fontsize=16,
        fontweight="bold"
    )

    ax.set_xlabel("Weighting Scenario")
    ax.set_ylabel("Company")

    plt.setp(
        ax.get_xticklabels(),
        rotation=25,
        ha="right"
    )

    save_chart(
        fig,
        "iqs_sensitivity_heatmap.png"
    )

    # ======================================
    # Chart 6 - Ranking Sensitivity
    # ======================================

    fig, ax = plt.subplots(figsize=(14, 8))

    for company, row in ranking_matrix.iterrows():

        ax.plot(
            ranking_matrix.columns,
            row.values,
            marker="o",
            linewidth=2,
            label=company
        )

    ax.set_ylim(
        len(ranking_matrix) + 0.5,
        0.5
    )

    ax.set_yticks(
        range(1, len(ranking_matrix) + 1)
    )

    ax.set_title(
        "Company Ranking Across Weighting Scenarios",
        fontsize=16,
        fontweight="bold"
    )

    ax.set_xlabel("Weighting Scenario")
    ax.set_ylabel("Ranking Position")

    ax.legend(
        bbox_to_anchor=(1.02, 1),
        loc="upper left"
    )

    plt.setp(
        ax.get_xticklabels(),
        rotation=25,
        ha="right"
    )

    save_chart(
        fig,
        "iqs_ranking_sensitivity.png"
    )

    print("\n" + "=" * 75)
    print("QDIS - INTEGRATED QUALITY SCORE CHARTS")
    print("=" * 75)

    print("\nCharts generated: 6")

    print("\nOutput directory:")
    print(charts_dir)

    return charts_dir

# ==========================================
# Prepare Integrated Process Priority Data
# ==========================================

def prepare_process_priority_data(
    data,
    statistical_df,
    nc_data,
    capa_data,
    risk_data,
    copq_process_df
):

    # ======================================
    # Organizational structure
    # ======================================

    summary = (
        data["processes"][[
            "process_id",
            "process_name",
            "department_id"
        ]]

        .merge(
            data["departments"][[
                "department_id",
                "department_name",
                "company_id"
            ]],
            on="department_id",
            validate="many_to_one"
        )

        .merge(
            data["companies"][[
                "company_id",
                "company_name",
                "industry"
            ]],
            on="company_id",
            validate="many_to_one"
        )
    )

    # ======================================
    # Statistical indicators
    # ======================================

    stats = statistical_df.copy()

    stats["is_unstable"] = (
        stats["Stability"].eq(
            "Signals of instability"
        )
    )

    stats["stability_evaluable"] = (
        stats["Stability"].isin([
            "Signals of instability",
            "No implemented SPC signals"
        ])
    )

    stats["evaluated_measurements"] = (
        stats["Measurements"].where(
            stats["OOS_Count"].notna(), 0
        )
    )

    statistical_summary = (
        stats.groupby("process_id")
        .agg(
            Total_KPIs=("KPI_ID", "count"),
            Total_Measurements=(
                "Measurements", "sum"
            ),
            Evaluated_Measurements=(
                "evaluated_measurements", "sum"
            ),
            OOS_Count=(
                "OOS_Count",
                lambda s: s.sum(min_count=1)
            ),
            Unstable_KPIs=(
                "is_unstable", "sum"
            ),
            Stability_Evaluable=(
                "stability_evaluable", "sum"
            ),
            Nelson_Flagged_Points=(
                "Nelson_Flagged", "sum"
            )
        )
        .reset_index()
    )

    # ======================================
    # Non-conformity indicators
    # ======================================

    nc = nc_data.copy()

    nc["high_priority_pending"] = (
        nc["is_pending"] &
        nc["is_high_priority"]
    )

    nc["critical_pending"] = (
        nc["is_pending"] &
        nc["severity"].eq("Critical")
    )

    nc["pending_severity_weight"] = (
        nc["severity_weight"].where(
            nc["is_pending"], 0
        )
    )

    nc_summary = (
        nc.groupby("process_id")
        .agg(
            Total_NCs=("nc_id", "count"),
            Closed_NCs=("is_closed", "sum"),
            Pending_NCs=("is_pending", "sum"),
            High_Priority_Pending=(
                "high_priority_pending", "sum"
            ),
            Critical_Pending=(
                "critical_pending", "sum"
            ),
            Pending_Severity_Weight=(
                "pending_severity_weight", "sum"
            ),
            Oldest_Pending_NC=(
                "pending_age_days", "max"
            )
        )
        .reset_index()
    )

    # ======================================
    # CAPA indicators
    # ======================================

    capa = capa_data.copy()

    capa["high_priority_overdue"] = (
        capa["is_overdue"] &
        capa["is_high_priority"]
    )

    capa_summary = (
        capa.groupby("process_id")
        .agg(
            Total_CAPA=("capa_id", "count"),
            Closed_CAPA=("is_closed", "sum"),
            Pending_CAPA=("is_pending", "sum"),
            Overdue_CAPA=("is_overdue", "sum"),
            High_Priority_Overdue=(
                "high_priority_overdue", "sum"
            ),
            Maximum_Overdue_Days=(
                "overdue_days", "max"
            ),
            Deadline_Evaluable=(
                "deadline_evaluable", "sum"
            ),
            Closed_On_Time=(
                "closed_on_time", "sum"
            )
        )
        .reset_index()
    )

    # ======================================
    # FMEA indicators
    # ======================================

    risks = risk_data.copy()

    risks["requires_investigation"] = (
        risks["high_priority_risk"] |
        risks["high_severity"]
    )

    risks["critical_risk"] = (
        risks["risk_level"].eq("Critical")
    )

    risk_summary = (
        risks.groupby("process_id")
        .agg(
            Total_Risks=("risk_id", "count"),
            Valid_Risks=("valid_scores", "sum"),
            Investigation_Required=(
                "requires_investigation", "sum"
            ),
            Critical_Risks=(
                "critical_risk", "sum"
            ),
            High_Severity_Risks=(
                "high_severity", "sum"
            ),
            Average_RPN=(
                "calculated_rpn", "mean"
            ),
            Maximum_RPN=(
                "calculated_rpn", "max"
            ),
            Maximum_Severity=(
                "severity", "max"
            )
        )
        .reset_index()
    )

    # ======================================
    # Economic indicators
    # ======================================

    economic_summary = copq_process_df[[
        "process_id",
        "Total_COPQ",
        "Pending_NC_Cost",
        "High_Priority_Cost",
        "COPQ_per_1000_Measurements"
    ]].copy()

    # ======================================
    # Merge all aggregated indicators
    # ======================================

    for source in [
        statistical_summary,
        nc_summary,
        capa_summary,
        risk_summary,
        economic_summary
    ]:

        summary = summary.merge(
            source,
            on="process_id",
            how="left",
            validate="one_to_one"
        )

    # Missing event counts

    count_columns = [
        "Total_KPIs",
        "Total_Measurements",
        "Evaluated_Measurements",
        "Unstable_KPIs",
        "Stability_Evaluable",
        "Nelson_Flagged_Points",
        "Total_NCs",
        "Closed_NCs",
        "Pending_NCs",
        "High_Priority_Pending",
        "Critical_Pending",
        "Pending_Severity_Weight",
        "Total_CAPA",
        "Closed_CAPA",
        "Pending_CAPA",
        "Overdue_CAPA",
        "High_Priority_Overdue",
        "Deadline_Evaluable",
        "Closed_On_Time",
        "Total_Risks",
        "Valid_Risks",
        "Investigation_Required",
        "Critical_Risks",
        "High_Severity_Risks"
    ]

    summary[count_columns] = (
        summary[count_columns]
        .fillna(0)
        .astype(int)
    )

    # ======================================
    # Derived process indicators
    # ======================================

    def rate(numerator, denominator):

        return (
            100 * numerator /
            denominator.replace(0, np.nan)
        )

    summary["OOS_Rate"] = rate(
        summary["OOS_Count"],
        summary["Evaluated_Measurements"]
    )

    summary["Unstable_KPI_Rate"] = rate(
        summary["Unstable_KPIs"],
        summary["Stability_Evaluable"]
    )

    summary["NC_Closure_Rate"] = rate(
        summary["Closed_NCs"],
        summary["Total_NCs"]
    )

    summary["CAPA_Overdue_Rate"] = rate(
        summary["Overdue_CAPA"],
        summary["Pending_CAPA"]
    )

    summary["Risk_Investigation_Rate"] = rate(
        summary["Investigation_Required"],
        summary["Valid_Risks"]
    )

    summary = (
        summary.sort_values("process_id")
        .reset_index(drop=True)
    )

    display_columns = [
        "process_id",
        "company_name",
        "process_name",
        "Total_KPIs",
        "Total_Measurements",
        "OOS_Rate",
        "Unstable_KPI_Rate",
        "Total_NCs",
        "Pending_NCs",
        "Critical_Pending",
        "Overdue_CAPA",
        "Investigation_Required",
        "Maximum_RPN",
        "Total_COPQ"
    ]

    print("\n" + "=" * 75)
    print("QDIS - INTEGRATED PROCESS PRIORITY DATA")
    print("=" * 75)

    print(
        summary[display_columns]
        .round(2)
        .to_string(index=False)
    )

    print("\nTotal integrated processes:", len(summary))

    print(
        "Integrated dataset dimensions:",
        summary.shape
    )

    return summary

# ==========================================
# Integrated Process Data Validation
# ==========================================

def validate_process_priority_data(
    process_priority_data,
    data
):

    df = process_priority_data

    checks = [
        (
            "Total processes",
            len(df),
            len(data["processes"])
        ),
        (
            "Unique process IDs",
            df["process_id"].nunique(),
            len(data["processes"])
        ),
        (
            "Total KPIs",
            df["Total_KPIs"].sum(),
            len(data["kpis"])
        ),
        (
            "Total measurements",
            df["Total_Measurements"].sum(),
            len(data["measurements"])
        ),
        (
            "Total non-conformities",
            df["Total_NCs"].sum(),
            len(data["non_conformities"])
        ),
        (
            "Total CAPA",
            df["Total_CAPA"].sum(),
            len(data["capa"])
        ),
        (
            "Total FMEA risks",
            df["Total_Risks"].sum(),
            len(data["risks"])
        ),
        (
            "Total recorded COPQ",
            df["Total_COPQ"].sum(min_count=1),
            data["non_conformities"]["cost"].sum()
        )
    ]

    results = []

    for metric, actual, expected in checks:

        passed = np.isclose(
            actual,
            expected,
            rtol=0,
            atol=0.005
        )

        results.append({
            "Validation": metric,
            "Actual": actual,
            "Expected": expected,
            "Difference": actual - expected,
            "Result": "PASS" if passed else "FAIL"
        })

    validation_df = pd.DataFrame(results)

    print("\n" + "=" * 75)
    print("QDIS - PROCESS PRIORITY DATA VALIDATION")
    print("=" * 75)

    print(
        validation_df.round(2)
        .to_string(index=False)
    )

    if validation_df["Result"].eq("FAIL").any():

        raise ValueError(
            "Integrated process data validation failed."
        )

    print("\nValidation status: SUCCESS")

    return validation_df

# ==========================================
# Process Priority Score Engine
# ==========================================

def calculate_process_priority_score(
    process_priority_data,
    weights=None,
    oos_reference=PPS_OOS_REFERENCE,
    copq_reference=PPS_COPQ_REFERENCE,
    rpn_reference=PPS_RPN_REFERENCE
):

    if weights is None:
        weights = PPS_WEIGHTS.copy()

    if set(weights) != set(PPS_WEIGHTS):
        raise ValueError("Invalid PPS dimensions.")

    if any(
        not np.isfinite(w) or w <= 0
        for w in weights.values()
    ):
        raise ValueError("Weights must be positive.")

    if not np.isclose(sum(weights.values()), 1):
        raise ValueError("PPS weights must sum to 1.")

    for reference in [
        oos_reference,
        copq_reference,
        rpn_reference
    ]:
        if not np.isfinite(reference) or reference <= 0:
            raise ValueError("Invalid PPS reference.")

    df = process_priority_data.copy()

    def rate(numerator, denominator):

        return (
            100 * numerator /
            denominator.replace(0, np.nan)
        )

    # ======================================
    # Dimension 1 - Non-Conformity Priority
    # ======================================

    df["Non_Conformity_Priority"] = (
        100 * df["OOS_Rate"] / oos_reference
    ).clip(0, 100)

    df["Non_Conformity_Priority"] = (
        df["Non_Conformity_Priority"].where(
            df["Evaluated_Measurements"].eq(
                df["Total_Measurements"]
            )
        )
    )

    # ======================================
    # Dimension 2 - Statistical Instability
    # ======================================

    df["Instability_Priority"] = (
        df["Unstable_KPI_Rate"]
    )

    df["Instability_Priority"] = (
        df["Instability_Priority"].where(
            df["Stability_Evaluable"].eq(
                df["Total_KPIs"]
            )
        )
    )

    # ======================================
    # Dimension 3 - Pending NC Severity
    # ======================================

    df["Pending_Severity_Priority"] = rate(
        df["Pending_Severity_Weight"],
        4 * df["Total_NCs"]
    )

    # No recorded non-conformities

    df.loc[
        df["Total_NCs"].eq(0),
        "Pending_Severity_Priority"
    ] = 0.0

    # ======================================
    # Dimension 4 - Overdue CAPA
    # ======================================

    df["CAPA_Priority"] = rate(
        df["Overdue_CAPA"],
        df["Total_CAPA"]
    )

    # No recorded CAPA

    df.loc[
        df["Total_CAPA"].eq(0),
        "CAPA_Priority"
    ] = 0.0

    # ======================================
    # Dimension 5 - FMEA Risk Exposure
    # ======================================

    df["RPN_Priority"] = (
        100 * df["Maximum_RPN"] /
        rpn_reference
    ).clip(0, 100)

    df["FMEA_Priority"] = (
        df["Risk_Investigation_Rate"] +
        df["RPN_Priority"]
    ) / 2

    df["FMEA_Priority"] = (
        df["FMEA_Priority"].where(
            df["Valid_Risks"].eq(
                df["Total_Risks"]
            )
        )
    )

    # ======================================
    # Dimension 6 - Economic Impact
    # ======================================

    df["Economic_Priority"] = (
        100 * df["COPQ_per_1000_Measurements"] /
        copq_reference
    ).clip(0, 100)

    # ======================================
    # Validate dimension scores
    # ======================================

    dimension_columns = list(weights)

    for column in dimension_columns:

        invalid = (
            df[column].notna() &
            ~df[column].between(0, 100)
        )

        if invalid.any():
            raise ValueError(
                f"Invalid PPS dimension: {column}"
            )

    df["Evaluable_Dimensions"] = (
        df[dimension_columns].notna().sum(axis=1)
    )

    df["Dimension_Coverage"] = (
        100 * df["Evaluable_Dimensions"] /
        len(dimension_columns)
    )

    # ======================================
    # Weighted contributions
    # ======================================

    contribution_columns = []

    for dimension, weight in weights.items():

        column = dimension.replace(
            "_Priority", "_Contribution"
        )

        df[column] = df[dimension] * weight

        contribution_columns.append(column)

    df["PPS"] = df[contribution_columns].sum(
        axis=1,
        min_count=len(dimension_columns)
    )

    # ======================================
    # Numerical priority classification
    # ======================================

    df["PPS_Classification"] = np.select(
        [
            df["PPS"].isna(),
            df["PPS"].ge(75),
            df["PPS"].ge(50),
            df["PPS"].ge(25)
        ],
        [
            "Not Evaluable",
            "Critical",
            "High",
            "Medium"
        ],
        default="Low"
    )

    # ======================================
    # Main priority driver
    # ======================================

    def main_driver(row):

        if row.isna().any():
            return "Not Evaluable"

        return row.idxmax().replace(
            "_Contribution", ""
        )

    df["Main_Priority_Driver"] = (
        df[contribution_columns].apply(
            main_driver,
            axis=1
        )
    )

    return df

# ==========================================
# Critical Process Escalation
# ==========================================

def apply_process_escalation(process_scores):

    df = process_scores.copy()

    df["Escalation_Critical_NC"] = (
        df["Critical_Pending"].gt(0)
    )

    df["Escalation_Critical_FMEA"] = (
        df["Critical_Risks"].gt(0)
    )

    df["Escalation_Maximum_Severity"] = (
        df["Maximum_Severity"].ge(10)
    )

    df["Escalation_Overdue_CAPA"] = (
        df["High_Priority_Overdue"].gt(0)
    )

    rules = {
        "Escalation_Critical_NC":
            "Pending critical NC",

        "Escalation_Critical_FMEA":
            "Critical FMEA risk",

        "Escalation_Maximum_Severity":
            "Maximum FMEA severity",

        "Escalation_Overdue_CAPA":
            "High-priority overdue CAPA"
    }

    df["Escalation_Count"] = (
        df[list(rules)].sum(axis=1)
    )

    df["Escalation_Required"] = (
        df["Escalation_Count"].gt(0)
    )

    def escalation_reasons(row):

        reasons = [
            description
            for column, description in rules.items()
            if pd.notna(row[column]) and bool(row[column])
        ]

        return "; ".join(reasons) if reasons else "None"

    df["Escalation_Reasons"] = df.apply(
        escalation_reasons,
        axis=1
    )

    df["Final_Priority"] = np.select(
        [
            df["Escalation_Required"],
            df["PPS"].isna()
        ],
        [
            "Critical Review",
            "Not Evaluable"
        ],
        default=df["PPS_Classification"].to_numpy()
    )

    return df

# ==========================================
# Integrated Process Priority Ranking
# ==========================================

def process_priority_ranking(process_scores):

    ranking = process_scores.copy()

    # Numerical score ranking

    ranking["PPS_Rank"] = (
        ranking["PPS"]
        .rank(method="min", ascending=False)
        .astype("Int64")
    )

    priority_order = {
        "Critical Review": 1,
        "Critical": 2,
        "High": 3,
        "Medium": 4,
        "Low": 5,
        "Not Evaluable": 6
    }

    ranking["Priority_Order"] = (
        ranking["Final_Priority"].map(priority_order)
    )

    # Operational investigation order

    ranking = (
        ranking.sort_values(
            [
                "Priority_Order",
                "PPS",
                "Escalation_Count",
                "process_id"
            ],
            ascending=[True, False, False, True],
            na_position="last"
        )
        .reset_index(drop=True)
    )

    ranking["Investigation_Rank"] = np.arange(
        1, len(ranking) + 1
    )

    # Keep incomplete non-escalated records unranked

    ranking["Investigation_Rank"] = (
        ranking["Investigation_Rank"]
        .astype("Int64")
        .where(
            ranking["Final_Priority"].ne(
                "Not Evaluable"
            )
        )
    )

    display_columns = [
        "Investigation_Rank",
        "PPS_Rank",
        "process_id",
        "company_name",
        "process_name",
        "PPS",
        "PPS_Classification",
        "Final_Priority",
        "Main_Priority_Driver",
        "Escalation_Count",
        "Dimension_Coverage"
    ]

    print("\n" + "=" * 75)
    print("QDIS - INTEGRATED PROCESS PRIORITY RANKING")
    print("=" * 75)

    print(
        ranking[display_columns]
        .round(2)
        .to_string(index=False)
    )

    return ranking

# ==========================================
# Global Process Priority Overview
# ==========================================

def global_process_priority_overview(ranking):

    total = len(ranking)

    evaluable = int(
        ranking["PPS"].notna().sum()
    )

    escalated = int(
        ranking["Escalation_Required"].sum()
    )

    def percentage(value, denominator):
        return (
            100 * value / denominator
            if denominator > 0 else np.nan
        )

    summary = pd.DataFrame({

        "Metric": [

            "Total processes",
            "Evaluable processes",
            "Not evaluable processes",
            "Evaluation coverage (%)",
            "Average PPS",
            "Median PPS",
            "Minimum PPS",
            "Maximum PPS",
            "PPS standard deviation",

            "Numerical Low priority",
            "Numerical Medium priority",
            "Numerical High priority",
            "Numerical Critical priority",

            "Processes requiring escalation",
            "Escalation rate (%)",

            "Processes with pending critical NC",
            "Processes with critical FMEA risk",
            "Processes with maximum FMEA severity",
            "Processes with high-priority overdue CAPA",

            "Escalated processes below High PPS",
            "Escalated processes without evaluable PPS"

        ],

        "Value": [

            total,
            evaluable,
            total - evaluable,
            percentage(evaluable, total),
            ranking["PPS"].mean(),
            ranking["PPS"].median(),
            ranking["PPS"].min(),
            ranking["PPS"].max(),
            ranking["PPS"].std(),

            ranking["PPS_Classification"].eq("Low").sum(),
            ranking["PPS_Classification"].eq("Medium").sum(),
            ranking["PPS_Classification"].eq("High").sum(),
            ranking["PPS_Classification"].eq("Critical").sum(),

            escalated,
            percentage(escalated, total),

            ranking["Escalation_Critical_NC"].sum(),
            ranking["Escalation_Critical_FMEA"].sum(),
            ranking["Escalation_Maximum_Severity"].sum(),
            ranking["Escalation_Overdue_CAPA"].sum(),

            (
                ranking["Escalation_Required"] &
                ranking["PPS"].lt(50)
            ).sum(),

            (
                ranking["Escalation_Required"] &
                ranking["PPS"].isna()
            ).sum()

        ]

    })

    print("\n" + "=" * 75)
    print("QDIS - GLOBAL PROCESS PRIORITY OVERVIEW")
    print("=" * 75)

    print(summary.round(2).to_string(index=False))

    print("\nFinal investigation priority distribution:")

    print(
        ranking["Final_Priority"]
        .value_counts()
        .to_string()
    )

    return summary

# ==========================================
# Process Priority Score Visualization
# ==========================================

def plot_pps_analysis(process_ranking_df, top_n=15):

    charts_dir = QUALITY_DIR / "charts" / "pps"
    charts_dir.mkdir(parents=True, exist_ok=True)

    sns.set_theme(style="whitegrid")

    df = process_ranking_df.copy()

    priority_colors = {
        "Critical Review": "#B91C1C",
        "Critical": "#DC2626",
        "High": "#EA580C",
        "Medium": "#D4A72C",
        "Low": "#33966B",
        "Not Evaluable": "#94A3B8"
    }

    priority_levels = list(priority_colors)

    def save_chart(fig, filename):
        fig.tight_layout()
        fig.savefig(
            charts_dir / filename,
            dpi=300,
            bbox_inches="tight"
        )
        plt.close(fig)

    df["Process_Label"] = (
        df["company_name"] + " | " +
        df["process_name"]
    )

    top_processes = (
        df.dropna(subset=["Investigation_Rank"])
        .sort_values("Investigation_Rank")
        .head(top_n)
        .copy()
    )

    # ======================================
    # Chart 1 - Process Priority Ranking
    # ======================================

    plot_df = top_processes.iloc[::-1]

    fig, ax = plt.subplots(figsize=(15, 10))

    bars = ax.barh(
        plot_df["Process_Label"],
        plot_df["PPS"].fillna(0),
        color=plot_df["Final_Priority"].map(
            priority_colors
        )
    )

    ax.bar_label(
        bars,
        labels=[
            f"{v:.2f}" if pd.notna(v) else "N/A"
            for v in plot_df["PPS"]
        ],
        padding=5,
        fontsize=9
    )

    for threshold in [25, 50, 75]:
        ax.axvline(
            threshold,
            linestyle="--",
            color="gray",
            alpha=0.5
        )

    ax.set_xlim(0, 110)
    ax.set_xlabel("Process Priority Score")

    ax.set_title(
        "Top Process Investigation Priorities\n"
        "Ordered by final investigation rank",
        fontsize=16,
        fontweight="bold"
    )

    from matplotlib.patches import Patch

    ax.legend(
        handles=[
            Patch(color=color, label=level)
            for level, color in priority_colors.items()
            if level in plot_df["Final_Priority"].values
        ],
        loc="lower right"
    )

    save_chart(fig, "pps_process_ranking.png")

    # ======================================
    # Chart 2 - Priority Distribution
    # ======================================

    numerical = (
        df["PPS_Classification"]
        .value_counts()
        .reindex(priority_levels, fill_value=0)
    )

    final = (
        df["Final_Priority"]
        .value_counts()
        .reindex(priority_levels, fill_value=0)
    )

    fig, ax = plt.subplots(figsize=(12, 6))

    bottom = np.zeros(2)

    for level in priority_levels:

        values = np.array([
            numerical[level],
            final[level]
        ])

        bars = ax.bar(
            ["Numerical PPS", "Final Priority"],
            values,
            bottom=bottom,
            color=priority_colors[level],
            label=level
        )

        ax.bar_label(
            bars,
            labels=[
                str(int(v)) if v > 0 else ""
                for v in values
            ],
            label_type="center",
            color="white",
            fontweight="bold"
        )

        bottom += values

    ax.set_ylabel("Number of Processes")

    ax.set_title(
        "Process Priority Classification\n"
        "Before and After Escalation",
        fontsize=16,
        fontweight="bold"
    )

    ax.legend(
        bbox_to_anchor=(1.02, 1),
        loc="upper left"
    )

    save_chart(fig, "pps_priority_distribution.png")

    # ======================================
    # Chart 3 - Priority Dimension Heatmap
    # ======================================

    dimension_columns = list(PPS_WEIGHTS)

    heatmap_data = (
        top_processes
        .set_index("Process_Label")[dimension_columns]
    )

    heatmap_data.columns = [
        c.replace("_Priority", "").replace("_", " ")
        for c in dimension_columns
    ]

    fig, ax = plt.subplots(figsize=(15, 10))

    sns.heatmap(
        heatmap_data,
        annot=True,
        fmt=".1f",
        cmap="RdYlGn_r",
        vmin=0,
        vmax=100,
        linewidths=0.5,
        cbar_kws={"label": "Priority Dimension Score"},
        ax=ax
    )

    ax.set_title(
        "Top Process Priority Dimension Analysis",
        fontsize=16,
        fontweight="bold"
    )

    ax.set_xlabel("")
    ax.set_ylabel("Process")

    plt.setp(
        ax.get_xticklabels(),
        rotation=25,
        ha="right"
    )

    save_chart(fig, "pps_dimension_heatmap.png")

    # ======================================
    # Chart 4 - Company Process Priorities
    # ======================================

    company_matrix = pd.crosstab(
        df["company_name"],
        df["Final_Priority"]
    ).reindex(
        columns=priority_levels,
        fill_value=0
    )

    fig, ax = plt.subplots(figsize=(13, 7))

    bottom = np.zeros(len(company_matrix))

    for level in priority_levels:

        values = company_matrix[level].to_numpy()

        bars = ax.bar(
            company_matrix.index,
            values,
            bottom=bottom,
            color=priority_colors[level],
            label=level
        )

        ax.bar_label(
            bars,
            labels=[
                str(int(v)) if v > 0 else ""
                for v in values
            ],
            label_type="center",
            color="white",
            fontweight="bold"
        )

        bottom += values

    ax.set_title(
        "Final Process Priorities by Company",
        fontsize=16,
        fontweight="bold"
    )

    ax.set_ylabel("Number of Processes")

    ax.legend(
        bbox_to_anchor=(1.02, 1),
        loc="upper left"
    )

    plt.setp(
        ax.get_xticklabels(),
        rotation=25,
        ha="right"
    )

    save_chart(fig, "pps_company_priorities.png")

    # ======================================
    # Chart 5 - Escalation Drivers
    # ======================================

    escalation_drivers = pd.Series({

        "Pending critical NC":
            df["Escalation_Critical_NC"].sum(),

        "Critical FMEA risk":
            df["Escalation_Critical_FMEA"].sum(),

        "Maximum FMEA severity":
            df["Escalation_Maximum_Severity"].sum(),

        "High-priority overdue CAPA":
            df["Escalation_Overdue_CAPA"].sum()

    }).sort_values()

    fig, ax = plt.subplots(figsize=(12, 6))

    bars = ax.barh(
        escalation_drivers.index,
        escalation_drivers.values,
        color="#B91C1C"
    )

    ax.bar_label(bars, padding=5)
    ax.margins(x=0.15)

    ax.set_title(
        "Process Escalation Drivers",
        fontsize=16,
        fontweight="bold"
    )

    ax.set_xlabel("Number of Affected Processes")

    save_chart(fig, "pps_escalation_drivers.png")

    # ======================================
    # Chart 6 - Economic-Risk Matrix
    # ======================================

    fig, ax = plt.subplots(figsize=(13, 8))

    scatter_data = df.dropna(
        subset=["Total_COPQ", "PPS"]
    )

    sns.scatterplot(
        data=scatter_data,
        x="Total_COPQ",
        y="PPS",
        hue="Final_Priority",
        hue_order=[
            level for level in priority_levels
            if level in scatter_data["Final_Priority"].values
        ],
        palette=priority_colors,
        s=100,
        alpha=0.85,
        ax=ax
    )

    # Economic reference: observed median

    median_copq = scatter_data["Total_COPQ"].median()

    if pd.notna(median_copq):

        ax.axvline(
            median_copq,
            color="gray",
            linestyle="--",
            label="Median COPQ"
        )

    ax.axhline(
        50,
        color="gray",
        linestyle="--",
        label="High PPS threshold"
    )

    # Identify the five highest investigation priorities

    annotation_data = (
        scatter_data
        .dropna(subset=["Investigation_Rank"])
        .sort_values("Investigation_Rank")
        .head(5)
    )

    for _, row in annotation_data.iterrows():

        ax.annotate(
            f"ID {row['process_id']}",
            (row["Total_COPQ"], row["PPS"]),
            xytext=(5, 6),
            textcoords="offset points",
            fontsize=9
        )

    ax.set_ylim(0, 105)

    ax.set_title(
        "Economic Impact vs. Process Priority",
        fontsize=16,
        fontweight="bold"
    )

    ax.set_xlabel("Recorded COPQ (EUR)")
    ax.set_ylabel("Process Priority Score")

    ax.legend(
        bbox_to_anchor=(1.02, 1),
        loc="upper left"
    )

    save_chart(fig, "pps_economic_risk_matrix.png")

    # ======================================
    # Execution Summary
    # ======================================

    print("\n" + "=" * 75)
    print("QDIS - PROCESS PRIORITY CHARTS")
    print("=" * 75)

    print("\nCharts generated: 6")

    print("\nOutput directory:")
    print(charts_dir)

    return charts_dir

# ==========================================
# Automated Decision Support Engine
# ==========================================

def generate_process_recommendations(process_ranking_df):

    recommendations = []

    for _, row in process_ranking_df.iterrows():

        # Reusable recommendation builder

        def add_recommendation(
            rule_id,
            category,
            priority,
            finding,
            evidence,
            action,
            responsible
        ):

            recommendations.append({

                "Rule_ID": rule_id,
                "Company_ID": row["company_id"],
                "Company": row["company_name"],
                "Department": row["department_name"],
                "Process_ID": row["process_id"],
                "Process": row["process_name"],
                "Investigation_Rank": row["Investigation_Rank"],
                "PPS": row["PPS"],
                "Final_Process_Priority": row["Final_Priority"],
                "Category": category,
                "Recommendation_Priority": priority,
                "Finding": finding,
                "Evidence": evidence,
                "Recommended_Action": action,
                "Suggested_Responsible": responsible,
                "Decision_Status": "Pending Human Review"

            })

        # DSS-001 - Critical pending NC

        if row["Critical_Pending"] > 0:

            add_recommendation(
                "DSS-001",
                "Non-Conformity Management",
                "Critical",
                "Critical non-conformities remain pending",
                f"{row['Critical_Pending']} pending critical NCs",
                "Review containment measures, investigate root causes "
                "and assess the adequacy of corrective actions.",
                "Quality Manager"
            )

        # DSS-002 - High-priority overdue CAPA

        if row["High_Priority_Overdue"] > 0:

            add_recommendation(
                "DSS-002",
                "CAPA Management",
                "Critical",
                "High-priority CAPA deadline exceeded",
                f"{row['High_Priority_Overdue']} overdue High/Critical CAPA",
                "Escalate overdue actions, review implementation barriers "
                "and agree a justified recovery plan.",
                "Quality Manager / Process Owner"
            )

        # DSS-003 - Critical FMEA risk

        if row["Critical_Risks"] > 0:

            add_recommendation(
                "DSS-003",
                "Risk Management",
                "Critical",
                "Critical FMEA risk exposure",
                f"{row['Critical_Risks']} critical risks; "
                f"maximum RPN = {row['Maximum_RPN']:.0f}",
                "Review the FMEA assessment, existing controls and "
                "mitigation effectiveness; evaluate residual risk.",
                "Risk Owner"
            )

        # DSS-004 - Maximum FMEA severity

        if row["Maximum_Severity"] >= 10:

            add_recommendation(
                "DSS-004",
                "Risk Management",
                "Critical",
                "Maximum potential failure severity",
                f"Maximum FMEA severity = {row['Maximum_Severity']:.0f}",
                "Review potential failure consequences and determine "
                "whether additional controls or escalation are required.",
                "Risk Owner / Quality Manager"
            )

        # DSS-005 - Statistical instability

        if row["Unstable_KPIs"] > 0:

            add_recommendation(
                "DSS-005",
                "Statistical Quality",
                "High",
                "Statistical instability signals detected",
                f"{row['Unstable_KPIs']} of {row['Total_KPIs']} KPIs "
                f"with instability signals; "
                f"{row['Nelson_Flagged_Points']} Nelson-flagged points",
                "Review SPC charts, investigate special causes "
                "and verify measurement system performance.",
                "Quality Engineer"
            )

        # DSS-006 - Elevated OOS rate

        if (
            pd.notna(row["OOS_Rate"])
            and row["OOS_Rate"] >= DSS_OOS_THRESHOLD
        ):

            add_recommendation(
                "DSS-006",
                "Process Conformity",
                "High",
                "Elevated out-of-specification rate",
                f"OOS rate = {row['OOS_Rate']:.2f}%",
                "Investigate out-of-specification measurements, "
                "review process parameters and applicable specifications.",
                "Process Owner / Quality Engineer"
            )

        # DSS-007 - Pending NC backlog

        if row["Pending_NCs"] > 0:

            add_recommendation(
                "DSS-007",
                "Non-Conformity Management",
                "Medium",
                "Pending non-conformity backlog",
                f"{row['Pending_NCs']} pending NCs; "
                f"{row['High_Priority_Pending']} High/Critical",
                "Review pending investigations, assign ownership "
                "and establish justified resolution dates.",
                "Process Owner"
            )

        # DSS-008 - Overdue CAPA

        if row["Overdue_CAPA"] > 0:

            add_recommendation(
                "DSS-008",
                "CAPA Management",
                "High",
                "Overdue CAPA backlog",
                f"{row['Overdue_CAPA']} overdue CAPA",
                "Review overdue actions, deadlines, resources "
                "and implementation progress.",
                "CAPA Owner"
            )

        # DSS-009 - Elevated economic impact

        if (
            pd.notna(row["COPQ_per_1000_Measurements"])
            and row["COPQ_per_1000_Measurements"]
            >= DSS_COPQ_THRESHOLD
        ):

            add_recommendation(
                "DSS-009",
                "Economic Performance",
                "High",
                "Elevated normalized cost of poor quality",
                f"EUR {row['COPQ_per_1000_Measurements']:,.2f} "
                "per 1000 measurements",
                "Perform a cost Pareto analysis and assess "
                "the feasibility of targeted improvement projects.",
                "Quality Manager / Finance"
            )

        # DSS-010 - Incomplete evaluation

        if row["Dimension_Coverage"] < 100:

            add_recommendation(
                "DSS-010",
                "Data Quality",
                "High",
                "Incomplete process priority evaluation",
                f"Dimension coverage = {row['Dimension_Coverage']:.2f}%",
                "Complete missing information and validate source "
                "records before relying on the numerical PPS.",
                "Data Analyst / Quality Engineer"
            )

    columns = [
        "Rule_ID",
        "Company_ID",
        "Company",
        "Department",
        "Process_ID",
        "Process",
        "Investigation_Rank",
        "PPS",
        "Final_Process_Priority",
        "Category",
        "Recommendation_Priority",
        "Finding",
        "Evidence",
        "Recommended_Action",
        "Suggested_Responsible",
        "Decision_Status"
    ]

    recommendations_df = pd.DataFrame(
        recommendations,
        columns=columns
    )

    recommendations_df["Priority_Order"] = (
        recommendations_df["Recommendation_Priority"]
        .map(DSS_PRIORITY_ORDER)
    )

    recommendations_df = (
        recommendations_df.sort_values(
            [
                "Priority_Order",
                "Investigation_Rank",
                "Process_ID",
                "Rule_ID"
            ],
            ascending=True,
            na_position="last"
        )
        .reset_index(drop=True)
    )

    recommendations_df.insert(
        0,
        "Recommendation_ID",
        [
            f"REC-{i:04d}"
            for i in range(1, len(recommendations_df) + 1)
        ]
    )

    display_columns = [
        "Recommendation_ID",
        "Rule_ID",
        "Company",
        "Process",
        "Recommendation_Priority",
        "Finding",
        "Evidence"
    ]

    print("\n" + "=" * 75)
    print("QDIS - AUTOMATED PROCESS RECOMMENDATIONS")
    print("=" * 75)

    print(
        recommendations_df[display_columns]
        .head(20)
        .to_string(index=False)
    )

    print(
        "\nTotal recommendations:",
        len(recommendations_df)
    )

    print(
        "Processes with recommendations:",
        recommendations_df["Process_ID"].nunique()
    )

    print(
        "\nAll recommendations require human review."
    )

    return recommendations_df

# ==========================================
# Decision Support Global Overview
# ==========================================

def decision_support_overview(
    recommendations_df,
    process_ranking_df
):

    df = recommendations_df

    total_processes = len(process_ranking_df)

    affected_processes = df["Process_ID"].nunique()

    critical_processes = df.loc[
        df["Recommendation_Priority"].eq("Critical"),
        "Process_ID"
    ].nunique()

    summary = pd.DataFrame({

        "Metric": [
            "Total evaluated processes",
            "Total recommendations",
            "Processes with recommendations",
            "Processes without recommendations",
            "Recommendation coverage (%)",
            "Critical recommendations",
            "High recommendations",
            "Medium recommendations",
            "Low recommendations",
            "Processes with critical recommendations",
            "Activated decision rules",
            "Average recommendations per process",
            "Recommendations pending human review"
        ],

        "Value": [
            total_processes,
            len(df),
            affected_processes,
            total_processes - affected_processes,

            100 * affected_processes / total_processes
            if total_processes > 0 else np.nan,

            df["Recommendation_Priority"].eq("Critical").sum(),
            df["Recommendation_Priority"].eq("High").sum(),
            df["Recommendation_Priority"].eq("Medium").sum(),
            df["Recommendation_Priority"].eq("Low").sum(),

            critical_processes,
            df["Rule_ID"].nunique(),

            len(df) / total_processes
            if total_processes > 0 else np.nan,

            df["Decision_Status"].eq(
                "Pending Human Review"
            ).sum()
        ]

    })

    print("\n" + "=" * 75)
    print("QDIS - DECISION SUPPORT GLOBAL OVERVIEW")
    print("=" * 75)

    print(summary.round(2).to_string(index=False))

    print("\nRecommendations by category:")

    print(
        df["Category"]
        .value_counts()
        .to_string()
    )

    print(
        "\nRecommendations support human decisions "
        "and do not constitute verified corrective actions."
    )

    return summary

# ==========================================
# Decision Rule Performance
# ==========================================

def decision_rule_analysis(
    recommendations_df,
    process_ranking_df
):

    rule_catalog = pd.DataFrame([
        ("DSS-001", "Pending critical NC", "Critical"),
        ("DSS-002", "High-priority overdue CAPA", "Critical"),
        ("DSS-003", "Critical FMEA risk", "Critical"),
        ("DSS-004", "Maximum FMEA severity", "Critical"),
        ("DSS-005", "Statistical instability", "High"),
        ("DSS-006", "Elevated OOS rate", "High"),
        ("DSS-007", "Pending NC backlog", "Medium"),
        ("DSS-008", "Overdue CAPA backlog", "High"),
        ("DSS-009", "Elevated normalized COPQ", "High"),
        ("DSS-010", "Incomplete evaluation", "High")
    ], columns=[
        "Rule_ID",
        "Rule_Description",
        "Priority"
    ])

    activated = (
        recommendations_df.groupby("Rule_ID")
        .agg(
            Activations=("Recommendation_ID", "count"),
            Affected_Processes=("Process_ID", "nunique"),
            Affected_Companies=("Company_ID", "nunique")
        )
        .reset_index()
    )

    summary = rule_catalog.merge(
        activated,
        on="Rule_ID",
        how="left",
        validate="one_to_one"
    )

    count_columns = [
        "Activations",
        "Affected_Processes",
        "Affected_Companies"
    ]

    summary[count_columns] = (
        summary[count_columns].fillna(0).astype(int)
    )

    total_processes = len(process_ranking_df)

    summary["Activation_Rate"] = (
        100 * summary["Affected_Processes"] / total_processes
        if total_processes > 0 else np.nan
    )

    summary["Rule_Status"] = np.where(
        summary["Activations"].gt(0),
        "Activated",
        "Not Activated"
    )

    print("\n" + "=" * 75)
    print("QDIS - DECISION RULE PERFORMANCE")
    print("=" * 75)

    print(summary.round(2).to_string(index=False))

    return summary

# ==========================================
# Company Decision Support Analysis
# ==========================================

def decision_support_company_analysis(
    recommendations_df,
    process_ranking_df
):

    df = recommendations_df.copy()

    df["is_critical"] = (
        df["Recommendation_Priority"].eq("Critical")
    )

    df["is_high"] = (
        df["Recommendation_Priority"].eq("High")
    )

    df["is_medium"] = (
        df["Recommendation_Priority"].eq("Medium")
    )

    df["is_low"] = (
        df["Recommendation_Priority"].eq("Low")
    )

    companies = (
        process_ranking_df.groupby([
            "company_id", "company_name", "industry"
        ])
        .agg(
            Total_Processes=("process_id", "count"),
            Average_PPS=("PPS", "mean"),
            Maximum_PPS=("PPS", "max")
        )
        .reset_index()
    )

    recommendations = (
        df.groupby("Company_ID")
        .agg(
            Total_Recommendations=(
                "Recommendation_ID", "count"
            ),
            Affected_Processes=("Process_ID", "nunique"),
            Critical_Recommendations=("is_critical", "sum"),
            High_Recommendations=("is_high", "sum"),
            Medium_Recommendations=("is_medium", "sum"),
            Low_Recommendations=("is_low", "sum"),
            Activated_Rules=("Rule_ID", "nunique")
        )
        .reset_index()
        .rename(columns={"Company_ID": "company_id"})
    )

    critical_processes = (
        df.loc[df["is_critical"]]
        .groupby("Company_ID")
        .agg(
            Critical_Processes=("Process_ID", "nunique")
        )
        .reset_index()
        .rename(columns={"Company_ID": "company_id"})
    )

    summary = companies.merge(
        recommendations,
        on="company_id",
        how="left",
        validate="one_to_one"
    )

    summary = summary.merge(
        critical_processes,
        on="company_id",
        how="left",
        validate="one_to_one"
    )

    count_columns = [
        "Total_Recommendations",
        "Affected_Processes",
        "Critical_Recommendations",
        "High_Recommendations",
        "Medium_Recommendations",
        "Low_Recommendations",
        "Activated_Rules",
        "Critical_Processes"
    ]

    summary[count_columns] = (
        summary[count_columns].fillna(0).astype(int)
    )

    summary["Recommendations_per_Process"] = (
        summary["Total_Recommendations"] /
        summary["Total_Processes"].replace(0, np.nan)
    )

    summary["Critical_Process_Rate"] = (
        100 * summary["Critical_Processes"] /
        summary["Total_Processes"].replace(0, np.nan)
    )

    summary["Recommendation_Coverage"] = (
        100 * summary["Affected_Processes"] /
        summary["Total_Processes"].replace(0, np.nan)
    )

    summary = summary.sort_values(
        [
            "Critical_Processes",
            "Critical_Recommendations",
            "Total_Recommendations"
        ],
        ascending=False
    ).reset_index(drop=True)

    print("\n" + "=" * 75)
    print("QDIS - COMPANY DECISION SUPPORT ANALYSIS")
    print("=" * 75)

    print(summary.round(2).to_string(index=False))

    return summary

# ==========================================
# Integrated Decision Support Action Plan
# ==========================================

def generate_integrated_action_plan(
    recommendations_df,
    planning_date=None
):

    if planning_date is None:
        planning_date = REFERENCE_DATE

    planning_date = pd.Timestamp(planning_date)

    df = recommendations_df.copy()

    action_packages = []

    for (process_id, category), group in df.groupby(
        ["Process_ID", "Category"],
        sort=False,
        dropna=False
    ):

        group = group.sort_values([
            "Priority_Order",
            "Rule_ID"
        ])

        first = group.iloc[0]

        priority = first["Recommendation_Priority"]

        target_days = DSS_REVIEW_TARGET_DAYS[priority]

        review_due_date = (
            planning_date +
            pd.Timedelta(days=target_days)
        )

        def combine_unique(column):

            return " | ".join(
                group[column]
                .dropna()
                .astype(str)
                .unique()
            )

        action_packages.append({

            "Company_ID": first["Company_ID"],
            "Company": first["Company"],
            "Department": first["Department"],
            "Process_ID": process_id,
            "Process": first["Process"],

            "Investigation_Rank":
                first["Investigation_Rank"],

            "PPS": first["PPS"],

            "Final_Process_Priority":
                first["Final_Process_Priority"],

            "Action_Category": category,
            "Action_Priority": priority,

            "Recommendation_Count": len(group),

            "Critical_Recommendation_Count": int(
                group["Recommendation_Priority"]
                .eq("Critical").sum()
            ),

            "Source_Recommendation_IDs":
                combine_unique("Recommendation_ID"),

            "Source_Rules":
                combine_unique("Rule_ID"),

            "Consolidated_Findings":
                combine_unique("Finding"),

            "Supporting_Evidence":
                combine_unique("Evidence"),

            "Proposed_Actions":
                combine_unique("Recommended_Action"),

            "Suggested_Responsible":
                first["Suggested_Responsible"],

            "Contributing_Roles":
                combine_unique("Suggested_Responsible"),

            "Planning_Date": planning_date.date(),

            "Review_Target_Days": target_days,

            "Proposed_Review_Date":
                review_due_date.date(),

            "Approval_Status": "Pending Approval",

            "Execution_Status": "Not Started"

        })

    action_plan_df = pd.DataFrame(action_packages)

    if action_plan_df.empty:
        print("\nNo action packages generated.")
        return action_plan_df

    action_plan_df["Priority_Order"] = (
        action_plan_df["Action_Priority"]
        .map(DSS_PRIORITY_ORDER)
    )

    action_plan_df = action_plan_df.sort_values(
        [
            "Priority_Order",
            "Investigation_Rank",
            "Critical_Recommendation_Count",
            "Process_ID",
            "Action_Category"
        ],
        ascending=[True, True, False, True, True],
        na_position="last"
    ).reset_index(drop=True)

    action_plan_df.insert(
        0,
        "Action_ID",
        [
            f"ACT-{i:04d}"
            for i in range(1, len(action_plan_df) + 1)
        ]
    )

    display_columns = [
        "Action_ID",
        "Company",
        "Process",
        "Action_Category",
        "Action_Priority",
        "Recommendation_Count",
        "Review_Target_Days",
        "Proposed_Review_Date",
        "Suggested_Responsible"
    ]

    print("\n" + "=" * 75)
    print("QDIS - INTEGRATED ACTION PLAN")
    print("=" * 75)

    print(
        action_plan_df[display_columns]
        .head(20)
        .to_string(index=False)
    )

    print("\nTotal action packages:", len(action_plan_df))

    print(
        "Consolidated recommendations:",
        action_plan_df["Recommendation_Count"].sum()
    )

    return action_plan_df

# ==========================================
# Integrated Action Plan Validation
# ==========================================

def validate_integrated_action_plan(
    recommendations_df,
    action_plan_df
):

    original_ids = (
        recommendations_df["Recommendation_ID"]
        .astype(str)
        .tolist()
    )

    if action_plan_df.empty:
        consolidated_ids = []
    else:
        consolidated_ids = [
            recommendation_id.strip()

            for source_ids in
            action_plan_df["Source_Recommendation_IDs"]

            for recommendation_id in source_ids.split("|")
        ]

    missing_ids = (
        set(original_ids) - set(consolidated_ids)
    )

    unexpected_ids = (
        set(consolidated_ids) - set(original_ids)
    )

    duplicated_ids = (
        len(consolidated_ids) -
        len(set(consolidated_ids))
    )

    total_consolidated = (
        action_plan_df["Recommendation_Count"].sum()
        if not action_plan_df.empty else 0
    )

    checks = [
        (
            "Consolidated recommendation count",
            total_consolidated,
            len(recommendations_df)
        ),
        (
            "Unique consolidated IDs",
            len(set(consolidated_ids)),
            len(original_ids)
        ),
        (
            "Missing recommendations",
            len(missing_ids),
            0
        ),
        (
            "Unexpected recommendations",
            len(unexpected_ids),
            0
        ),
        (
            "Duplicated recommendations",
            duplicated_ids,
            0
        )
    ]

    validation_df = pd.DataFrame([
        {
            "Validation": metric,
            "Actual": actual,
            "Expected": expected,
            "Result": "PASS" if actual == expected else "FAIL"
        }
        for metric, actual, expected in checks
    ])

    print("\n" + "=" * 75)
    print("QDIS - ACTION PLAN VALIDATION")
    print("=" * 75)

    print(validation_df.to_string(index=False))

    if validation_df["Result"].eq("FAIL").any():
        raise ValueError("Action plan validation failed.")

    print("\nValidation status: SUCCESS")

    return validation_df

# ==========================================
# Integrated Action Plan Overview
# ==========================================

def action_plan_overview(
    recommendations_df,
    action_plan_df
):

    total_recommendations = len(recommendations_df)

    total_packages = len(action_plan_df)

    reduction = (
        100 * (1 - total_packages / total_recommendations)
        if total_recommendations > 0 else np.nan
    )

    summary = pd.DataFrame({

        "Metric": [
            "Original recommendations",
            "Integrated action packages",
            "Reduction in separate work items",
            "Consolidation rate (%)",
            "Average recommendations per package",
            "Critical action packages",
            "High action packages",
            "Medium action packages",
            "Low action packages",
            "Affected processes",
            "Affected companies",
            "Packages pending approval"
        ],

        "Value": [
            total_recommendations,
            total_packages,
            total_recommendations - total_packages,
            reduction,

            total_recommendations / total_packages
            if total_packages > 0 else np.nan,

            action_plan_df["Action_Priority"].eq("Critical").sum(),
            action_plan_df["Action_Priority"].eq("High").sum(),
            action_plan_df["Action_Priority"].eq("Medium").sum(),
            action_plan_df["Action_Priority"].eq("Low").sum(),

            action_plan_df["Process_ID"].nunique(),
            action_plan_df["Company_ID"].nunique(),

            action_plan_df["Approval_Status"]
            .eq("Pending Approval").sum()
        ]
    })

    print("\n" + "=" * 75)
    print("QDIS - INTEGRATED ACTION PLAN OVERVIEW")
    print("=" * 75)

    print(summary.round(2).to_string(index=False))

    print("\nAction packages by category:")

    print(
        action_plan_df["Action_Category"]
        .value_counts()
        .to_string()
    )

    print(
        "\nProposed action packages require "
        "human approval and effectiveness verification."
    )

    return summary

# ==========================================
# Decision Support Visualization
# ==========================================

def plot_dss_analysis(
    recommendations_df,
    dss_rule_df,
    dss_company_df,
    action_plan_df
):

    charts_dir = QUALITY_DIR / "charts" / "dss"
    charts_dir.mkdir(parents=True, exist_ok=True)

    sns.set_theme(style="whitegrid")

    priority_levels = [
        "Critical", "High", "Medium", "Low"
    ]

    priority_colors = {
        "Critical": "#B91C1C",
        "High": "#EA580C",
        "Medium": "#D4A72C",
        "Low": "#33966B"
    }

    def save_chart(fig, filename):
        fig.tight_layout()
        fig.savefig(
            charts_dir / filename,
            dpi=300,
            bbox_inches="tight"
        )
        plt.close(fig)

    # ======================================
    # Generic Priority Distribution
    # ======================================

    def priority_chart(df, column, title, filename):

        counts = (
            df[column]
            .value_counts()
            .reindex(priority_levels, fill_value=0)
        )

        fig, ax = plt.subplots(figsize=(11, 6))

        bars = ax.bar(
            counts.index,
            counts.values,
            color=[
                priority_colors[level]
                for level in counts.index
            ]
        )

        ax.bar_label(bars, padding=5)
        ax.margins(y=0.15)

        ax.set_title(
            title,
            fontsize=16,
            fontweight="bold"
        )

        ax.set_ylabel("Number of Items")
        ax.set_xlabel("Priority")

        save_chart(fig, filename)

    # ======================================
    # Chart 1 - Recommendation Priorities
    # ======================================

    priority_chart(
        recommendations_df,
        "Recommendation_Priority",
        "Decision Support Recommendation Priorities",
        "dss_recommendation_priorities.png"
    )

    # ======================================
    # Chart 2 - Decision Rule Activations
    # ======================================

    rules = dss_rule_df.copy()

    rules["Label"] = (
        rules["Rule_ID"] + " | " +
        rules["Rule_Description"]
    )

    rules = rules.sort_values("Activations")

    fig, ax = plt.subplots(figsize=(13, 8))

    bars = ax.barh(
        rules["Label"],
        rules["Activations"],
        color=rules["Priority"].map(priority_colors)
    )

    ax.bar_label(bars, padding=5)
    ax.margins(x=0.15)

    ax.set_title(
        "Decision Support Rule Activations",
        fontsize=16,
        fontweight="bold"
    )

    ax.set_xlabel("Number of Activations")

    save_chart(fig, "dss_rule_activations.png")

    # ======================================
    # Chart 3 - Company Recommendation Analysis
    # ======================================

    companies = dss_company_df.copy()

    company_columns = {
        "Critical": "Critical_Recommendations",
        "High": "High_Recommendations",
        "Medium": "Medium_Recommendations",
        "Low": "Low_Recommendations"
    }

    fig, ax = plt.subplots(figsize=(13, 7))

    bottom = np.zeros(len(companies))

    for priority, column in company_columns.items():

        values = companies[column].to_numpy()

        bars = ax.bar(
            companies["company_name"],
            values,
            bottom=bottom,
            color=priority_colors[priority],
            label=priority
        )

        ax.bar_label(
            bars,
            labels=[
                str(int(v)) if v > 0 else ""
                for v in values
            ],
            label_type="center",
            color="white",
            fontweight="bold"
        )

        bottom += values

    ax.set_title(
        "Decision Support Recommendations by Company",
        fontsize=16,
        fontweight="bold"
    )

    ax.set_ylabel("Number of Recommendations")
    ax.legend()

    plt.setp(
        ax.get_xticklabels(),
        rotation=25,
        ha="right"
    )

    save_chart(fig, "dss_company_analysis.png")

    # ======================================
    # Chart 4 - Action Consolidation
    # ======================================

    original = recommendations_df["Category"].value_counts()

    consolidated = (
        action_plan_df["Action_Category"]
        .value_counts()
    )

    comparison = pd.concat(
        [
            original.rename("Recommendations"),
            consolidated.rename("Action Packages")
        ],
        axis=1
    ).fillna(0)

    comparison = comparison.sort_values(
        "Recommendations"
    )

    fig, ax = plt.subplots(figsize=(13, 8))

    comparison.plot(
        kind="barh",
        color=["#94A3B8", "#648BBB"],
        ax=ax
    )

    for container in ax.containers:
        ax.bar_label(
            container,
            fmt="%.0f",
            padding=4
        )

    ax.margins(x=0.15)

    ax.set_title(
        "Recommendation and Action Package Consolidation",
        fontsize=16,
        fontweight="bold"
    )

    ax.set_xlabel("Number of Items")
    ax.set_ylabel("")
    ax.legend()

    save_chart(fig, "dss_action_consolidation.png")

    # ======================================
    # Chart 5 - Action Package Priorities
    # ======================================

    priority_chart(
        action_plan_df,
        "Action_Priority",
        "Integrated Action Package Priorities",
        "dss_action_priorities.png"
    )

    # ======================================
    # Chart 6 - Suggested Responsible Workload
    # ======================================

    workload = pd.crosstab(
        action_plan_df["Suggested_Responsible"],
        action_plan_df["Action_Priority"]
    ).reindex(
        columns=priority_levels,
        fill_value=0
    )

    workload = workload.loc[
        workload.sum(axis=1).sort_values().index
    ]

    fig, ax = plt.subplots(figsize=(14, 8))

    workload.plot(
        kind="barh",
        stacked=True,
        color=[
            priority_colors[level]
            for level in priority_levels
        ],
        ax=ax
    )

    for container in ax.containers:

        ax.bar_label(
            container,
            labels=[
                str(int(v)) if v > 0 else ""
                for v in container.datavalues
            ],
            label_type="center",
            color="white",
            fontsize=9
        )

    ax.set_title(
        "Action Packages by Suggested Responsible Role",
        fontsize=16,
        fontweight="bold"
    )

    ax.set_xlabel("Number of Action Packages")
    ax.set_ylabel("")
    ax.legend(title="Priority")

    save_chart(fig, "dss_responsible_workload.png")

    # ======================================
    # Execution Summary
    # ======================================

    print("\n" + "=" * 75)
    print("QDIS - DECISION SUPPORT CHARTS")
    print("=" * 75)

    print("\nCharts generated: 6")

    print("\nOutput directory:")
    print(charts_dir)

    return charts_dir

# ==========================================
# Main Program
# ==========================================

def main():

    data = load_data()

    nc_data = prepare_nc_data(data)

    overview_df = non_conformity_overview(
        nc_data
    )

    severity_df = nc_severity_analysis(
        nc_data
    )

    company_df = nc_company_analysis(
        nc_data
    )

    aging_df = nc_aging_analysis(
        nc_data
    )

    priority_df = nc_priority_analysis(
        nc_data,
        top_n=10
    )

    plot_nc_analysis(

        severity_df,
        company_df,
        aging_df,
        priority_df

    )

    # Root Cause Analysis

    root_cause_df = root_cause_analysis(
        nc_data
    )

    frequency_matrix, cost_matrix = (

        root_cause_company_analysis(
            nc_data
        )

    )

    # Frequency Pareto

    frequency_pareto = (

        root_cause_pareto_analysis(

            root_cause_df,

            metric="Total_NCs",

            threshold=80

        )

    )

    # Economic Pareto

    cost_pareto = (

        root_cause_pareto_analysis(

            root_cause_df,

            metric="Total_COPQ",

            threshold=80

        )

    )

    # Pareto Charts

    plot_root_cause_pareto(

        frequency_pareto,

        metric="Total_NCs",

        threshold=80

    )

    plot_root_cause_pareto(

        cost_pareto,

        metric="Total_COPQ",

        threshold=80

    )

    # Heatmaps

    plot_root_cause_heatmaps(

        frequency_matrix,

        cost_matrix

    )

    # ======================================
    # CAPA Performance Analysis
    # ======================================

    capa_data = prepare_capa_data(
        data,
        nc_data
    )

    capa_overview_df = capa_global_overview(
        capa_data
    )


    # CAPA Performance by Company

    capa_company_df = capa_group_performance(

        capa_data,

        group_columns=[
            "company_name",
            "industry"
        ],

        title="QDIS - CAPA COMPANY PERFORMANCE"

    )

    # CAPA Performance by Action Type

    capa_type_df = capa_group_performance(

        capa_data,

        group_columns=[
            "action_type"
        ],

        title="QDIS - CAPA ACTION TYPE PERFORMANCE"

    )

    # CAPA Performance by Responsible

    capa_responsible_df = capa_group_performance(

        capa_data,

        group_columns=[
            "responsible"
        ],

        title="QDIS - CAPA RESPONSIBLE PERFORMANCE"

    )

    # Overdue CAPA Priorities

    capa_priority_df = capa_priority_analysis(

        capa_data,

        top_n=15

    )

    # NC-CAPA Business Consistency

    consistency_df, consistency_details = (

        nc_capa_consistency_analysis(

            nc_data,

            capa_data

        )

    )

    # CAPA Effectiveness

    effectiveness_df = (

        capa_effectiveness_assessment(

            capa_data

        )

    )
    # CAPA Performance Charts

    plot_capa_analysis(

        capa_data,

        capa_company_df,

        capa_type_df,

        capa_responsible_df,

        capa_priority_df,

        consistency_df

    )
    # ======================================
    # FMEA & Risk Management
    # ======================================

    risk_data = prepare_risk_data(
        data
    )

    fmea_overview_df = fmea_global_overview(
        risk_data
    )
    # Company FMEA Performance

    fmea_company_df = fmea_company_analysis(
        risk_data
    )

    # Severity-Occurrence Matrix

    frequency_risk_matrix, so_matrix = (
        fmea_risk_matrix(risk_data)
    )

    # FMEA Investigation Priorities

    fmea_priority_df = fmea_priority_analysis(
        risk_data,
        top_n=15
    )

    # FMEA Visualization

    plot_fmea_analysis(
        risk_data,
        fmea_company_df,
        frequency_risk_matrix,
        so_matrix,
        fmea_priority_df
    )


    # ======================================
    # COPQ Economic Analysis
    # ======================================

    copq_overview_df = copq_economic_overview(
        nc_data, data
    )

    copq_company_df = copq_group_analysis(
        nc_data,
        data,
        group_columns=[
            "company_id",
            "company_name",
            "industry"
        ],
        title="QDIS - COPQ BY COMPANY"
    )

    copq_department_df = copq_group_analysis(
        nc_data,
        data,
        group_columns=[
            "company_id",
            "company_name",
            "department_id",
            "department_name"
        ],
        title="QDIS - COPQ BY DEPARTMENT"
    )

    copq_process_df = copq_group_analysis(
        nc_data,
        data,
        group_columns=[
            "company_id",
            "company_name",
            "department_id",
            "department_name",
            "process_id",
            "process_name"
        ],
        title="QDIS - COPQ BY PROCESS"
    )

    copq_monthly_df = copq_monthly_analysis(
        nc_data, data
    )

    # COPQ Savings Simulation

    copq_simulation_df = copq_savings_simulation(
        nc_data,
        investment=5000
    )

    # COPQ Economic Charts

    plot_copq_analysis(
        nc_data,
        copq_company_df,
        copq_department_df,
        copq_process_df,
        copq_monthly_df,
        copq_simulation_df
    )
    # ======================================
    # Integrated Quality Score
    # ======================================

    statistical_df = load_statistical_results(
        data
    )

    integrated_statistical_df = (
        integrated_statistical_performance(
            statistical_df
        )
    )

    # ======================================
    # Integrated Quality Score Engine
    # ======================================

    integrated_quality_data = (
        prepare_integrated_quality_data(
            integrated_statistical_df,
            nc_data,
            capa_data,
            risk_data,
            copq_company_df
        )
    )

    quality_scores = (
        calculate_integrated_quality_score(
            integrated_quality_data
        )
    )

    company_quality_ranking = (
        integrated_company_ranking(
            quality_scores
        )
    )

    global_quality_scores, iqs_dimensions = (
        global_integrated_quality_score(
            integrated_quality_data
        )
    )

    # ======================================
    # IQS Sensitivity Analysis
    # ======================================

    sensitivity_df, score_matrix, ranking_matrix = (
        iqs_sensitivity_analysis(
            integrated_quality_data
        )
    )

    iqs_robustness_df = iqs_robustness_analysis(
        sensitivity_df
    )

    # ======================================
    # IQS Visualization
    # ======================================

    plot_iqs_analysis(
        company_quality_ranking,
        iqs_dimensions,
        score_matrix,
        ranking_matrix
    )
    # ======================================
    # Risk-Based Process Prioritization
    # ======================================

    process_priority_data = (
        prepare_process_priority_data(
            data,
            statistical_df,
            nc_data,
            capa_data,
            risk_data,
            copq_process_df
        )
    )

    process_validation_df = (
        validate_process_priority_data(
            process_priority_data,
            data
        )
    )

    # ======================================
    # Process Priority Score Engine
    # ======================================

    process_scores = calculate_process_priority_score(
        process_priority_data
    )

    # Critical risk escalation

    process_scores = apply_process_escalation(
        process_scores
    )

    # Integrated process ranking

    process_ranking_df = process_priority_ranking(
        process_scores
    )

    # Global process priority overview

    pps_overview_df = global_process_priority_overview(
        process_ranking_df
    )
    # Process Priority Visualization

    plot_pps_analysis(
        process_ranking_df,
        top_n=15
    )
    # ======================================
    # Automated Decision Support
    # ======================================

    recommendations_df = (
        generate_process_recommendations(
            process_ranking_df
        )
    )

    dss_overview_df = decision_support_overview(
        recommendations_df,
        process_ranking_df
    )

    # ======================================
    # Decision Support Extended Analysis
    # ======================================

    dss_rule_df = decision_rule_analysis(
        recommendations_df,
        process_ranking_df
    )

    dss_company_df = decision_support_company_analysis(
        recommendations_df,
        process_ranking_df
    )

    # Integrated Action Plan

    action_plan_df = generate_integrated_action_plan(
        recommendations_df
    )

    action_validation_df = validate_integrated_action_plan(
        recommendations_df,
        action_plan_df
    )

    action_overview_df = action_plan_overview(
        recommendations_df,
        action_plan_df
    )
    # ======================================
    # Decision Support Visualization
    # ======================================

    plot_dss_analysis(
        recommendations_df,
        dss_rule_df,
        dss_company_df,
        action_plan_df
    )

    # ======================================
    # Advanced Quality Management Export
    # ======================================

    export_tables = {

        # Non-Conformity Management

        "nc_overview": overview_df,
        "nc_severity": severity_df,
        "nc_company": company_df,
        "nc_aging": aging_df,
        "nc_priorities": priority_df,

        # Root Cause Analysis

        "root_cause_analysis": root_cause_df,
        "root_cause_frequency_pareto": frequency_pareto,
        "root_cause_cost_pareto": cost_pareto,

        # CAPA Management

        "capa_overview": capa_overview_df,
        "capa_company": capa_company_df,
        "capa_action_type": capa_type_df,
        "capa_responsible": capa_responsible_df,
        "capa_priorities": capa_priority_df,
        "nc_capa_consistency": consistency_df,
        "capa_effectiveness": effectiveness_df,

        # FMEA & Risk Management

        "fmea_overview": fmea_overview_df,
        "fmea_company": fmea_company_df,
        "fmea_priorities": fmea_priority_df,

        # Cost of Poor Quality

        "copq_overview": copq_overview_df,
        "copq_company": copq_company_df,
        "copq_department": copq_department_df,
        "copq_process": copq_process_df,
        "copq_monthly": copq_monthly_df,
        "copq_simulation": copq_simulation_df,

        # Integrated Quality Score

        "integrated_statistical_performance":
            integrated_statistical_df,

        "integrated_quality_data":
            integrated_quality_data,

        "iqs_company_ranking":
            company_quality_ranking,

        "iqs_global_scores":
            global_quality_scores,

        "iqs_dimensions":
            iqs_dimensions,

        "iqs_sensitivity":
            sensitivity_df,

        "iqs_robustness":
            iqs_robustness_df,

        # Process Priority Score

        "process_priority_data":
            process_priority_data,

        "process_data_validation":
            process_validation_df,

        "process_priority_ranking":
            process_ranking_df,

        "pps_overview":
            pps_overview_df,

        # Automated Decision Support

        "dss_recommendations":
            recommendations_df,

        "dss_overview":
            dss_overview_df,

        "dss_rule_analysis":
            dss_rule_df,

        "dss_company_analysis":
            dss_company_df,

        "integrated_action_plan":
            action_plan_df,

        "action_plan_validation":
            action_validation_df,

        "action_plan_overview":
            action_overview_df

    }

    export_manifest_df = export_advanced_quality_data(
        export_tables,
        reference_date=REFERENCE_DATE
    )

    export_validation_df = (
        validate_advanced_quality_exports(
            export_manifest_df
        )
    )

if __name__ == "__main__":
    main()
