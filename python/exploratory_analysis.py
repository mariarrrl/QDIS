
# ==========================================
# QDIS - Exploratory Data Analysis
# ==========================================

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

from pathlib import Path
from data_quality import load_data
BASE_DIR = Path(__file__).resolve().parent.parent

EDA_DIR = BASE_DIR / "reports" / "eda"

EDA_DIR.mkdir(parents=True, exist_ok=True)

# ==========================================
# Descriptive statistics
# ==========================================

def descriptive_statistics(data):

    print("\n" + "=" * 75)
    print("QDIS - DESCRIPTIVE STATISTICS")
    print("=" * 75)

    measurements = data["measurements"]

    kpis = data["kpis"]

    processes = data["processes"]

    departments = data["departments"]

    companies = data["companies"]

    # Combine database tables

    analysis_df = measurements.merge(
        kpis,
        on="kpi_id",
        how="inner",
        validate="many_to_one"
    )

    analysis_df = analysis_df.merge(
        processes[
            [
                "process_id",
                "department_id",
                "process_name"
            ]
        ],
        on="process_id",
        how="inner",
        validate="many_to_one"
    )

    analysis_df = analysis_df.merge(
        departments,
        on="department_id",
        how="inner",
        validate="many_to_one"
    )

    analysis_df = analysis_df.merge(
        companies[
            [
                "company_id",
                "company_name",
                "industry"
            ]
        ],
        on="company_id",
        how="inner",
        validate="many_to_one"
    )

    # Calculate descriptive statistics

    statistics_df = analysis_df.groupby(

        [
            "company_name",
            "department_name",
            "process_name",
            "kpi_id",
            "kpi_name",
            "unit"
        ],

        dropna=False

    )["measured_value"].agg(

        count="count",

        mean="mean",

        median="median",

        std="std",

        variance="var",

        minimum="min",

        q1=lambda x: x.quantile(0.25),

        q3=lambda x: x.quantile(0.75),

        maximum="max",

        skewness="skew",

        kurtosis=lambda x: x.kurt()

    ).reset_index()

    # Additional statistical indicators

    statistics_df["range"] = (
        statistics_df["maximum"]
        - statistics_df["minimum"]
    )

    statistics_df["iqr"] = (
        statistics_df["q3"]
        - statistics_df["q1"]
    )

    statistics_df["cv_percentage"] = (
        100
        * statistics_df["std"]
        / statistics_df["mean"].replace(0, np.nan)
    )

    # Display results

    display_columns = [

        "company_name",

        "process_name",

        "kpi_name",

        "count",

        "mean",

        "median",

        "std",

        "minimum",

        "maximum",

        "iqr",

        "cv_percentage"

    ]

    print(

        statistics_df[
            display_columns
        ].round(3).head(15).to_string(index=False)

    )

    print(
        "\nTotal measurements analyzed:",
        len(analysis_df)
    )

    print(
        "Total KPIs analyzed:",
        len(statistics_df)
    )

    print(
        "Total statistical columns:",
        len(statistics_df.columns)
    )

    return statistics_df, analysis_df

# ==========================================
# Distribution analysis
# ==========================================

