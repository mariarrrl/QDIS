
# ==========================================
# QDIS - Statistical Visualization Engine
# ==========================================

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from scipy import stats
from plotly.subplots import make_subplots


# ==========================================
# Prepare Individual KPI Measurements
# ==========================================

def prepare_kpi_measurements(database, kpi_id):

    measurements = database["measurements"].loc[
        database["measurements"]["kpi_id"].eq(kpi_id)
    ].copy()

    measurements["measurement_date"] = pd.to_datetime(
        measurements["measurement_date"],
        errors="raise"
    )

    measurements["measured_value"] = pd.to_numeric(
        measurements["measured_value"],
        errors="raise"
    )

    measurements = measurements.sort_values(
        "measurement_date"
    ).reset_index(drop=True)

    if len(measurements) < 2:
        raise ValueError(
            "At least two measurements are required."
        )

    if measurements["measurement_date"].isna().any():
        raise ValueError("Missing measurement dates.")

    if measurements["measurement_date"].duplicated().any():
        raise ValueError("Duplicate measurement dates.")

    if not np.isfinite(
        measurements["measured_value"]
    ).all():
        raise ValueError("Invalid measurement values.")

    measurements["Moving_Range"] = (
        measurements["measured_value"]
        .diff()
        .abs()
    )

    return measurements


# ==========================================
# Interactive Individuals & MR Charts
# ==========================================

def create_imr_chart(measurements, result):

    df = measurements.copy()

    if len(df) != int(result["Measurements"]):
        raise ValueError(
            "Measurement count differs from R results."
        )

    dates = df["measurement_date"]

    values = df["measured_value"]

    moving_range = df["Moving_Range"]

    individual_ooc = (
        values.gt(result["UCL"]) |
        values.lt(result["LCL"])
    )

    mr_ooc = (
        moving_range.gt(result["MR_UCL"]) |
        moving_range.lt(result["MR_LCL"])
    )

    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.10,
        subplot_titles=[
            "Individuals Control Chart",
            "Moving Range Control Chart"
        ]
    )

    # Individual measurements

    fig.add_trace(
        go.Scatter(
            x=dates,
            y=values,
            mode="lines+markers",
            name="Measurements",
            line=dict(color="#31567B"),
            marker=dict(size=6)
        ),
        row=1,
        col=1
    )

    # Individual out-of-control points

    fig.add_trace(
        go.Scatter(
            x=dates[individual_ooc],
            y=values[individual_ooc],
            mode="markers",
            name="Individual OOC",
            marker=dict(
                color="#B91C1C",
                size=11,
                symbol="diamond"
            )
        ),
        row=1,
        col=1
    )

    # Control and specification limits

    individual_limits = [

        ("CL", result["CL"], "#33966B", "solid"),

        ("UCL", result["UCL"], "#B91C1C", "dash"),

        ("LCL", result["LCL"], "#B91C1C", "dash"),

        ("USL", result["USL"], "#D97706", "dot"),

        ("LSL", result["LSL"], "#D97706", "dot"),

        ("Target", result["Target"], "#8B5CF6", "dot")

    ]

    for name, value, color, dash in individual_limits:

        if pd.notna(value):

            fig.add_hline(
                y=float(value),
                line_color=color,
                line_dash=dash,
                annotation_text=name,
                row=1,
                col=1
            )

    # Moving range measurements

    fig.add_trace(
        go.Scatter(
            x=dates,
            y=moving_range,
            mode="lines+markers",
            name="Moving Range",
            line=dict(color="#648BBB"),
            marker=dict(size=6)
        ),
        row=2,
        col=1
    )

    fig.add_trace(
        go.Scatter(
            x=dates[mr_ooc],
            y=moving_range[mr_ooc],
            mode="markers",
            name="MR OOC",
            marker=dict(
                color="#B91C1C",
                size=11,
                symbol="diamond"
            )
        ),
        row=2,
        col=1
    )

    # Moving range control limits

    for name, value, color in [

        ("MR CL", result["Average_MR"], "#33966B"),

        ("MR UCL", result["MR_UCL"], "#B91C1C"),

        ("MR LCL", result["MR_LCL"], "#B91C1C")

    ]:

        if pd.notna(value):

            fig.add_hline(
                y=float(value),
                line_color=color,
                line_dash="dash",
                annotation_text=name,
                row=2,
                col=1
            )

    fig.update_yaxes(
        title_text=str(result["Unit"]),
        row=1,
        col=1
    )

    fig.update_yaxes(
        title_text="Moving Range",
        row=2,
        col=1
    )

    fig.update_xaxes(
        title_text="Measurement Date",
        row=2,
        col=1
    )

    fig.update_layout(
        height=750,
        hovermode="x unified",
        template="plotly_white",
        legend=dict(
            orientation="h",
            y=-0.12
        ),
        margin=dict(l=20, r=80, t=55, b=70)
    )

    return fig


