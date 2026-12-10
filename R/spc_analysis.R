
# ==========================================
# QDIS - Statistical Process Control
# ==========================================

source("R/database_connection.R")

library(dplyr)
library(ggplot2)
library(patchwork)


# ==========================================
# Report directory
# ==========================================

SPC_DIR <- file.path("reports", "spc")

dir.create(
  SPC_DIR,
  recursive = TRUE,
  showWarnings = FALSE
)


# ==========================================
# Prepare SPC dataset
# ==========================================

prepare_spc_data <- function(data) {
  
  spc_data <- data$measurements |>
    
    inner_join(
      data$kpis,
      by = "kpi_id"
    ) |>
    
    inner_join(
      data$processes |>
        select(
          process_id,
          department_id,
          process_name
        ),
      by = "process_id"
    ) |>
    
    inner_join(
      data$departments,
      by = "department_id"
    ) |>
    
    inner_join(
      data$companies |>
        select(
          company_id,
          company_name,
          industry
        ),
      by = "company_id"
    ) |>
    
    mutate(
      measurement_date = as.Date(
        measurement_date
      )
    ) |>
    
    arrange(
      kpi_id,
      measurement_date
    )
  
  return(spc_data)
  
}


# ==========================================
# Select individual KPI
# ==========================================

get_kpi_data <- function(spc_data, selected_kpi) {
  
  kpi_data <- spc_data |>
    
    filter(kpi_id == selected_kpi) |>
    
    arrange(measurement_date)
  
  if (nrow(kpi_data) == 0) {
    
    stop("Selected KPI not found.")
    
  }
  
  if (
    anyNA(kpi_data$measurement_date) ||
    any(!is.finite(kpi_data$measured_value))
  ) {
    
    stop("Invalid measurements or dates.")
    
  }
  
  if (anyDuplicated(kpi_data$measurement_date)) {
    
    stop("Duplicate measurement dates.")
    
  }
  
  if (nrow(kpi_data) < 2) {
    
    stop("Insufficient measurements.")
    
  }
  
  return(kpi_data)
  
}


# ==========================================
# KPI overview
# ==========================================

kpi_overview <- function(kpi_data) {
  
  cat("\n")
  cat("=========================================\n")
  cat("QDIS - SPC DATA PREPARATION\n")
  cat("=========================================\n\n")
  
  cat("Company:", kpi_data$company_name[1], "\n")
  cat("Department:", kpi_data$department_name[1], "\n")
  cat("Process:", kpi_data$process_name[1], "\n")
  cat("KPI:", kpi_data$kpi_name[1], "\n")
  cat("Unit:", kpi_data$unit[1], "\n")
  
  cat("\nMeasurements:", nrow(kpi_data), "\n")
  
  cat(
    "Start date:",
    format(min(kpi_data$measurement_date)),
    "\n"
  )
  
  cat(
    "End date:",
    format(max(kpi_data$measurement_date)),
    "\n"
  )
  
  cat(
    "\nMean:",
    round(mean(kpi_data$measured_value), 4),
    "\n"
  )
  
  cat(
    "Standard deviation:",
    round(sd(kpi_data$measured_value), 4),
    "\n"
  )
  
  cat("Target:", kpi_data$target_value[1], "\n")
  cat("LSL:", kpi_data$lower_spec_limit[1], "\n")
  cat("USL:", kpi_data$upper_spec_limit[1], "\n")
  
  cat("\nFirst 10 measurements:\n\n")
  
  print(
    
    head(
      kpi_data |>
        select(
          measurement_date,
          measured_value
        ),
      10
    ),
    
    row.names = FALSE
    
  )
  
}

# ==========================================
# Calculate Individuals Control Limits
# ==========================================