def distribution_analysis(analysis_df, kpi_id):

    kpi_data = analysis_df[
        analysis_df["kpi_id"].eq(kpi_id)
    ].copy()

    if kpi_data.empty:

        print("KPI not found.")

        return

    values = kpi_data["measured_value"].dropna()

    if values.empty:

        print("No measurements available.")

        return

    company = kpi_data["company_name"].iloc[0]

    process = kpi_data["process_name"].iloc[0]

    kpi_name = kpi_data["kpi_name"].iloc[0]

    unit = kpi_data["unit"].iloc[0]

    target = kpi_data["target_value"].iloc[0]

    lsl = kpi_data["lower_spec_limit"].iloc[0]

    usl = kpi_data["upper_spec_limit"].iloc[0]

    mean = values.mean()

    median = values.median()

    # Configure chart style

    sns.set_theme(style="whitegrid")

    fig, ax = plt.subplots(figsize=(12, 7))

    # Histogram and KDE

    sns.histplot(

        values,

        bins=15,

        kde=values.nunique() > 1,

        color="steelblue",

        edgecolor="white",

        ax=ax

    )

    # Mean

    ax.axvline(

        mean,

        color="blue",

        linestyle="--",

        linewidth=2,

        label=f"Mean: {mean:.2f}"

    )

    # Median

    ax.axvline(

        median,

        color="purple",

        linestyle=":",

        linewidth=2,

        label=f"Median: {median:.2f}"

    )

    # Target

    if pd.notna(target):

        ax.axvline(

            target,

            color="green",

            linewidth=2,

            label=f"Target: {target:.2f}"

        )

    # Lower specification limit

    if pd.notna(lsl):

        ax.axvline(

            lsl,

            color="red",

            linestyle="--",

            linewidth=2,

            label=f"LSL: {lsl:.2f}"

        )

    # Upper specification limit

    if pd.notna(usl):

        ax.axvline(

            usl,

            color="darkred",

            linestyle="--",

            linewidth=2,

            label=f"USL: {usl:.2f}"

        )

    # Chart information

    ax.set_title(

        f"{company} | {process}\n"

        f"{kpi_name} - Distribution Analysis",

        fontsize=15,

        fontweight="bold"

    )

    ax.set_xlabel(
        f"Measured value ({unit})"
    )

    ax.set_ylabel("Frequency")

    ax.legend()

    fig.tight_layout()

    # Save chart

    output_path = (
        EDA_DIR / f"kpi_{kpi_id}_distribution.png"
    )

    fig.savefig(

        output_path,

        dpi=300,

        bbox_inches="tight"

    )

    print("\nDistribution analysis completed.")

    print("Company:", company)

    print("Process:", process)

    print("KPI:", kpi_name)

    print("Measurements:", len(values))

    print("Chart saved to:", output_path)

    plt.show()

    plt.close(fig)


# ==========================================
# Boxplot and outlier analysis
# ==========================================

