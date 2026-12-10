
# ==========================================
# QDIS - Statistical Quality Report
# ==========================================

source("R/automated_statistical_analysis.R")


# ==========================================
# Global Statistical Overview
# ==========================================

global_statistical_overview <- function(batch_result) {
  
  results <- batch_result$results
  
  if (nrow(results) == 0) {
    stop("No statistical results available.")
  }
  
  total_kpis <- nrow(results)
  
  total_measurements <- sum(
    results$Measurements
  )
  
  # Statistical stability
  
  unstable_kpis <- sum(
    results$Stability == "Signals of instability",
    na.rm = TRUE
  )
  
  no_spc_signals <- sum(
    results$Stability == "No implemented SPC signals",
    na.rm = TRUE
  )
  
  # Normality
  
  non_normal_kpis <- sum(
    results$Normality == "Normality rejected",
    na.rm = TRUE
  )
  
  normality_not_rejected <- sum(
    results$Normality == "Normality not rejected",
    na.rm = TRUE
  )
  
  # Capability and performance
  
  capability_threshold_met <- sum(
    results$Capability_Classification ==
      "Meets numerical threshold",
    na.rm = TRUE
  )
  
  performance_threshold_met <- sum(
    results$Performance_Classification ==
      "Meets numerical threshold",
    na.rm = TRUE
  )
  
  # Interpretation
  
  exploratory_kpis <- sum(
    results$Interpretation ==
      "Exploratory results only",
    na.rm = TRUE
  )
  
  conditional_kpis <- sum(
    results$Interpretation ==
      "Conditional capability assessment",
    na.rm = TRUE
  )
  
  # Observed conformity
  
  evaluable <- !is.na(results$OOS_Count)
  
  evaluated_measurements <- sum(
    results$Measurements[evaluable]
  )
  
  total_oos <- sum(
    results$OOS_Count[evaluable]
  )
  
  global_conformity <- if (
    evaluated_measurements > 0
  ) {
    
    100 * (
      1 - total_oos / evaluated_measurements
    )
    
  } else {
    
    NA_real_
    
  }
  
  # Statistical signals
  
  total_individual_ooc <- sum(
    results$Individual_OOC,
    na.rm = TRUE
  )
  
  total_mr_ooc <- sum(
    results$MR_OOC,
    na.rm = TRUE
  )
  
  total_nelson_flagged <- sum(
    results$Nelson_Flagged,
    na.rm = TRUE
  )
  
  # Build overview
  
  overview <- data.frame(
    
    Metric = c(
      
      "Successfully analyzed KPIs",
      "Failed analyses",
      "Total measurements",
      "KPIs with instability signals",
      "KPIs without implemented SPC signals",
      "Normality rejected",
      "Normality not rejected",
      "Cpk threshold met",
      "Ppk threshold met",
      "Exploratory interpretation",
      "Conditional capability assessment",
      "Specification-evaluated measurements",
      "Total OOS measurements",
      "Observed conformity (%)",
      "Individual OOC measurements",
      "Moving Range OOC signals",
      "Nelson flagged measurements"
      
    ),
    
    Value = c(
      
      total_kpis,
      nrow(batch_result$errors),
      total_measurements,
      unstable_kpis,
      no_spc_signals,
      non_normal_kpis,
      normality_not_rejected,
      capability_threshold_met,
      performance_threshold_met,
      exploratory_kpis,
      conditional_kpis,
      evaluated_measurements,
      total_oos,
      global_conformity,
      total_individual_ooc,
      total_mr_ooc,
      total_nelson_flagged
      
    )
    
  )
  
  cat("\n")
  cat("=========================================\n")
  cat("QDIS - GLOBAL STATISTICAL OVERVIEW\n")
  cat("=========================================\n\n")
  
  print(overview, row.names = FALSE)
  
  return(invisible(overview))
  
}


# ==========================================
# Company Statistical Performance
# ==========================================

