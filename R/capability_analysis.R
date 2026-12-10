
# ==========================================
# QDIS - Process Capability Analysis
# ==========================================

source("R/normality_analysis.R")


# ==========================================
# Calculate Process Capability
# ==========================================

calculate_capability <- function(
    spc_result,
    normality_result,
    capability_threshold = 1.33
) {
  
  kpi_data <- spc_result$data
  limits <- spc_result$limits
  normality_stats <- normality_result$statistics
  
  if (!identical(
    kpi_data$measurement_id,
    normality_result$data$measurement_id
  )) {
    stop("SPC and normality datasets do not match.")
  }
  
  if (!is.finite(capability_threshold) ||
      capability_threshold <= 0) {
    stop("Invalid capability threshold.")
  }
  
  center <- limits$center_line
  sigma <- limits$sigma_within
  
  lsl <- limits$lsl
  usl <- limits$usl
  
  target <- limits$target
  
  # Validate standard deviation
  
  if (!is.finite(sigma) || sigma <= 0) {
    
    stop("Invalid within-process standard deviation.")
    
  }
  
  if (!is.na(lsl) && !is.na(usl) && lsl >= usl) {
    
    stop("Invalid specification limits.")
    
  }
  
  # Initialize capability indices
  
  cp <- NA_real_
  cpu <- NA_real_
  cpl <- NA_real_
  cpk <- NA_real_
  
  # Two-sided capability
  
  if (!is.na(lsl) && !is.na(usl)) {
    
    cp <- (usl - lsl) / (6 * sigma)
    
  }
  
  # Upper capability
  
  if (!is.na(usl)) {
    
    cpu <- (usl - center) / (3 * sigma)
    
  }
  
  # Lower capability
  
  if (!is.na(lsl)) {
    
    cpl <- (center - lsl) / (3 * sigma)
    
  }
  
  # Calculate Cpk
  
  available_indices <- c(cpu, cpl)
  
  if (any(!is.na(available_indices))) {
    
    cpk <- min(
      available_indices,
      na.rm = TRUE
    )
    
  }
  
  # Evaluate statistical signals
  
  required_columns <- c(
    "special_cause_signal",
    "mr_out_of_control"
  )
  
  if (!all(required_columns %in% names(kpi_data))) {
    
    stop("Complete I-MR and Nelson analyses first.")
    
  }
  
  individual_signals <- sum(
    kpi_data$out_of_control
  )
  
  mr_signals <- sum(
    kpi_data$mr_out_of_control,
    na.rm = TRUE
  )
  
  nelson_signals <- sum(
    kpi_data$special_cause_signal
  )
  
  stability <- ifelse(
    
    individual_signals > 0 |
      mr_signals > 0 |
      nelson_signals > 0,
    
    "Signals of instability",
    
    "No implemented SPC signals"
    
  )
  
  normality <- ifelse(
    
    normality_stats$p_value <=
      normality_stats$alpha,
    
    "Normality rejected",
    
    "Normality not rejected"
    
  )
  
  # Numerical classification
  
  classification <- if (is.na(cpk)) {
    
    "Not evaluable"
    
  } else if (cpk >= capability_threshold) {
    
    "Meets numerical threshold"
    
  } else {
    
    "Below numerical threshold"
    
  }
  
  # Methodological warnings
  
  warnings <- character(0)
  
  if (stability == "Signals of instability") {
    
    warnings <- c(
      
      warnings,
      
      "Statistical instability signals detected."
      
    )
    
  }
  
  if (normality == "Normality rejected") {
    
    warnings <- c(
      
      warnings,
      
      "Normality rejected by Shapiro-Wilk."
      
    )
    
  }
  
  if (kpi_data$unit[1] == "%") {
    
    warnings <- c(
      
      warnings,
      
      paste(
        "Percentage KPI:",
        "physical boundaries may affect",
        "classical capability interpretation."
      )
      
    )
    
  }
  
  interpretation <- if (length(warnings) > 0) {
    
    "Exploratory results only"
    
  } else {
    
    "Conditional capability assessment"
    
  }
  
  # Store results
  
  statistics <- list(
    
    n = nrow(kpi_data),
    
    mean = center,
    
    sigma_within = sigma,
    
    lsl = lsl,
    
    usl = usl,
    
    target = target,
    
    cp = cp,
    
    cpu = cpu,
    
    cpl = cpl,
    
    cpk = cpk,
    
    threshold = capability_threshold,
    
    stability = stability,
    
    normality = normality,
    
    classification = classification,
    
    interpretation = interpretation,
    
    warnings = warnings
    
  )
  
  return(
    
    list(
      
      data = kpi_data,
      
      statistics = statistics
      
    )
    
  )
  
}