def outlier_analysis(analysis_df, kpi_id):

    kpi_data = analysis_df[
        analysis_df["kpi_id"].eq(kpi_id)
    ].copy()

    if kpi_data.empty:

        print("KPI not found.")

        return

    values = kpi_data["measured_value"].dropna()

    if values.empty:

        print("No measurements available.")

        return

    company = kpi_data["company_name"].iloc[0]

    process = kpi_data["process_name"].iloc[0]

    kpi_name = kpi_data["kpi_name"].iloc[0]

    unit = kpi_data["unit"].iloc[0]

    target = kpi_data["target_value"].iloc[0]

    lsl = kpi_data["lower_spec_limit"].iloc[0]

    usl = kpi_data["upper_spec_limit"].iloc[0]

    # Calculate quartiles and IQR

    q1 = values.quantile(0.25)

    q3 = values.quantile(0.75)

    iqr = q3 - q1

    lower_fence = q1 - 1.5 * iqr

    upper_fence = q3 + 1.5 * iqr

    # Detect statistical outliers

    outlier_mask = (

        (values < lower_fence)

        | (values > upper_fence)

    )

    outliers = values[outlier_mask]

    # Detect out-of-specification measurements

    oos_mask = pd.Series(
        False,
        index=values.index
    )

    if pd.notna(lsl):

        oos_mask = oos_mask | (values < lsl)

    if pd.notna(usl):

        oos_mask = oos_mask | (values > usl)

    oos_values = values[oos_mask]

    # Classify measurements

    both_mask = outlier_mask & oos_mask

    outlier_only_mask = outlier_mask & ~oos_mask

    oos_only_mask = oos_mask & ~outlier_mask

    normal_mask = ~outlier_mask & ~oos_mask

    # Calculate indicators

    outlier_percentage = (
        len(outliers) / len(values) * 100
    )

    oos_percentage = (
        len(oos_values) / len(values) * 100
    )

    # Print statistical report

    print("\n" + "=" * 65)

    print("QDIS - OUTLIER ANALYSIS")

    print("=" * 65)

    print("Company:", company)

    print("Process:", process)

    print("KPI:", kpi_name)

    print("Total measurements:", len(values))

    print(f"\nQ1: {q1:.3f}")

    print(f"Q3: {q3:.3f}")

    print(f"IQR: {iqr:.3f}")

    print(f"Lower fence: {lower_fence:.3f}")

    print(f"Upper fence: {upper_fence:.3f}")

    print(f"\nStatistical outliers: {len(outliers)}")

    print(f"Outlier rate: {outlier_percentage:.2f}%")

    print(f"OOS measurements: {len(oos_values)}")

    print(f"OOS rate: {oos_percentage:.2f}%")

    print("\nMeasurement classification:")

    print("Neither outlier nor OOS:", normal_mask.sum())

    print("Outlier only:", outlier_only_mask.sum())

    print("OOS only:", oos_only_mask.sum())

    print("Both outlier and OOS:", both_mask.sum())

    # Display detected observations

    flagged_index = values[
        outlier_mask | oos_mask
    ].index

    flagged_df = kpi_data.loc[
        flagged_index,
        [
            "measurement_id",
            "measurement_date",
            "measured_value"
        ]
    ].copy()

    flagged_df["Statistical Outlier"] = (
        outlier_mask.loc[flagged_index]
    )

    flagged_df["Out of Specification"] = (
        oos_mask.loc[flagged_index]
    )

    print("\nFlagged measurements:")

    print(flagged_df.to_string(index=False))

    # Configure chart

    sns.set_theme(style="whitegrid")

    fig, ax = plt.subplots(figsize=(12, 5))

    sns.boxplot(

        x=values,

        color="steelblue",

        whis=1.5,

        width=0.4,

        ax=ax

    )

    # Statistical fences

    ax.axvline(

        lower_fence,

        color="orange",

        linestyle=":",

        linewidth=2,

        label=f"Lower fence: {lower_fence:.2f}"

    )

    ax.axvline(

        upper_fence,

        color="orange",

        linestyle=":",

        linewidth=2,

        label=f"Upper fence: {upper_fence:.2f}"

    )

    # Specification limits

    if pd.notna(lsl):

        ax.axvline(

            lsl,

            color="red",

            linestyle="--",

            linewidth=2,

            label=f"LSL: {lsl:.2f}"

        )

    if pd.notna(usl):

        ax.axvline(

            usl,

            color="darkred",

            linestyle="--",

            linewidth=2,

            label=f"USL: {usl:.2f}"

        )

    # Target

    if pd.notna(target):

        ax.axvline(

            target,

            color="green",

            linewidth=2,

            label=f"Target: {target:.2f}"

        )

    ax.set_title(

        f"{company} | {process}\n"

        f"{kpi_name} - Boxplot & Outlier Analysis",

        fontsize=15,

        fontweight="bold"

    )

    ax.set_xlabel(
        f"Measured value ({unit})"
    )

    ax.legend()

    fig.tight_layout()

    # Save chart

    output_path = (
        EDA_DIR / f"kpi_{kpi_id}_boxplot.png"
    )

    fig.savefig(

        output_path,

        dpi=300,

        bbox_inches="tight"

    )

    print("\nChart saved to:", output_path)

    plt.show()

    plt.close(fig)

    return flagged_df

# ==========================================
# Correlation analysis
# ==========================================