company_statistical_performance <- function(
    batch_result
) {
  
  results <- batch_result$results
  
  if (nrow(results) == 0) {
    stop("No statistical results available.")
  }
  
  company_summary <- results |>
    
    group_by(Company, Industry) |>
    
    summarise(
      
      Total_KPIs = n(),
      
      # Calculate evaluated measurements
      # before aggregating Measurements
      
      Evaluated_Measurements = sum(
        Measurements[!is.na(OOS_Count)]
      ),
      
      Measurements = sum(Measurements),
      
      Unstable_KPIs = sum(
        Stability == "Signals of instability",
        na.rm = TRUE
      ),
      
      Non_Normal_KPIs = sum(
        Normality == "Normality rejected",
        na.rm = TRUE
      ),
      
      Cpk_Threshold_Met = sum(
        Capability_Classification ==
          "Meets numerical threshold",
        na.rm = TRUE
      ),
      
      Ppk_Threshold_Met = sum(
        Performance_Classification ==
          "Meets numerical threshold",
        na.rm = TRUE
      ),
      
      OOS_Count = sum(
        OOS_Count,
        na.rm = TRUE
      ),
      
      Individual_OOC = sum(
        Individual_OOC,
        na.rm = TRUE
      ),
      
      MR_OOC = sum(
        MR_OOC,
        na.rm = TRUE
      ),
      
      Nelson_Flagged = sum(
        Nelson_Flagged,
        na.rm = TRUE
      ),
      
      Exploratory_KPIs = sum(
        Interpretation ==
          "Exploratory results only",
        na.rm = TRUE
      ),
      
      .groups = "drop"
      
    ) |>
    
    mutate(
      
      Unstable_KPI_Rate = round(
        100 * Unstable_KPIs / Total_KPIs,
        2
      ),
      
      Non_Normal_Rate = round(
        100 * Non_Normal_KPIs / Total_KPIs,
        2
      ),
      
      Conformity = if_else(
        
        Evaluated_Measurements > 0,
        
        round(
          100 * (
            1 - OOS_Count /
              Evaluated_Measurements
          ),
          2
        ),
        
        NA_real_
        
      )
      
    ) |>
    
    select(
      
      Company,
      Industry,
      Total_KPIs,
      Measurements,
      Unstable_KPIs,
      Non_Normal_KPIs,
      Cpk_Threshold_Met,
      Ppk_Threshold_Met,
      Evaluated_Measurements,
      OOS_Count,
      Individual_OOC,
      MR_OOC,
      Nelson_Flagged,
      Exploratory_KPIs,
      Unstable_KPI_Rate,
      Non_Normal_Rate,
      Conformity
      
    ) |>
    
    arrange(Conformity)
  
  cat("\n")
  cat("=========================================\n")
  cat("QDIS - COMPANY STATISTICAL PERFORMANCE\n")
  cat("=========================================\n\n")
  
  print(
    as.data.frame(company_summary),
    row.names = FALSE
  )
  
  return(invisible(company_summary))
  
}


# ==========================================
# Global Nelson Rules Analysis
# ==========================================

global_nelson_analysis <- function(batch_result) {
  
  results <- batch_result$results
  
  if (nrow(results) == 0) {
    stop("No statistical results available.")
  }
  
  rule_columns <- paste0(
    "Nelson_R", 1:8
  )
  
  flagged_points <- colSums(
    results[, rule_columns],
    na.rm = TRUE
  )
  
  affected_kpis <- colSums(
    results[, rule_columns] > 0,
    na.rm = TRUE
  )
  
  nelson_summary <- data.frame(
    
    Rule = paste("Nelson Rule", 1:8),
    
    Description = c(
      
      "Beyond control limits",
      "Same side of center line",
      "Increasing or decreasing trend",
      "Alternating pattern",
      "Two of three beyond 2 sigma",
      "Four of five beyond 1 sigma",
      "Fifteen points within 1 sigma",
      "Eight points outside 1 sigma"
      
    ),
    
    Affected_KPIs = as.integer(
      affected_kpis
    ),
    
    Flagged_Points = as.integer(
      flagged_points
    )
    
  )
  
  nelson_summary$Affected_KPI_Rate <- round(
    
    100 * nelson_summary$Affected_KPIs /
      nrow(results),
    
    2
    
  )
  
  cat("\n")
  cat("=========================================\n")
  cat("QDIS - GLOBAL NELSON RULES ANALYSIS\n")
  cat("=========================================\n\n")
  
  print(
    nelson_summary,
    row.names = FALSE
  )
  
  return(invisible(nelson_summary))
  
}