# ==========================================
# Capability Summary
# ==========================================

capability_summary <- function(result) {
  
  kpi_data <- result$data
  stats <- result$statistics
  
  cat("\n")
  cat("=========================================\n")
  cat("QDIS - PROCESS CAPABILITY ANALYSIS\n")
  cat("=========================================\n\n")
  
  cat("Company:", kpi_data$company_name[1], "\n")
  cat("Process:", kpi_data$process_name[1], "\n")
  cat("KPI:", kpi_data$kpi_name[1], "\n")
  
  cat("\nMeasurements:", stats$n, "\n")
  
  cat("\nMean:", round(stats$mean, 4), "\n")
  
  cat(
    "Within standard deviation:",
    round(stats$sigma_within, 4),
    "\n"
  )
  
  cat("\nLSL:", stats$lsl, "\n")
  cat("USL:", stats$usl, "\n")
  cat("Target:", stats$target, "\n")
  
  cat("\n--- Capability Indices ---\n")
  
  cat("\nCp:", round(stats$cp, 4), "\n")
  cat("Cpu:", round(stats$cpu, 4), "\n")
  cat("Cpl:", round(stats$cpl, 4), "\n")
  cat("Cpk:", round(stats$cpk, 4), "\n")
  
  cat(
    "\nCapability threshold:",
    stats$threshold,
    "\n"
  )
  
  cat(
    "Numerical classification:",
    stats$classification,
    "\n"
  )
  
  cat("\n--- Statistical Assumptions ---\n")
  
  cat("\nStability:", stats$stability, "\n")
  
  cat("Normality:", stats$normality, "\n")
  
  cat(
    "\nInterpretation:",
    stats$interpretation,
    "\n"
  )
  
  if (length(stats$warnings) > 0) {
    
    cat("\nMethodological warnings:\n\n")
    
    for (warning in stats$warnings) {
      
      cat("-", warning, "\n")
      
    }
    
  }
  
  return(invisible(stats))
  
}

# ==========================================
# Process Performance Analysis
# ==========================================

calculate_performance <- function(capability_result) {
  
  kpi_data <- capability_result$data
  
  stats <- capability_result$statistics
  
  values <- kpi_data$measured_value
  
  # Overall standard deviation
  
  sigma_overall <- sd(values)
  
  center <- stats$mean
  
  lsl <- stats$lsl
  usl <- stats$usl
  
  sigma_within <- stats$sigma_within
  
  if (!is.finite(sigma_overall) ||
      sigma_overall <= 0) {
    
    stop("Invalid overall standard deviation.")
    
  }
  
  # Initialize performance indices
  
  pp <- NA_real_
  ppu <- NA_real_
  ppl <- NA_real_
  ppk <- NA_real_
  
  # Two-sided performance
  
  if (!is.na(lsl) && !is.na(usl)) {
    
    pp <- (usl - lsl) / (6 * sigma_overall)
    
  }
  
  # Upper performance
  
  if (!is.na(usl)) {
    
    ppu <- (usl - center) / (3 * sigma_overall)
    
  }
  
  # Lower performance
  
  if (!is.na(lsl)) {
    
    ppl <- (center - lsl) / (3 * sigma_overall)
    
  }
  
  available_indices <- c(ppu, ppl)
  
  if (any(!is.na(available_indices))) {
    
    ppk <- min(
      available_indices,
      na.rm = TRUE
    )
    
  }
  
  # Compare short-term and overall variation
  
  sigma_ratio <- sigma_overall / sigma_within
  
  sigma_difference_pct <- (
    (sigma_overall - sigma_within) /
      sigma_within
  ) * 100
  
  # Capability and performance differences
  
  cp_pp_gap <- stats$cp - pp
  
  cpk_ppk_gap <- stats$cpk - ppk
  
  # Observed specification conformity
  
  total <- length(values)
  
  below_lsl <- if (!is.na(lsl)) {
    
    sum(values < lsl)
    
  } else {
    
    NA_integer_
    
  }
  
  above_usl <- if (!is.na(usl)) {
    
    sum(values > usl)
    
  } else {
    
    NA_integer_
    
  }
  
  if (is.na(lsl) && is.na(usl)) {
    
    observed_oos <- NA_integer_
    
  } else {
    
    observed_oos <- sum(
      
      kpi_data$out_of_specification,
      
      na.rm = TRUE
      
    )
    
  }
  
  observed_oos_rate <- (
    observed_oos / total
  ) * 100
  
  observed_conformity <- 100 - observed_oos_rate
  
  # Numerical classification
  
  classification <- if (is.na(ppk)) {
    
    "Not evaluable"
    
  } else if (ppk >= stats$threshold) {
    
    "Meets numerical threshold"
    
  } else {
    
    "Below numerical threshold"
    
  }
  
  # Store performance results
  
  stats$sigma_overall <- sigma_overall
  
  stats$pp <- pp
  stats$ppu <- ppu
  stats$ppl <- ppl
  stats$ppk <- ppk
  
  stats$sigma_ratio <- sigma_ratio
  
  stats$sigma_difference_pct <- sigma_difference_pct
  
  stats$cp_pp_gap <- cp_pp_gap
  
  stats$cpk_ppk_gap <- cpk_ppk_gap
  
  stats$below_lsl <- below_lsl
  
  stats$above_usl <- above_usl
  
  stats$observed_oos <- observed_oos
  
  stats$observed_oos_rate <- observed_oos_rate
  
  stats$observed_conformity <- observed_conformity
  
  stats$performance_classification <- classification
  
  capability_result$statistics <- stats
  
  return(capability_result)
  
}