def correlation_analysis(analysis_df, company_id,
                         method="pearson"):

    company_data = analysis_df[
        analysis_df["company_id"].eq(company_id)
    ].copy()

    if company_data.empty:

        print("Company not found.")

        return

    company = company_data["company_name"].iloc[0]

    # Create unique KPI labels

    company_data["kpi_label"] = (
        company_data["kpi_id"].astype(str)
        + " | "
        + company_data["kpi_name"]
    )

    # Reshape measurements by date

    correlation_data = company_data.pivot(

        index="measurement_date",

        columns="kpi_label",

        values="measured_value"

    )

    
    correlation_data = correlation_data.sort_index()

    ordered_columns = sorted(
        correlation_data.columns,
        key=lambda label: int(label.split(" | ")[0])
    )

    correlation_data = correlation_data[ordered_columns]

    # Calculate correlation matrix

    correlation_matrix = correlation_data.corr(
        method=method,
        min_periods=30
    )


    # Extract unique KPI pairs

    upper_mask = np.triu(

        np.ones(
            correlation_matrix.shape,
            dtype=bool
        ),

        k=1

    )

    
    correlation_pairs = (

    correlation_matrix
    .rename_axis(index="KPI 1", columns="KPI 2")
    .where(upper_mask)
    .stack()
    .dropna()
    .reset_index(name="Correlation")

)


    correlation_pairs.columns = [

        "KPI 1",

        "KPI 2",

        "Correlation"

    ]

    correlation_pairs["Absolute Correlation"] = (

        correlation_pairs["Correlation"].abs()

    )

    correlation_pairs = correlation_pairs.sort_values(

        "Absolute Correlation",

        ascending=False

    )

    strong_correlations = correlation_pairs[

        correlation_pairs[
            "Absolute Correlation"
        ] >= 0.70

    ]

    # Print correlation report

    print("\n" + "=" * 75)

    print("QDIS - CORRELATION ANALYSIS")

    print("=" * 75)

    print("Company:", company)

    print("Method:", method.capitalize())

    print("Dates analyzed:", len(correlation_data))

    print("KPIs analyzed:", len(correlation_data.columns))

    print("KPI pairs analyzed:", len(correlation_pairs))

    print(
        "Strong correlations:",
        len(strong_correlations)
    )

    print("\nTop 10 correlations:")

    print(

        correlation_pairs.head(10)
        .round(3)
        .to_string(index=False)

    )

    # Configure heatmap

    sns.set_theme(style="white")

    fig, ax = plt.subplots(figsize=(17, 14))

    sns.heatmap(

        correlation_matrix,

        annot=True,

        fmt=".2f",

        cmap="RdBu_r",

        center=0,

        vmin=-1,

        vmax=1,

        square=True,

        linewidths=0.5,

        annot_kws={"size": 8},

        ax=ax

    )

    ax.set_title(

        f"{company}\n"

        f"{method.capitalize()} Correlation Matrix",

        fontsize=17,

        fontweight="bold"

    )

    ax.set_xlabel("KPI")

    ax.set_ylabel("KPI")

    plt.xticks(rotation=90, fontsize=9)

    plt.yticks(rotation=0, fontsize=9)

    fig.tight_layout()

    # Save correlation matrix

    output_path = (

        EDA_DIR
        / f"company_{company_id}_{method}_correlation.png"

    )

    fig.savefig(

        output_path,

        dpi=300,

        bbox_inches="tight"

    )

    print("\nChart saved to:", output_path)

    plt.show()

    plt.close(fig)

    return correlation_matrix, correlation_pairs

# Company selection for correlation analysis

def select_company(analysis_df):

    companies = analysis_df[

        [
            "company_id",
            "company_name",
            "industry"
        ]

    ].drop_duplicates().sort_values("company_id")

    valid_ids = set(companies["company_id"])

    while True:

        print("\n" + "=" * 65)

        print("QDIS - COMPANY SELECTION")

        print("=" * 65)

        print(companies.to_string(index=False))

        try:

            company_id = int(

                input("\nSelect company ID (0 to return): ")

            )

        except ValueError:

            print("Please enter a valid number.")

            continue

        if company_id == 0:

            return

        if company_id not in valid_ids:

            print("Invalid company ID.")

            continue

        while True:

            print("\n1. Pearson Correlation")

            print("2. Spearman Correlation")

            print("3. Both Methods")

            print("0. Select Another Company")

            choice = input("\nSelect method: ")

            if choice == "0":

                break

            elif choice == "1":

                correlation_analysis(
                    analysis_df,
                    company_id,
                    method="pearson"
                )

            elif choice == "2":

                correlation_analysis(
                    analysis_df,
                    company_id,
                    method="spearman"
                )

            elif choice == "3":

                correlation_analysis(
                    analysis_df,
                    company_id,
                    method="pearson"
                )

                correlation_analysis(
                    analysis_df,
                    company_id,
                    method="spearman"
                )

            else:

                print("Invalid option.")

# ==========================================
# Time series analysis
# ==========================================