# ==========================================
# KPI Investigation Priorities
# ==========================================

priority_kpi_analysis <- function(
    batch_result,
    top_n = 10
) {
  
  results <- batch_result$results
  
  if (nrow(results) == 0) {
    stop("No statistical results available.")
  }
  
  # Validate the number of requested KPIs
  
  if (
    length(top_n) != 1 ||
    !is.numeric(top_n) ||
    !is.finite(top_n) ||
    top_n < 1 ||
    top_n != floor(top_n)
  ) {
    
    stop("top_n must be a positive integer.")
    
  }
  
  priorities <- results |>
    
    filter(
      !is.na(OOS_Rate)
    ) |>
    
    mutate(
      
      Nelson_Flagged_Rate = round(
        
        100 * Nelson_Flagged /
          Measurements,
        
        2
        
      )
      
    ) |>
    
    arrange(
      
      desc(OOS_Rate),
      
      desc(Nelson_Flagged_Rate),
      
      KPI_ID
      
    ) |>
    
    select(
      
      KPI_ID,
      
      Company,
      
      Department,
      
      Process,
      
      KPI,
      
      Measurements,
      
      OOS_Count,
      
      OOS_Rate,
      
      Conformity,
      
      Individual_OOC,
      
      MR_OOC,
      
      Nelson_Flagged,
      
      Nelson_Flagged_Rate,
      
      Cpk,
      
      Ppk,
      
      Stability,
      
      Normality,
      
      Interpretation
      
    ) |>
    
    slice_head(n = top_n)
  
  priorities$Cpk <- round(
    priorities$Cpk, 4
  )
  
  priorities$Ppk <- round(
    priorities$Ppk, 4
  )
  
  cat("\n")
  cat("=========================================\n")
  cat("QDIS - KPI INVESTIGATION PRIORITIES\n")
  cat("=========================================\n\n")
  
  print(
    as.data.frame(priorities),
    row.names = FALSE
  )
  
  return(invisible(priorities))
  
}

# ==========================================
# Global Statistical Charts
# ==========================================