# ==========================================
# Process Performance Summary
# ==========================================

performance_summary <- function(result) {
  
  kpi_data <- result$data
  
  stats <- result$statistics
  
  cat("\n")
  cat("=========================================\n")
  cat("QDIS - PROCESS PERFORMANCE ANALYSIS\n")
  cat("=========================================\n\n")
  
  cat("Company:", kpi_data$company_name[1], "\n")
  cat("Process:", kpi_data$process_name[1], "\n")
  cat("KPI:", kpi_data$kpi_name[1], "\n")
  
  cat("\nMeasurements:", stats$n, "\n")
  
  cat("\n--- Variability Analysis ---\n")
  
  cat(
    "\nWithin standard deviation:",
    round(stats$sigma_within, 4),
    "\n"
  )
  
  cat(
    "Overall standard deviation:",
    round(stats$sigma_overall, 4),
    "\n"
  )
  
  cat(
    "Overall / Within sigma ratio:",
    round(stats$sigma_ratio, 4),
    "\n"
  )
  
  cat(
    "Overall sigma difference:",
    round(stats$sigma_difference_pct, 2),
    "%\n"
  )
  
  # Comparison table
  
  comparison <- data.frame(
    
    Index = c(
      "Potential",
      "Upper",
      "Lower",
      "Adjusted"
    ),
    
    Capability_Index = c(
      "Cp",
      "Cpu",
      "Cpl",
      "Cpk"
    ),
    
    Capability = c(
      stats$cp,
      stats$cpu,
      stats$cpl,
      stats$cpk
    ),
    
    Performance_Index = c(
      "Pp",
      "Ppu",
      "Ppl",
      "Ppk"
    ),
    
    Performance = c(
      stats$pp,
      stats$ppu,
      stats$ppl,
      stats$ppk
    )
    
  )
  
  comparison$Difference <- (
    comparison$Capability -
      comparison$Performance
  )
  
  comparison$Capability <- round(
    comparison$Capability, 4
  )
  
  comparison$Performance <- round(
    comparison$Performance, 4
  )
  
  comparison$Difference <- round(
    comparison$Difference, 4
  )
  
  cat("\n--- Capability vs Performance ---\n\n")
  
  print(comparison, row.names = FALSE)
  
  cat("\n--- Observed Specification Performance ---\n")
  
  cat("\nBelow LSL:", stats$below_lsl, "\n")
  
  cat("Above USL:", stats$above_usl, "\n")
  
  cat(
    "Total out-of-specification:",
    stats$observed_oos,
    "\n"
  )
  
  cat(
    "Observed OOS rate:",
    round(stats$observed_oos_rate, 2),
    "%\n"
  )
  
  cat(
    "Observed conformity:",
    round(stats$observed_conformity, 2),
    "%\n"
  )
  
  cat("\n--- Statistical Interpretation ---\n")
  
  cat("\nReference threshold:", stats$threshold, "\n")
  
  cat(
    "Performance classification:",
    stats$performance_classification,
    "\n"
  )
  
  cat("Stability:", stats$stability, "\n")
  
  cat("Normality:", stats$normality, "\n")
  
  cat("Interpretation:", stats$interpretation, "\n")
  
  if (length(stats$warnings) > 0) {
    
    cat("\nMethodological warnings:\n\n")
    
    for (warning in stats$warnings) {
      
      cat("-", warning, "\n")
      
    }
    
  }
  
  return(invisible(comparison))
  
}