calculate_individual_limits <- function(kpi_data) {
  
  kpi_data <- kpi_data |>
    
    arrange(measurement_date) |>
    
    mutate(
      
      moving_range = abs(
        measured_value - lag(measured_value)
      )
      
    )
  
  # Number of measurements
  
  n <- nrow(kpi_data)
  
  # Overall process mean
  
  center_line <- mean(
    kpi_data$measured_value
  )
  
  # Average moving range
  
  mr_bar <- mean(
    kpi_data$moving_range,
    na.rm = TRUE
  )
  
  # Statistical constant
  
  d2 <- 1.128
  
  # Within-process standard deviation
  
  sigma_within <- mr_bar / d2
  
  # Overall standard deviation
  
  sigma_overall <- sd(
    kpi_data$measured_value
  )
  
  # Individuals control limits
  
  ucl <- center_line + 3 * sigma_within
  
  lcl <- center_line - 3 * sigma_within
  
  # Specification limits
  
  lsl <- kpi_data$lower_spec_limit[1]
  
  usl <- kpi_data$upper_spec_limit[1]
  
  # Detect out-of-control measurements
  
  kpi_data <- kpi_data |>
    
    mutate(
      
      out_of_control = (
        measured_value > ucl |
          measured_value < lcl
      ),
      
      out_of_specification = case_when(
        
        !is.na(lsl) &
          measured_value < lsl ~ TRUE,
        
        !is.na(usl) &
          measured_value > usl ~ TRUE,
        
        is.na(lsl) &
          is.na(usl) ~ NA,
        
        TRUE ~ FALSE
        
      )
      
    )
  
  # Summary results
  
  limits <- list(
    
    n = n,
    
    center_line = center_line,
    
    mr_bar = mr_bar,
    
    sigma_within = sigma_within,
    
    sigma_overall = sigma_overall,
    
    ucl = ucl,
    
    lcl = lcl,
    
    lsl = lsl,
    
    usl = usl,
    
    target = kpi_data$target_value[1]
    
  )
  
  return(
    
    list(
      
      data = kpi_data,
      
      limits = limits
      
    )
    
  )
  
}

# ==========================================
# Individuals Control Chart Summary
# ==========================================

individual_chart_summary <- function(result) {
  
  kpi_data <- result$data
  
  limits <- result$limits
  
  n_ooc <- sum(kpi_data$out_of_control)
  
  n_oos <- sum(
    kpi_data$out_of_specification,
    na.rm = TRUE
  )
  
  cat("\n")
  cat("=========================================\n")
  cat("QDIS - INDIVIDUALS CONTROL CHART\n")
  cat("=========================================\n\n")
  
  cat("Company:", kpi_data$company_name[1], "\n")
  cat("Process:", kpi_data$process_name[1], "\n")
  cat("KPI:", kpi_data$kpi_name[1], "\n")
  
  cat("\nTotal measurements:", limits$n, "\n")
  
  cat(
    "Moving ranges:",
    sum(!is.na(kpi_data$moving_range)),
    "\n"
  )
  
  cat(
    "\nAverage moving range:",
    round(limits$mr_bar, 4),
    "\n"
  )
  
  cat(
    "Within standard deviation:",
    round(limits$sigma_within, 4),
    "\n"
  )
  
  cat(
    "Overall standard deviation:",
    round(limits$sigma_overall, 4),
    "\n"
  )
  
  cat(
    "\nCenter line (CL):",
    round(limits$center_line, 4),
    "\n"
  )
  
  cat(
    "Upper control limit (UCL):",
    round(limits$ucl, 4),
    "\n"
  )
  
  cat(
    "Lower control limit (LCL):",
    round(limits$lcl, 4),
    "\n"
  )
  
  cat("\nTarget:", limits$target, "\n")
  cat("USL:", limits$usl, "\n")
  cat("LSL:", limits$lsl, "\n")
  
  cat("\nOut-of-control measurements:", n_ooc, "\n")
  
  cat(
    "Out-of-control rate:",
    round(100 * n_ooc / limits$n, 2),
    "%\n"
  )
  
  if (all(is.na(kpi_data$out_of_specification))) {
    
    cat("\nSpecification conformity: N/A\n")
    
  } else {
    
    cat("\nOut-of-specification measurements:", n_oos, "\n")
    
    cat(
      "Out-of-specification rate:",
      round(100 * n_oos / limits$n, 2),
      "%\n"
    )
    
  }
  
  if (n_ooc > 0) {
    
    cat("\nControl limit violations detected.\n")
    
    print(
      
      kpi_data |>
        
        filter(out_of_control) |>
        
        select(
          measurement_id,
          measurement_date,
          measured_value,
          out_of_specification
        ),
      
      row.names = FALSE
      
    )
    
  } else {
    
    cat("\nNo points outside individual control limits.\n")
    
  }
  
}


# ==========================================
# Plot Individuals Control Chart
# ==========================================