plot_global_statistics <- function(
    company_summary,
    nelson_summary,
    priority_kpis
) {
  
  charts_dir <- file.path(
    "reports",
    "statistical_analysis",
    "charts"
  )
  
  dir.create(
    charts_dir,
    recursive = TRUE,
    showWarnings = FALSE
  )
  
  # Common chart theme
  
  qdis_theme <- theme_minimal(
    base_size = 12
  ) +
    theme(
      plot.title = element_text(
        face = "bold",
        size = 17
      ),
      legend.position = "bottom",
      panel.grid.minor = element_blank()
    )
  
  
  # ======================================
  # Chart 1 - Company Conformity
  # ======================================
  
  conformity_chart <- ggplot(
    
    company_summary,
    
    aes(
      x = reorder(Company, Conformity),
      y = Conformity
    )
    
  ) +
    
    geom_col(
      fill = "steelblue",
      width = 0.65
    ) +
    
    geom_text(
      aes(
        label = sprintf("%.2f%%", Conformity)
      ),
      hjust = -0.1,
      size = 4
    ) +
    
    coord_flip() +
    
    scale_y_continuous(
      limits = c(0, 110),
      breaks = seq(0, 100, 20)
    ) +
    
    labs(
      title = "Observed Conformity by Company",
      subtitle = "Specification compliance",
      x = NULL,
      y = "Conformity (%)"
    ) +
    
    qdis_theme
  
  
  # ======================================
  # Chart 2 - Statistical Stability
  # ======================================
  
  stability_data <- bind_rows(
    
    company_summary |>
      transmute(
        Company,
        Status = "SPC signals detected",
        KPIs = Unstable_KPIs
      ),
    
    company_summary |>
      transmute(
        Company,
        Status = "No SPC signals detected",
        KPIs = Total_KPIs - Unstable_KPIs
      )
    
  )
  
  stability_chart <- ggplot(
    
    stability_data,
    
    aes(
      x = Company,
      y = KPIs,
      fill = Status
    )
    
  ) +
    
    geom_col(width = 0.65) +
    
    geom_text(
      
      data = stability_data |>
        filter(KPIs > 0),
      
      aes(label = KPIs),
      
      position = position_stack(
        vjust = 0.5
      ),
      
      color = "white",
      
      fontface = "bold"
      
    ) +
    
    scale_fill_manual(
      values = c(
        "SPC signals detected" = "#d97706",
        "No SPC signals detected" = "#16803c"
      )
    ) +
    
    coord_flip() +
    
    labs(
      title = "Statistical Stability by Company",
      subtitle = "Individuals, Moving Range and Nelson signals",
      x = NULL,
      y = "Number of KPIs",
      fill = NULL
    ) +
    
    qdis_theme
  
  
  # ======================================
  # Chart 3 - Normality Analysis
  # ======================================
  
  normality_data <- bind_rows(
    
    company_summary |>
      transmute(
        Company,
        Status = "Normality rejected",
        KPIs = Non_Normal_KPIs
      ),
    
    company_summary |>
      transmute(
        Company,
        Status = "Normality not rejected",
        KPIs = Total_KPIs - Non_Normal_KPIs
      )
    
  )
  
  normality_chart <- ggplot(
    
    normality_data,
    
    aes(
      x = Company,
      y = KPIs,
      fill = Status
    )
    
  ) +
    
    geom_col(width = 0.65) +
    
    geom_text(
      
      data = normality_data |>
        filter(KPIs > 0),
      
      aes(label = KPIs),
      
      position = position_stack(
        vjust = 0.5
      ),
      
      color = "white",
      
      fontface = "bold"
      
    ) +
    
    scale_fill_manual(
      values = c(
        "Normality rejected" = "#d97706",
        "Normality not rejected" = "steelblue"
      )
    ) +
    
    coord_flip() +
    
    labs(
      title = "Normality Analysis by Company",
      subtitle = "Shapiro-Wilk test",
      x = NULL,
      y = "Number of KPIs",
      fill = NULL
    ) +
    
    qdis_theme
  
  
  # ======================================
  # Chart 4 - Nelson Rules
  # ======================================
  
  nelson_points_chart <- ggplot(
    
    nelson_summary,
    
    aes(
      x = reorder(Rule, Flagged_Points),
      y = Flagged_Points
    )
    
  ) +
    
    geom_col(
      fill = "steelblue",
      width = 0.65
    ) +
    
    geom_text(
      aes(label = Flagged_Points),
      hjust = -0.15
    ) +
    
    coord_flip() +
    
    scale_y_continuous(
      expand = expansion(
        mult = c(0, 0.15)
      )
    ) +
    
    labs(
      title = "Flagged Measurements",
      x = NULL,
      y = "Point-rule flags"
    ) +
    
    qdis_theme
  
  nelson_kpis_chart <- ggplot(
    
    nelson_summary,
    
    aes(
      x = reorder(Rule, Affected_KPIs),
      y = Affected_KPIs
    )
    
  ) +
    
    geom_col(
      fill = "darkorange",
      width = 0.65
    ) +
    
    geom_text(
      aes(label = Affected_KPIs),
      hjust = -0.15
    ) +
    
    coord_flip() +
    
    scale_y_continuous(
      expand = expansion(
        mult = c(0, 0.15)
      )
    ) +
    
    labs(
      title = "Affected KPIs",
      x = NULL,
      y = "Number of KPIs"
    ) +
    
    qdis_theme
  
  nelson_chart <- (
    
    nelson_points_chart |
      nelson_kpis_chart
    
  ) +
    
    plot_annotation(
      title = "QDIS - Global Nelson Rules Analysis",
      caption = paste(
        "Measurements can activate",
        "multiple Nelson Rules."
      )
    )
  
  
  # ======================================
  # Chart 5 - KPI Investigation Priorities
  # ======================================
  
  priority_data <- priority_kpis |>
    
    mutate(
      
      KPI_Label = paste0(
        "KPI ",
        KPI_ID,
        " | ",
        Process
      )
      
    )
  
  priority_data$KPI_Label <- factor(
    
    priority_data$KPI_Label,
    
    levels = rev(
      priority_data$KPI_Label
    )
    
  )
  
  priority_chart <- ggplot(
    
    priority_data,
    
    aes(
      x = KPI_Label,
      y = OOS_Rate,
      fill = Company
    )
    
  ) +
    
    geom_col(width = 0.65) +
    
    geom_text(
      
      aes(
        label = paste0(
          OOS_Rate,
          "%"
        )
      ),
      
      hjust = -0.15
      
    ) +
    
    coord_flip() +
    
    scale_y_continuous(
      expand = expansion(
        mult = c(0, 0.15)
      )
    ) +
    
    labs(
      title = "Top KPI Investigation Priorities",
      subtitle = "Ranked by observed OOS rate",
      x = NULL,
      y = "Out-of-specification rate (%)",
      fill = "Company"
    ) +
    
    qdis_theme
  
  
  # ======================================
  # Store and export all charts
  # ======================================
  
  charts <- list(
    
    company_conformity = conformity_chart,
    
    statistical_stability = stability_chart,
    
    normality_analysis = normality_chart,
    
    nelson_rules = nelson_chart,
    
    kpi_priorities = priority_chart
    
  )
  
  for (chart_name in names(charts)) {
    
    output_path <- file.path(
      
      charts_dir,
      
      paste0(chart_name, ".png")
      
    )
    
    ggsave(
      
      filename = output_path,
      
      plot = charts[[chart_name]],
      
      width = 13,
      
      height = 7,
      
      dpi = 300
      
    )
    
    cat(
      "Chart saved:",
      output_path,
      "\n"
    )
    
  }
  
  return(invisible(charts))
  
}