# ==========================================
# Interactive Distribution Chart
# ==========================================

def create_distribution_chart(measurements, result):

    values = measurements[
        "measured_value"
    ].to_numpy(dtype=float)

    mean = float(np.mean(values))

    sigma = float(np.std(values, ddof=1))

    fig = go.Figure()

    fig.add_trace(
        go.Histogram(
            x=values,
            histnorm="probability density",
            nbinsx=20,
            name="Observed distribution",
            marker_color="#648BBB",
            opacity=0.75
        )
    )

    if sigma > 0:

        x_min = min(
            values.min(),
            mean - 4 * sigma
        )

        x_max = max(
            values.max(),
            mean + 4 * sigma
        )

        x = np.linspace(
            x_min, x_max, 300
        )

        fig.add_trace(
            go.Scatter(
                x=x,
                y=stats.norm.pdf(
                    x,
                    loc=mean,
                    scale=sigma
                ),
                mode="lines",
                name="Normal reference",
                line=dict(
                    color="#B91C1C",
                    width=3
                )
            )
        )

    for label, value, color in [

        ("Mean", mean, "#33966B"),

        ("LSL", result["LSL"], "#D97706"),

        ("USL", result["USL"], "#D97706"),

        ("Target", result["Target"], "#8B5CF6")

    ]:

        if pd.notna(value):

            fig.add_vline(
                x=float(value),
                line_color=color,
                line_dash="dash",
                annotation_text=label
            )

    fig.update_layout(
        height=450,
        template="plotly_white",
        xaxis_title="Measured Value",
        yaxis_title="Probability Density",
        legend=dict(orientation="h"),
        margin=dict(l=20, r=20, t=30, b=20)
    )

    return fig


# ==========================================
# Interactive Q-Q Plot
# ==========================================

def create_qq_chart(measurements):

    values = measurements[
        "measured_value"
    ].to_numpy(dtype=float)

    (theoretical, observed), (
        slope, intercept, correlation
    ) = stats.probplot(
        values,
        dist="norm"
    )

    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=theoretical,
            y=observed,
            mode="markers",
            name="Observed quantiles",
            marker=dict(
                color="#31567B",
                size=7
            )
        )
    )

    fig.add_trace(
        go.Scatter(
            x=theoretical,
            y=slope * theoretical + intercept,
            mode="lines",
            name="Normal reference",
            line=dict(
                color="#B91C1C",
                dash="dash"
            )
        )
    )

    fig.update_layout(
        height=450,
        template="plotly_white",
        xaxis_title="Theoretical Normal Quantiles",
        yaxis_title="Observed Quantiles",
        margin=dict(l=20, r=20, t=30, b=20)
    )

    return fig


# ==========================================
# Capability & Performance Chart
# ==========================================

def create_capability_chart(result):

    indices = ["Cp", "Cpk", "Pp", "Ppk"]

    df = pd.DataFrame({

        "Index": indices,

        "Value": [
            result.get(index, np.nan)
            for index in indices
        ]

    }).dropna(subset=["Value"])

    colors = [

        "#33966B" if value >= 1.33
        else "#D97706" if value >= 1
        else "#B91C1C"

        for value in df["Value"]

    ]

    fig = go.Figure()

    fig.add_trace(
        go.Bar(
            x=df["Index"],
            y=df["Value"],
            marker_color=colors,
            text=df["Value"].round(3),
            textposition="outside"
        )
    )

    fig.add_hline(
        y=1,
        line_dash="dot",
        line_color="#94A3B8",
        annotation_text="Reference 1.00"
    )

    fig.add_hline(
        y=1.33,
        line_dash="dash",
        line_color="#31567B",
        annotation_text="QDIS threshold 1.33"
    )

    fig.update_layout(
        height=450,
        template="plotly_white",
        yaxis_title="Capability / Performance Index",
        margin=dict(l=20, r=30, t=40, b=20)
    )

    return fig