# ==========================================
# Capability and Performance Chart
# ==========================================

plot_capability_performance <- function(result) {
  
  kpi_data <- result$data
  stats <- result$statistics
  
  capability_dir <- file.path(
    "reports",
    "capability"
  )
  
  dir.create(
    capability_dir,
    recursive = TRUE,
    showWarnings = FALSE
  )
  
  # Prepare chart data
  
  chart_data <- data.frame(
    
    Index = rep(
      c("Potential", "Upper", "Lower", "Adjusted"),
      2
    ),
    
    Type = rep(
      c("Capability", "Performance"),
      each = 4
    ),
    
    Value = c(
      stats$cp,
      stats$cpu,
      stats$cpl,
      stats$cpk,
      stats$pp,
      stats$ppu,
      stats$ppl,
      stats$ppk
    ),
    
    Label = c(
      "Cp", "Cpu", "Cpl", "Cpk",
      "Pp", "Ppu", "Ppl", "Ppk"
    )
    
  )
  
  chart_data <- chart_data |>
    filter(is.finite(Value))
  
  if (nrow(chart_data) == 0) {
    
    stop("No valid capability indices.")
    
  }
  
  chart_data$Index <- factor(
    
    chart_data$Index,
    
    levels = c(
      "Potential",
      "Upper",
      "Lower",
      "Adjusted"
    )
    
  )
  
  # Generate chart
  
  chart <- ggplot(
    
    chart_data,
    
    aes(
      x = Index,
      y = Value,
      fill = Type
    )
    
  ) +
    
    geom_col(
      
      position = position_dodge(width = 0.8),
      
      width = 0.7
      
    ) +
    
    geom_text(
      
      aes(
        label = paste0(
          Label,
          "\n",
          sprintf("%.3f", Value)
        ),
        vjust = ifelse(
          Value >= 0, -0.3, 1.2
        )
      ),
      
      position = position_dodge(width = 0.8),
      
      size = 3.8
      
    ) +
    
    geom_hline(
      
      yintercept = stats$threshold,
      
      color = "red",
      
      linetype = "dashed",
      
      linewidth = 0.9
      
    ) +
    
    scale_fill_manual(
      
      values = c(
        "Capability" = "steelblue",
        "Performance" = "darkorange"
      )
      
    ) +
    
    scale_y_continuous(
      
      expand = expansion(
        mult = c(0.15, 0.25)
      )
      
    ) +
    
    labs(
      
      title = "QDIS - Capability vs Performance",
      
      subtitle = paste(
        kpi_data$company_name[1],
        kpi_data$process_name[1],
        kpi_data$kpi_name[1],
        sep = " | "
      ),
      
      x = NULL,
      
      y = "Statistical index",
      
      fill = NULL,
      
      caption = paste(
        "Reference threshold:",
        stats$threshold,
        "|",
        stats$interpretation
      )
      
    ) +
    
    theme_minimal(base_size = 12) +
    
    theme(
      
      plot.title = element_text(
        face = "bold",
        size = 18
      ),
      
      legend.position = "bottom"
      
    )
  
  # Save chart
  
  output_path <- file.path(
    
    capability_dir,
    
    paste0(
      "kpi_",
      kpi_data$kpi_id[1],
      "_capability_performance.png"
    )
    
  )
  
  ggsave(
    
    filename = output_path,
    
    plot = chart,
    
    width = 13,
    
    height = 7,
    
    dpi = 300
    
  )
  
  print(chart)
  
  cat(
    "\nCapability and performance chart saved to:",
    output_path,
    "\n"
  )
  
  return(invisible(chart))
  
}