# ==========================================
# QDIS - Automatic Statistical HTML Report
# ==========================================


# ==========================================
# HTML Escape
# ==========================================

html_escape <- function(x) {
  
  x <- as.character(x)
  
  x <- gsub("&", "&amp;", x, fixed = TRUE)
  x <- gsub("<", "&lt;", x, fixed = TRUE)
  x <- gsub(">", "&gt;", x, fixed = TRUE)
  x <- gsub('"', "&quot;", x, fixed = TRUE)
  
  return(x)
  
}


# ==========================================
# Convert data.frame to HTML table
# ==========================================

dataframe_to_html <- function(df) {
  
  df <- as.data.frame(df)
  
  # Format numerical columns
  
  for (column in names(df)) {
    
    if (is.numeric(df[[column]])) {
      
      df[[column]] <- format(
        signif(df[[column]], 6),
        trim = TRUE
      )
      
    }
    
    df[[column]][is.na(df[[column]])] <- "N/A"
    
  }
  
  # Table header
  
  header <- paste0(
    
    "<tr>",
    
    paste0(
      "<th>",
      html_escape(names(df)),
      "</th>",
      collapse = ""
    ),
    
    "</tr>"
    
  )
  
  # Table rows
  
  rows <- apply(
    
    df,
    
    1,
    
    function(row) {
      
      paste0(
        
        "<tr>",
        
        paste0(
          "<td>",
          html_escape(row),
          "</td>",
          collapse = ""
        ),
        
        "</tr>"
        
      )
      
    }
    
  )
  
  # Complete table
  
  paste0(
    
    '<div class="table-container">',
    
    '<table class="data-table">',
    
    "<thead>",
    header,
    "</thead>",
    
    "<tbody>",
    paste(rows, collapse = "\n"),
    "</tbody>",
    
    "</table>",
    
    "</div>"
    
  )
  
}


# ==========================================
# Management Recommendations
# ==========================================