def time_series_analysis(analysis_df, kpi_id):

    kpi_data = analysis_df[
        analysis_df["kpi_id"].eq(kpi_id)
    ].copy()

    if kpi_data.empty:

        print("KPI not found.")

        return

    # Convert and sort dates

    kpi_data["measurement_date"] = pd.to_datetime(
        kpi_data["measurement_date"],
        errors="coerce"
    )

    kpi_data = kpi_data.dropna(
        subset=["measurement_date", "measured_value"]
    )

    kpi_data = kpi_data.sort_values(
        "measurement_date"
    ).reset_index(drop=True)

    if len(kpi_data) < 2:

        print("Insufficient measurements.")

        return

    # KPI information

    company = kpi_data["company_name"].iloc[0]

    process = kpi_data["process_name"].iloc[0]

    kpi_name = kpi_data["kpi_name"].iloc[0]

    unit = kpi_data["unit"].iloc[0]

    target = kpi_data["target_value"].iloc[0]

    lsl = kpi_data["lower_spec_limit"].iloc[0]

    usl = kpi_data["upper_spec_limit"].iloc[0]

    direction = kpi_data["direction"].iloc[0]

    dates = kpi_data["measurement_date"]

    values = kpi_data["measured_value"]

    # ======================================
    # MOVING AVERAGES
    # ======================================

    kpi_data["MA_7"] = values.rolling(
        window=7,
        min_periods=7
    ).mean()

    kpi_data["MA_30"] = values.rolling(
        window=30,
        min_periods=30
    ).mean()

    # ======================================
    # LINEAR TREND
    # ======================================

    days = (
        dates - dates.iloc[0]
    ).dt.days.to_numpy()

    if len(np.unique(days)) < 2:

        print("Insufficient distinct dates.")

        return

    slope, intercept = np.polyfit(
        days,
        values.to_numpy(),
        deg=1
    )

    kpi_data["Trend"] = (
        slope * days + intercept
    )

    # ======================================
    # OUT-OF-SPECIFICATION MEASUREMENTS
    # ======================================

    oos_mask = pd.Series(
        False,
        index=kpi_data.index
    )

    if pd.notna(lsl):

        oos_mask = oos_mask | (values < lsl)

    if pd.notna(usl):

        oos_mask = oos_mask | (values > usl)

    oos_data = kpi_data[oos_mask]

    # ======================================
    # PERIOD COMPARISON
    # ======================================

    first_mean = values.head(30).mean()

    last_mean = values.tail(30).mean()

    absolute_change = last_mean - first_mean

    relative_change = (
        absolute_change / first_mean * 100
        if first_mean != 0 else np.nan
    )

    # ======================================
    # DIRECTION INTERPRETATION
    # ======================================

    tolerance = 1e-10

    if abs(slope) < tolerance:

        trend_direction = "Approximately flat"

    elif slope > 0:

        trend_direction = "Increasing"

    else:

        trend_direction = "Decreasing"

    # ======================================
    # PRINT REPORT
    # ======================================

    print("\n" + "=" * 75)

    print("QDIS - TIME SERIES ANALYSIS")

    print("=" * 75)

    print("Company:", company)

    print("Process:", process)

    print("KPI:", kpi_name)

    print("Preferred direction:", direction)

    print("Total measurements:", len(values))

    print("Start date:", dates.min().date())

    print("End date:", dates.max().date())

    print(f"\nOverall mean: {values.mean():.3f}")

    print(f"First 30 measurements mean: {first_mean:.3f}")

    print(f"Last 30 measurements mean: {last_mean:.3f}")

    print(f"Absolute change: {absolute_change:.3f}")

    print(f"Relative change: {relative_change:.2f}%")

    print(f"\nDaily trend slope: {slope:.6f}")

    print("Trend direction:", trend_direction)

    print(
        f"Estimated 30-day trend change: {slope * 30:.3f}"
    )

    print("\nOOS measurements:", len(oos_data))

    print(
        f"OOS rate: {len(oos_data) / len(values) * 100:.2f}%"
    )

    # ======================================
    # CREATE TIME SERIES CHART
    # ======================================

    sns.set_theme(style="whitegrid")

    fig, ax = plt.subplots(figsize=(15, 8))

    # Original measurements

    ax.plot(
        dates,
        values,
        color="steelblue",
        marker="o",
        markersize=3,
        linewidth=1,
        alpha=0.65,
        label="Daily measurements"
    )

    # 7-day moving average

    ax.plot(
        dates,
        kpi_data["MA_7"],
        color="orange",
        linewidth=2,
        label="7-day moving average"
    )

    # 30-day moving average

    ax.plot(
        dates,
        kpi_data["MA_30"],
        color="purple",
        linewidth=2.5,
        label="30-day moving average"
    )

    # Linear trend

    ax.plot(
        dates,
        kpi_data["Trend"],
        color="black",
        linestyle="-.",
        linewidth=2,
        label="Linear trend"
    )

    # Target

    if pd.notna(target):

        ax.axhline(
            target,
            color="green",
            linewidth=2,
            label=f"Target: {target:.2f}"
        )

    # Specification limits

    if pd.notna(lsl):

        ax.axhline(
            lsl,
            color="red",
            linestyle="--",
            linewidth=2,
            label=f"LSL: {lsl:.2f}"
        )

    if pd.notna(usl):

        ax.axhline(
            usl,
            color="darkred",
            linestyle="--",
            linewidth=2,
            label=f"USL: {usl:.2f}"
        )

    # Highlight OOS measurements

    ax.scatter(
        oos_data["measurement_date"],
        oos_data["measured_value"],
        color="red",
        edgecolor="black",
        s=70,
        zorder=5,
        label="OOS measurements"
    )

    # Chart formatting

    ax.set_title(
        f"{company} | {process}\n"
        f"{kpi_name} - Time Series Analysis",
        fontsize=16,
        fontweight="bold"
    )

    ax.set_xlabel("Measurement date")

    ax.set_ylabel(f"Measured value ({unit})")

    ax.legend(loc="best")

    fig.autofmt_xdate()

    fig.tight_layout()

    # Save chart

    output_path = (
        EDA_DIR / f"kpi_{kpi_id}_time_series.png"
    )

    fig.savefig(
        output_path,
        dpi=300,
        bbox_inches="tight"
    )

    print("\nChart saved to:", output_path)

    plt.show()

    plt.close(fig)

    return kpi_data