plot_individual_chart <- function(result) {
  
  kpi_data <- result$data
  
  limits <- result$limits
  
  selected_kpi <- kpi_data$kpi_id[1]
  
  chart <- ggplot(
    
    kpi_data,
    
    aes(
      x = measurement_date,
      y = measured_value
    )
    
  ) +
    
    geom_line(
      color = "steelblue",
      linewidth = 0.7
    ) +
    
    geom_point(
      color = "steelblue",
      size = 1.8
    ) +
    
    geom_hline(
      
      aes(
        yintercept = limits$center_line,
        color = "Center line"
      ),
      
      linewidth = 0.8
      
    ) +
    
    geom_hline(
      
      aes(
        yintercept = limits$ucl,
        color = "Control limits"
      ),
      
      linetype = "dashed",
      linewidth = 0.8
      
    ) +
    
    geom_hline(
      
      aes(
        yintercept = limits$lcl,
        color = "Control limits"
      ),
      
      linetype = "dashed",
      linewidth = 0.8
      
    ) +
    
    geom_point(
      
      data = kpi_data |>
        filter(out_of_control),
      
      color = "red",
      size = 3.5
      
    ) +
    
    labs(
      
      title = "Individuals Control Chart",
      
      subtitle = paste(
        kpi_data$company_name[1],
        kpi_data$process_name[1],
        kpi_data$kpi_name[1],
        sep = " | "
      ),
      
      x = "Measurement date",
      
      y = paste0(
        "Measured value (",
        kpi_data$unit[1],
        ")"
      ),
      
      color = NULL
      
    ) +
    
    scale_color_manual(
      
      values = c(
        "Center line" = "darkgreen",
        "Control limits" = "red",
        "Specification limits" = "darkorange",
        "Target" = "purple"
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
  
  # Add specification limits
  
  if (!is.na(limits$lsl)) {
    
    chart <- chart +
      
      geom_hline(
        
        aes(
          yintercept = limits$lsl,
          color = "Specification limits"
        ),
        
        linetype = "dotted",
        linewidth = 0.9
        
      )
    
  }
  
  if (!is.na(limits$usl)) {
    
    chart <- chart +
      
      geom_hline(
        
        aes(
          yintercept = limits$usl,
          color = "Specification limits"
        ),
        
        linetype = "dotted",
        linewidth = 0.9
        
      )
    
  }
  
  # Add target
  
  if (!is.na(limits$target)) {
    
    chart <- chart +
      
      geom_hline(
        
        aes(
          yintercept = limits$target,
          color = "Target"
        ),
        
        linetype = "dotdash",
        linewidth = 0.8
        
      )
    
  }
  
  # Save chart
  
  output_path <- file.path(
    
    SPC_DIR,
    
    paste0(
      "kpi_",
      selected_kpi,
      "_individual_chart.png"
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
  
  cat("\nChart saved to:", output_path, "\n")
  
  return(invisible(chart))
  
}

# ==========================================
# Calculate Moving Range Control Limits
# ==========================================

calculate_moving_range_limits <- function(result) {
  
  kpi_data <- result$data
  
  limits <- result$limits
  
  # Statistical constants
  
  D3 <- 0
  
  D4 <- 3.267
  
  # Moving Range control limits
  
  mr_center <- limits$mr_bar
  
  mr_ucl <- D4 * mr_center
  
  mr_lcl <- D3 * mr_center
  
  # Detect out-of-control moving ranges
  
  kpi_data <- kpi_data |>
    
    mutate(
      
      mr_out_of_control = (
        
        moving_range > mr_ucl |
          
          moving_range < mr_lcl
        
      )
      
    )
  
  # Store results
  
  limits$mr_center <- mr_center
  
  limits$mr_ucl <- mr_ucl
  
  limits$mr_lcl <- mr_lcl
  
  return(
    
    list(
      
      data = kpi_data,
      
      limits = limits
      
    )
    
  )
  
}

# ==========================================
# Moving Range Chart Summary
# ==========================================

moving_range_summary <- function(result) {
  
  kpi_data <- result$data
  
  limits <- result$limits
  
  total_mr <- sum(
    !is.na(kpi_data$moving_range)
  )
  
  n_ooc <- sum(
    
    kpi_data$mr_out_of_control,
    
    na.rm = TRUE
    
  )
  
  cat("\n")
  cat("=========================================\n")
  cat("QDIS - MOVING RANGE CONTROL CHART\n")
  cat("=========================================\n\n")
  
  cat("Company:", kpi_data$company_name[1], "\n")
  
  cat("Process:", kpi_data$process_name[1], "\n")
  
  cat("KPI:", kpi_data$kpi_name[1], "\n")
  
  cat("\nTotal moving ranges:", total_mr, "\n")
  
  cat(
    
    "\nAverage moving range:",
    
    round(limits$mr_center, 4),
    
    "\n"
    
  )
  
  cat(
    
    "Upper control limit (UCL):",
    
    round(limits$mr_ucl, 4),
    
    "\n"
    
  )
  
  cat(
    
    "Lower control limit (LCL):",
    
    round(limits$mr_lcl, 4),
    
    "\n"
    
  )
  
  cat("\nOut-of-control moving ranges:", n_ooc, "\n")
  
  cat(
    
    "Out-of-control rate:",
    
    round(100 * n_ooc / total_mr, 2),
    
    "%\n"
    
  )
  
  if (n_ooc > 0) {
    
    cat("\nMoving Range violations detected.\n\n")
    
    flagged <- kpi_data |>
      
      mutate(
        
        previous_value = lag(measured_value),
        
        previous_date = lag(measurement_date)
        
      ) |>
      
      filter(mr_out_of_control) |>
      
      select(
        
        previous_date,
        
        measurement_date,
        
        previous_value,
        
        measured_value,
        
        moving_range
        
      )
    
    print(flagged, row.names = FALSE)
    
  } else {
    
    cat("\nNo points outside Moving Range limits.\n")
    
  }
  
}

# ==========================================
# Plot Moving Range Control Chart
# ==========================================

plot_moving_range_chart <- function(result) {
  
  kpi_data <- result$data |>
    
    filter(!is.na(moving_range))
  
  limits <- result$limits
  
  selected_kpi <- kpi_data$kpi_id[1]
  
  chart <- ggplot(
    
    kpi_data,
    
    aes(
      
      x = measurement_date,
      
      y = moving_range
      
    )
    
  ) +
    
    geom_line(
      
      color = "steelblue",
      
      linewidth = 0.7
      
    ) +
    
    geom_point(
      
      color = "steelblue",
      
      size = 1.8
      
    ) +
    
    geom_hline(
      
      aes(
        
        yintercept = limits$mr_center,
        
        color = "Center line"
        
      ),
      
      linewidth = 0.8
      
    ) +
    
    geom_hline(
      
      aes(
        
        yintercept = limits$mr_ucl,
        
        color = "Control limits"
        
      ),
      
      linetype = "dashed",
      
      linewidth = 0.8
      
    ) +
    
    geom_hline(
      
      aes(
        
        yintercept = limits$mr_lcl,
        
        color = "Control limits"
        
      ),
      
      linetype = "dashed",
      
      linewidth = 0.8
      
    ) +
    
    geom_point(
      
      data = kpi_data |>
        
        filter(mr_out_of_control),
      
      color = "red",
      
      size = 3.5
      
    ) +
    
    labs(
      
      title = "Moving Range Control Chart",
      
      subtitle = paste(
        
        kpi_data$company_name[1],
        
        kpi_data$process_name[1],
        
        kpi_data$kpi_name[1],
        
        sep = " | "
        
      ),
      
      x = "Measurement date",
      
      y = paste0(
        
        "Moving range (",
        
        if (kpi_data$unit[1] == "%") {
          
          "percentage points"
          
        } else {
          
          kpi_data$unit[1]
          
        },
        
        ")"
        
      ),
      
      color = NULL
      
    ) +
    
    scale_color_manual(
      
      values = c(
        
        "Center line" = "darkgreen",
        
        "Control limits" = "red"
        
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
  
  output_path <- file.path(
    
    SPC_DIR,
    
    paste0(
      
      "kpi_",
      
      selected_kpi,
      
      "_moving_range_chart.png"
      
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
  
  cat("\nChart saved to:", output_path, "\n")
  
  return(invisible(chart))
  
}

# ==========================================
# Combined I-MR Control Chart
# ==========================================

plot_imr_chart <- function(result) {
  
  individual_chart <- plot_individual_chart(
    result
  )
  
  moving_range_chart <- plot_moving_range_chart(
    result
  )
  
  combined_chart <- (
    
    individual_chart /
      
      moving_range_chart
    
  ) +
    
    plot_annotation(
      
      title = "QDIS - I-MR Control Chart"
      
    )
  
  selected_kpi <- result$data$kpi_id[1]
  
  output_path <- file.path(
    
    SPC_DIR,
    
    paste0(
      
      "kpi_",
      
      selected_kpi,
      
      "_imr_chart.png"
      
    )
    
  )
  
  ggsave(
    
    filename = output_path,
    
    plot = combined_chart,
    
    width = 14,
    
    height = 11,
    
    dpi = 300
    
  )
  
  print(combined_chart)
  
  cat("\nCombined chart saved to:", output_path, "\n")
  
  return(invisible(combined_chart))
  
}


# ==========================================
# Special Cause Detection - Nelson Rules
# ==========================================

detect_special_causes <- function(result) {
  
  kpi_data <- result$data
  limits <- result$limits
  
  values <- kpi_data$measured_value
  n <- length(values)
  
  center <- limits$center_line
  sigma <- limits$sigma_within
  
  if (!is.finite(sigma) || sigma <= 0) {
    
    stop("Invalid within-process standard deviation.")
    
  }
  
  # Initialize rules
  
  rule_1 <- kpi_data$out_of_control
  
  rule_2 <- rep(FALSE, n)
  rule_3 <- rep(FALSE, n)
  rule_4 <- rep(FALSE, n)
  rule_5 <- rep(FALSE, n)
  rule_6 <- rep(FALSE, n)
  rule_7 <- rep(FALSE, n)
  rule_8 <- rep(FALSE, n)
  
  
  # ======================================
  # Rule 2 - Nine points on the same side
  # ======================================
  
  if (n >= 9) {
    
    for (i in 9:n) {
      
      indices <- (i - 8):i
      window <- values[indices]
      
      if (
        all(window > center) ||
        all(window < center)
      ) {
        
        rule_2[indices] <- TRUE
        
      }
      
    }
    
  }
  
  
  # ======================================
  # Rule 3 - Six increasing or decreasing
  # ======================================
  
  if (n >= 6) {
    
    for (i in 6:n) {
      
      indices <- (i - 5):i
      window <- values[indices]
      
      differences <- diff(window)
      
      if (
        all(differences > 0) ||
        all(differences < 0)
      ) {
        
        rule_3[indices] <- TRUE
        
      }
      
    }
    
  }
  
  
  # ======================================
  # Rule 4 - Fourteen alternating points
  # ======================================
  
  if (n >= 14) {
    
    for (i in 14:n) {
      
      indices <- (i - 13):i
      window <- values[indices]
      
      signs <- sign(diff(window))
      
      if (
        all(signs != 0) &&
        all(diff(signs) != 0)
      ) {
        
        rule_4[indices] <- TRUE
        
      }
      
    }
    
  }
  
  
  # ======================================
  # Rule 5 - Two of three beyond 2 sigma
  # ======================================
  
  if (n >= 3) {
    
    for (i in 3:n) {
      
      indices <- (i - 2):i
      window <- values[indices]
      
      upper <- window > center + 2 * sigma
      
      lower <- window < center - 2 * sigma
      
      if (sum(upper) >= 2) {
        
        rule_5[indices[upper]] <- TRUE
        
      }
      
      if (sum(lower) >= 2) {
        
        rule_5[indices[lower]] <- TRUE
        
      }
      
    }
    
  }
  
  
  # ======================================
  # Rule 6 - Four of five beyond 1 sigma
  # ======================================
  
  if (n >= 5) {
    
    for (i in 5:n) {
      
      indices <- (i - 4):i
      window <- values[indices]
      
      upper <- window > center + sigma
      
      lower <- window < center - sigma
      
      if (sum(upper) >= 4) {
        
        rule_6[indices[upper]] <- TRUE
        
      }
      
      if (sum(lower) >= 4) {
        
        rule_6[indices[lower]] <- TRUE
        
      }
      
    }
    
  }
  
  
  # ======================================
  # Rule 7 - Fifteen points within 1 sigma
  # ======================================
  
  if (n >= 15) {
    
    for (i in 15:n) {
      
      indices <- (i - 14):i
      window <- values[indices]
      
      if (
        all(abs(window - center) < sigma)
      ) {
        
        rule_7[indices] <- TRUE
        
      }
      
    }
    
  }
  
  
  # ======================================
  # Rule 8 - Eight points outside 1 sigma
  # ======================================
  
  if (n >= 8) {
    
    for (i in 8:n) {
      
      indices <- (i - 7):i
      window <- values[indices]
      
      outside_zone_c <- all(
        abs(window - center) > sigma
      )
      
      both_sides <- (
        any(window > center) &&
          any(window < center)
      )
      
      if (outside_zone_c && both_sides) {
        
        rule_8[indices] <- TRUE
        
      }
      
    }
    
  }
  
  
  # ======================================
  # Store all Nelson Rules
  # ======================================
  
  kpi_data$nelson_rule_1 <- rule_1
  kpi_data$nelson_rule_2 <- rule_2
  kpi_data$nelson_rule_3 <- rule_3
  kpi_data$nelson_rule_4 <- rule_4
  kpi_data$nelson_rule_5 <- rule_5
  kpi_data$nelson_rule_6 <- rule_6
  kpi_data$nelson_rule_7 <- rule_7
  kpi_data$nelson_rule_8 <- rule_8
  
  kpi_data$special_cause_signal <- (
    
    rule_1 |
      rule_2 |
      rule_3 |
      rule_4 |
      rule_5 |
      rule_6 |
      rule_7 |
      rule_8
    
  )
  
  result$data <- kpi_data
  
  return(result)
  
}

  
  
# ==========================================
# Special Cause Summary - All Nelson Rules
# ==========================================

special_cause_summary <- function(result) {
  
  kpi_data <- result$data
  
  rule_columns <- paste0(
    "nelson_rule_",
    1:8
  )
  
  flagged_counts <- colSums(
    kpi_data[, rule_columns],
    na.rm = TRUE
  )
  
  summary_df <- data.frame(
    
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
    
    Flagged_Points = as.integer(
      flagged_counts
    )
    
  )
  
  summary_df$Result <- ifelse(
    
    summary_df$Flagged_Points > 0,
    
    "REVIEW",
    
    "NO SIGNAL"
    
  )
  
  total_flagged <- sum(
    kpi_data$special_cause_signal
  )
  
  total_rule_flags <- sum(
    summary_df$Flagged_Points
  )
  
  cat("\n")
  cat("=========================================\n")
  cat("QDIS - SPECIAL CAUSE DETECTION\n")
  cat("=========================================\n\n")
  
  cat("Company:", kpi_data$company_name[1], "\n")
  cat("Process:", kpi_data$process_name[1], "\n")
  cat("KPI:", kpi_data$kpi_name[1], "\n")
  
  cat("\nTotal measurements:", nrow(kpi_data), "\n")
  cat("Nelson Rules evaluated: 8\n\n")
  
  print(summary_df, row.names = FALSE)
  
  cat(
    
    "\nRules requiring review:",
    
    sum(summary_df$Result == "REVIEW"),
    
    "\n"
    
  )
  
  cat(
    
    "Total point-rule flags:",
    
    total_rule_flags,
    
    "\n"
    
  )
  
  cat(
    
    "Unique flagged measurements:",
    
    total_flagged,
    
    "\n"
    
  )
  
  cat(
    
    "Flagged measurement rate:",
    
    round(
      100 * total_flagged / nrow(kpi_data),
      2
    ),
    
    "%\n"
    
  )
  
  if (total_flagged > 0) {
    
    cat("\nStatistical signals detected.\n")
    cat("Further investigation recommended.\n\n")
    
    flagged <- kpi_data |>
      
      filter(special_cause_signal) |>
      
      select(
        
        measurement_date,
        
        measured_value,
        
        all_of(rule_columns)
        
      )
    
    print(flagged, row.names = FALSE)
    
  } else {
    
    cat("\nNo signals detected by the Nelson Rules.\n")
    
  }
  
  return(invisible(summary_df))
  
}



# ==========================================
# Advanced Nelson Control Chart
# ==========================================

plot_nelson_chart <- function(result) {
  
  kpi_data <- result$data
  limits <- result$limits
  
  center <- limits$center_line
  sigma <- limits$sigma_within
  
  selected_kpi <- kpi_data$kpi_id[1]
  
  rule_columns <- paste0(
    "nelson_rule_", 1:8
  )
  
  # Identify active Nelson Rules
  
  kpi_data$nelson_labels <- apply(
    kpi_data[, rule_columns],
    1,
    function(row) {
      
      active_rules <- which(row)
      
      if (length(active_rules) == 0) {
        return("")
      }
      
      paste0(
        "R",
        active_rules,
        collapse = ", "
      )
      
    }
  )
  
  # Define statistical zones
  
  zones <- data.frame(
    
    ymin = center + sigma * c(
      -3, -2, -1, 0, 1, 2
    ),
    
    ymax = center + sigma * c(
      -2, -1, 0, 1, 2, 3
    ),
    
    Zone = c(
      "Zone A",
      "Zone B",
      "Zone C",
      "Zone C",
      "Zone B",
      "Zone A"
    )
    
  )
  
  # Classify measurements
  
  kpi_data <- kpi_data |>
    
    mutate(
      
      Signal = case_when(
        
        nelson_rule_1 ~ "Beyond control limits",
        
        special_cause_signal ~ "Nelson signal",
        
        TRUE ~ "No signal"
        
      )
      
    )
  
  # Create chart
  
  chart <- ggplot(
    
    kpi_data,
    
    aes(
      x = measurement_date,
      y = measured_value
    )
    
  ) +
    
    geom_rect(
      
      data = zones,
      
      aes(
        ymin = ymin,
        ymax = ymax,
        fill = Zone
      ),
      
      xmin = min(kpi_data$measurement_date),
      xmax = max(kpi_data$measurement_date),
      
      inherit.aes = FALSE,
      
      alpha = 0.15
      
    ) +
    
    geom_hline(
      
      yintercept = center,
      
      color = "darkgreen",
      
      linewidth = 0.9
      
    ) +
    
    geom_hline(
      
      yintercept = center + sigma * c(-3, 3),
      
      color = "red",
      
      linetype = "dashed",
      
      linewidth = 0.8
      
    ) +
    
    geom_hline(
      
      yintercept = center + sigma * c(
        -2, -1, 1, 2
      ),
      
      color = "grey50",
      
      linetype = "dotted",
      
      linewidth = 0.5
      
    ) +
    
    geom_line(
      
      color = "steelblue",
      
      linewidth = 0.6
      
    ) +
    
    geom_point(
      
      aes(color = Signal),
      
      size = 2.5
      
    ) +
    
    geom_text(
      
      data = kpi_data |>
        filter(special_cause_signal),
      
      aes(label = nelson_labels),
      
      vjust = -0.9,
      
      size = 2.7,
      
      check_overlap = TRUE
      
    ) +
    
    scale_fill_manual(
      
      values = c(
        
        "Zone A" = "#ef4444",
        
        "Zone B" = "#f59e0b",
        
        "Zone C" = "#22c55e"
        
      )
      
    ) +
    
    scale_color_manual(
      
      values = c(
        
        "Beyond control limits" = "red",
        
        "Nelson signal" = "darkorange",
        
        "No signal" = "steelblue"
        
      )
      
    ) +
    
    labs(
      
      title = "QDIS - Advanced Nelson Control Chart",
      
      subtitle = paste(
        
        kpi_data$company_name[1],
        
        kpi_data$process_name[1],
        
        kpi_data$kpi_name[1],
        
        sep = " | "
        
      ),
      
      x = "Measurement date",
      
      y = paste0(
        "Measured value (",
        kpi_data$unit[1],
        ")"
      ),
      
      color = "Statistical signals",
      
      fill = "Control zones",
      
      caption = paste(
        
        "Unique flagged measurements:",
        
        sum(kpi_data$special_cause_signal),
        
        "| Nelson Rules: 8"
        
      )
      
    ) +
    
    theme_minimal(base_size = 12) +
    
    theme(
      
      plot.title = element_text(
        face = "bold",
        size = 18
      ),
      
      legend.position = "bottom",
      
      legend.box = "vertical"
      
    )
  
  # Save chart
  
  output_path <- file.path(
    
    SPC_DIR,
    
    paste0(
      "kpi_",
      selected_kpi,
      "_nelson_chart.png"
    )
    
  )
  
  ggsave(
    
    filename = output_path,
    
    plot = chart,
    
    width = 16,
    
    height = 8,
    
    dpi = 300
    
  )
  
  print(chart)
  
  cat(
    "\nNelson chart saved to:",
    output_path,
    "\n"
  )
  
  return(invisible(chart))
  
}