statistical_recommendations <- function(
    batch_result,
    company_summary,
    priority_kpis
) {
  
  results <- batch_result$results
  
  recommendations <- character(0)
  
  # Statistical stability
  
  unstable <- sum(
    results$Stability ==
      "Signals of instability",
    na.rm = TRUE
  )
  
  if (unstable > 0) {
    
    recommendations <- c(
      
      recommendations,
      
      paste(
        "Investigate statistical instability",
        "signals across",
        unstable,
        "KPIs. Review process changes,",
        "measurement systems and potential",
        "special causes."
      )
      
    )
    
  }
  
  # Normality
  
  non_normal <- sum(
    results$Normality ==
      "Normality rejected",
    na.rm = TRUE
  )
  
  if (non_normal > 0) {
    
    recommendations <- c(
      
      recommendations,
      
      paste(
        "Review distributional assumptions for",
        non_normal,
        "KPIs. Consider non-normal or",
        "alternative statistical methods",
        "where appropriate."
      )
      
    )
    
  }
  
  # Exploratory capability
  
  exploratory <- sum(
    results$Interpretation ==
      "Exploratory results only",
    na.rm = TRUE
  )
  
  if (exploratory > 0) {
    
    recommendations <- c(
      
      recommendations,
      
      paste(
        "Classical capability results for",
        exploratory,
        "KPIs require cautious interpretation.",
        "Do not use these indices as definitive",
        "evidence of process capability."
      )
      
    )
    
  }
  
  # Company conformity
  
  evaluable_companies <- company_summary |>
    
    filter(!is.na(Conformity)) |>
    
    arrange(Conformity)
  
  if (nrow(evaluable_companies) > 0) {
    
    company <- evaluable_companies[1, ]
    
    recommendations <- c(
      
      recommendations,
      
      paste0(
        
        "Review specification compliance at ",
        
        company$Company,
        
        ", which has the lowest observed ",
        
        "conformity rate (",
        
        company$Conformity,
        
        "%)."
        
      )
      
    )
    
  }
  
  # Priority KPI
  
  if (nrow(priority_kpis) > 0) {
    
    top_kpi <- priority_kpis[1, ]
    
    recommendations <- c(
      
      recommendations,
      
      paste0(
        
        "Prioritize KPI ",
        
        top_kpi$KPI_ID,
        
        " - ",
        
        top_kpi$Process,
        
        " (",
        
        top_kpi$Company,
        
        "), with an observed OOS rate of ",
        
        top_kpi$OOS_Rate,
        
        "%, according to the current ranking."
        
      )
      
    )
    
  }
  
  # Failed analyses
  
  if (nrow(batch_result$errors) > 0) {
    
    recommendations <- c(
      
      recommendations,
      
      paste(
        "Investigate",
        nrow(batch_result$errors),
        "failed statistical analyses."
      )
      
    )
    
  }
  
  if (length(recommendations) == 0) {
    
    recommendations <- c(
      "Continue periodic statistical monitoring."
    )
    
  }
  
  return(recommendations)
  
}


# ==========================================
# Generate Statistical HTML Report
# ==========================================