# KPI selection
# KPI and analysis selection

def select_kpi(analysis_df):

    available_kpis = analysis_df[

        [

            "kpi_id",

            "company_name",

            "process_name",

            "kpi_name",

            "unit"

        ]

    ].drop_duplicates().sort_values("kpi_id")

    print("\n" + "=" * 75)

    print("QDIS - KPI SELECTION")

    print("=" * 75)

    print(
        available_kpis.to_string(index=False)
    )

    valid_ids = set(
        available_kpis["kpi_id"]
    )

    while True:

        try:

            kpi_id = int(
                input("\nSelect KPI ID (0 to exit): ")
            )

        except ValueError:

            print("Please enter a valid number.")

            continue

        if kpi_id == 0:

            return

        if kpi_id not in valid_ids:

            print("Invalid KPI ID.")

            continue

        while True:

            print("\n" + "=" * 45)

            print(f"QDIS - ANALYSIS MENU | KPI {kpi_id}")

            print("=" * 45)

            print("1. Distribution Analysis")

            print("2. Boxplot & Outlier Analysis")

            print("3. Time Series Analysis")

            print("4. Run All Analyses")

            print("0. Select Another KPI")

            choice = input("\nSelect analysis: ")

            if choice == "0":

                break

            elif choice == "1":

                distribution_analysis(
                    analysis_df,
                    kpi_id
                )

            elif choice == "2":

                outlier_analysis(
                    analysis_df,
                    kpi_id
                )

            
            elif choice == "3":

                time_series_analysis(
                    analysis_df,
                    kpi_id
                )

            elif choice == "4":

                distribution_analysis(
                    analysis_df,
                    kpi_id
                )

                outlier_analysis(
                    analysis_df,
                    kpi_id
                )

                time_series_analysis(
                    analysis_df,
                    kpi_id
                )


                outlier_analysis(
                    analysis_df,
                    kpi_id
                )

            else:

                print("Invalid option.")


# Main program

# Main program

def main():

    data = load_data()

    statistics_df, analysis_df = (
        descriptive_statistics(data)
    )

    while True:

        print("\n" + "=" * 65)

        print("QDIS - EXPLORATORY DATA ANALYSIS")

        print("=" * 65)

        print("1. Individual KPI Analysis")

        print("2. Company Correlation Analysis")

        print("0. Exit")

        choice = input("\nSelect option: ")

        if choice == "0":

            print("QDIS analysis completed.")

            break

        elif choice == "1":

            select_kpi(analysis_df)

        elif choice == "2":

            select_company(analysis_df)

        else:

            print("Invalid option.")


if __name__ == "__main__":
    main()