generate_statistical_report <- function(
    batch_result,
    global_overview,
    company_summary,
    nelson_summary,
    priority_kpis
) {
  
  report_dir <- file.path(
    "reports",
    "statistical_analysis"
  )
  
  dir.create(
    report_dir,
    recursive = TRUE,
    showWarnings = FALSE
  )
  
  results <- batch_result$results
  
  if (nrow(results) == 0) {
    stop("No statistical results available.")
  }
  
  # ======================================
  # Export summary tables
  # ======================================
  
  tables <- list(
    
    global_overview = global_overview,
    
    company_summary = company_summary,
    
    nelson_summary = nelson_summary,
    
    priority_kpis = priority_kpis
    
  )
  
  for (table_name in names(tables)) {
    
    write.csv(
      
      tables[[table_name]],
      
      file.path(
        report_dir,
        paste0(table_name, ".csv")
      ),
      
      row.names = FALSE,
      
      fileEncoding = "UTF-8",
      
      na = ""
      
    )
    
  }
  
  # ======================================
  # Executive summary values
  # ======================================
  
  get_metric <- function(metric) {
    
    value <- global_overview$Value[
      global_overview$Metric == metric
    ]
    
    if (length(value) != 1) {
      return(NA_real_)
    }
    
    return(value)
    
  }
  
  metrics <- c(
    
    "Successfully analyzed KPIs" =
      get_metric("Successfully analyzed KPIs"),
    
    "Total measurements" =
      get_metric("Total measurements"),
    
    "Observed conformity (%)" =
      get_metric("Observed conformity (%)"),
    
    "OOS measurements" =
      get_metric("Total OOS measurements"),
    
    "KPIs with instability signals" =
      get_metric("KPIs with instability signals"),
    
    "Normality rejected" =
      get_metric("Normality rejected"),
    
    "Nelson flagged measurements" =
      get_metric("Nelson flagged measurements"),
    
    "Failed analyses" =
      get_metric("Failed analyses")
    
  )
  
  metric_cards <- paste0(
    
    '<div class="metric">',
    
    '<div class="metric-label">',
    
    html_escape(names(metrics)),
    
    "</div>",
    
    '<div class="metric-value">',
    
    ifelse(
      is.na(metrics),
      "N/A",
      format(
        metrics,
        big.mark = ",",
        trim = TRUE,
        drop0trailing = TRUE
      )
    ),
    
    "</div>",
    
    "</div>",
    
    collapse = "\n"
    
  )
  
  # ======================================
  # Recommendations
  # ======================================
  
  recommendations <- statistical_recommendations(
    
    batch_result,
    
    company_summary,
    
    priority_kpis
    
  )
  
  recommendations_html <- paste0(
    
    "<li>",
    
    html_escape(recommendations),
    
    "</li>",
    
    collapse = "\n"
    
  )
  
  # ======================================
  # Graphical sections
  # ======================================
  
  chart_files <- c(
    
    "Company Conformity" =
      "company_conformity.png",
    
    "Statistical Stability" =
      "statistical_stability.png",
    
    "Normality Analysis" =
      "normality_analysis.png",
    
    "Nelson Rules Analysis" =
      "nelson_rules.png",
    
    "KPI Investigation Priorities" =
      "kpi_priorities.png"
    
  )
  
  charts_html <- paste0(
    
    vapply(
      
      names(chart_files),
      
      function(chart_name) {
        
        filename <- chart_files[[chart_name]]
        
        full_path <- file.path(
          report_dir,
          "charts",
          filename
        )
        
        if (!file.exists(full_path)) {
          
          return(
            
            paste0(
              
              "<section><h2>",
              
              html_escape(chart_name),
              
              "</h2>",
              
              "<p>Chart not available.</p>",
              
              "</section>"
              
            )
            
          )
          
        }
        
        paste0(
          
          "<section>",
          
          "<h2>",
          
          html_escape(chart_name),
          
          "</h2>",
          
          '<img class="chart" src="charts/',
          
          html_escape(filename),
          
          '" alt="',
          
          html_escape(chart_name),
          
          '">',
          
          "</section>"
          
        )
        
      },
      
      character(1)
      
    ),
    
    collapse = "\n"
    
  )
  
  # ======================================
  # HTML document
  # ======================================
  
  html <- paste0(
    
    '<!DOCTYPE html>

<html lang="en">

<head>

<meta charset="UTF-8">

<meta name="viewport"
content="width=device-width, initial-scale=1">

<title>QDIS - Statistical Quality Report</title>

<style>

* {
    box-sizing: border-box;
}

body {
    font-family: Arial, sans-serif;
    background: #f1f5f9;
    color: #1e293b;
    margin: 0;
}

header {
    background: #10243a;
    color: white;
    padding: 35px;
}

header h1 {
    font-size: 36px;
    margin: 0;
}

header p {
    color: #cbd5e1;
}

main {
    max-width: 1500px;
    margin: auto;
    padding: 25px;
}

section {
    background: white;
    padding: 25px;
    margin-bottom: 25px;
    border: 1px solid #e2e8f0;
    border-radius: 10px;
}

h2 {
    color: #10243a;
    padding-bottom: 12px;
    border-bottom: 2px solid #e2e8f0;
}

.metrics {
    display: grid;
    grid-template-columns:
        repeat(auto-fit, minmax(220px, 1fr));
    gap: 15px;
}

.metric {
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    padding: 20px;
    border-radius: 8px;
}

.metric-label {
    color: #475569;
    font-size: 14px;
}

.metric-value {
    color: #10243a;
    font-weight: bold;
    font-size: 32px;
    margin-top: 10px;
}

.table-container {
    overflow-x: auto;
}

.data-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 13px;
}

.data-table th {
    background: #183b56;
    color: white;
    text-align: left;
    padding: 12px;
}

.data-table td {
    padding: 10px;
    border-bottom: 1px solid #e2e8f0;
}

.data-table tr:nth-child(even) {
    background: #f8fafc;
}

.chart {
    width: 100%;
    height: auto;
    display: block;
    margin: auto;
}

.notice {
    background: #fff7ed;
    border-left: 4px solid #d97706;
    padding: 15px;
    margin-top: 20px;
    line-height: 1.6;
}

li {
    margin-bottom: 12px;
    line-height: 1.6;
}

footer {
    text-align: center;
    color: #64748b;
    padding: 25px;
}

@media print {

    body {
        background: white;
    }

    section {
        break-inside: avoid;
    }

}

</style>

</head>

<body>

<header>

<h1>QDIS</h1>

<h2 style="color:white;border:0">
Quality &amp; Data Intelligence System
</h2>

<p>Statistical Quality Engineering Report</p>

<p>Generated: ',

format(Sys.time(), "%d/%m/%Y %H:%M:%S"),

'</p>

</header>

<main>

<section>

<h2>Executive Summary</h2>

<div class="metrics">',

metric_cards,

'</div>

<div class="notice">

Statistical signals require investigation.

Classical capability indices must not be interpreted
without considering statistical stability,
distributional assumptions and specification design.

</div>

</section>

<section>

<h2>Management Recommendations</h2>

<ul>',

recommendations_html,

'</ul>

</section>

<section>

<h2>Global Statistical Overview</h2>',

dataframe_to_html(global_overview),

'</section>

<section>

<h2>Company Statistical Performance</h2>',

dataframe_to_html(company_summary),

'</section>

<section>

<h2>Global Nelson Rules Analysis</h2>',

dataframe_to_html(nelson_summary),

'</section>

<section>

<h2>KPI Investigation Priorities</h2>',

dataframe_to_html(priority_kpis),

'</section>',

charts_html,

'<section>

<h2>Methodological Limitations</h2>

<ul>

<li>
The current QDIS dataset is synthetic and does not
represent real companies.
</li>

<li>
Control limits were estimated from the same
historical observations used for Phase I analysis.
</li>

<li>
Statistical signals do not establish confirmed
root causes.
</li>

<li>
Multiple Nelson Rules can flag the same
measurement. Applying several rules increases
the probability of false alarms.
</li>

<li>
Shapiro-Wilk assumes independent observations.
Temporal dependence may affect its interpretation.
</li>

<li>
Failure to reject normality does not demonstrate
that the underlying distribution is normal.
</li>

<li>
Classical capability indices may be unsuitable
for unstable or non-normal processes.
</li>

<li>
Physical percentage boundaries must be
distinguished from actual acceptance limits.
</li>

<li>
The capability reference threshold of 1.33
is a configurable QDIS methodological choice.
</li>

<li>
The investigation ranking is based on observed
OOS rates and Nelson flagged measurement rates,
not on confirmed business risk or severity.
</li>

</ul>

</section>

</main>

<footer>

QDIS - Quality &amp; Data Intelligence System |
Statistical Quality Report | Version 1.0

</footer>

</body>

</html>'

  )
  
  # ======================================
  # Save HTML report
  # ======================================
  
  report_path <- file.path(
    
    report_dir,
    
    "statistical_quality_report.html"
    
  )
  
  writeLines(
    
    enc2utf8(html),
    
    con = report_path,
    
    useBytes = TRUE
    
  )
  
  cat("\n")
  cat("=========================================\n")
  cat("QDIS - STATISTICAL REPORT GENERATED\n")
  cat("=========================================\n\n")
  
  cat("Report:", report_path, "\n")
  
  cat("Summary CSV files exported:", length(tables), "\n")
  
  cat(
    "Analyzed KPIs:",
    nrow(results),
    "\n"
  )
  
  cat("\nReport generated successfully.\n")
  
  browseURL(
    normalizePath(
      report_path,
      winslash = "/",
      mustWork = TRUE
    )
  )
  
  return(invisible(report_path))
  
}

