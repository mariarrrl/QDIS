
# ==========================================
# QDIS - Normality Analysis
# ==========================================

source("R/spc_analysis.R")

library(moments)


# ==========================================
# Report directory
# ==========================================

NORMALITY_DIR <- file.path(
  "reports",
  "normality"
)

dir.create(
  NORMALITY_DIR,
  recursive = TRUE,
  showWarnings = FALSE
)


# ==========================================
# Calculate Normality Statistics
# ==========================================

calculate_normality <- function(kpi_data,
                                alpha = 0.05) {
  
  values <- kpi_data$measured_value
  
  n <- length(values)
  
  if (any(!is.finite(values))) {
    stop("Invalid numerical measurements.")
  }
  
  if (n < 3 || n > 5000) {
    stop("Shapiro-Wilk requires 3 to 5000 observations.")
  }
  
  if (sd(values) == 0) {
    stop("Normality test cannot evaluate constant data.")
  }
  
  if (!is.finite(alpha) || alpha <= 0 || alpha >= 1) {
    stop("Invalid significance level.")
  }
  
  # Descriptive statistics
  
  mean_value <- mean(values)
  
  median_value <- median(values)
  
  std_dev <- sd(values)
  
  skewness_value <- moments::skewness(values)
  
  kurtosis_value <- moments::kurtosis(values)
  
  excess_kurtosis <- kurtosis_value - 3
  
  # Shapiro-Wilk test
  
  shapiro_result <- shapiro.test(values)
  
  W <- as.numeric(
    shapiro_result$statistic
  )
  
  p_value <- shapiro_result$p.value
  
  # Statistical decision
  
  decision <- ifelse(
    
    p_value <= alpha,
    
    "Reject H0",
    
    "Fail to reject H0"
    
  )
  
  conclusion <- ifelse(
    
    p_value <= alpha,
    
    "Evidence of non-normality",
    
    "Insufficient evidence of non-normality"
    
  )
  
  statistics <- list(
    
    n = n,
    mean = mean_value,
    median = median_value,
    sd = std_dev,
    skewness = skewness_value,
    kurtosis = kurtosis_value,
    excess_kurtosis = excess_kurtosis,
    W = W,
    p_value = p_value,
    alpha = alpha,
    decision = decision,
    conclusion = conclusion
    
  )
  
  return(
    
    list(
      data = kpi_data,
      statistics = statistics
    )
    
  )
  
}


# ==========================================
# Normality Summary
# ==========================================

normality_summary <- function(result) {
  
  kpi_data <- result$data
  
  stats <- result$statistics
  
  cat("\n")
  cat("=========================================\n")
  cat("QDIS - NORMALITY ANALYSIS\n")
  cat("=========================================\n\n")
  
  cat("Company:", kpi_data$company_name[1], "\n")
  cat("Process:", kpi_data$process_name[1], "\n")
  cat("KPI:", kpi_data$kpi_name[1], "\n")
  
  cat("\nMeasurements:", stats$n, "\n")
  
  cat("\nMean:", round(stats$mean, 4), "\n")
  
  cat("Median:", round(stats$median, 4), "\n")
  
  cat(
    "Standard deviation:",
    round(stats$sd, 4), "\n"
  )
  
  cat(
    "Skewness:",
    round(stats$skewness, 4), "\n"
  )
  
  cat(
    "Pearson kurtosis:",
    round(stats$kurtosis, 4), "\n"
  )
  
  cat(
    "Excess kurtosis:",
    round(stats$excess_kurtosis, 4), "\n"
  )
  
  cat("\n--- Shapiro-Wilk Test ---\n")
  
  cat(
    "\nW statistic:",
    round(stats$W, 6), "\n"
  )
  
  cat(
    "P-value:",
    format.pval(stats$p_value, digits = 6),
    "\n"
  )
  
  cat("Alpha:", stats$alpha, "\n")
  
  cat("\nDecision:", stats$decision, "\n")
  
  cat("Conclusion:", stats$conclusion, "\n")
  
  return(invisible(stats))
  
}


# ==========================================
# Normality Plots
# ==========================================

plot_normality <- function(result) {
  
  kpi_data <- result$data
  
  stats <- result$statistics
  
  selected_kpi <- kpi_data$kpi_id[1]
  
  # Histogram
  
  histogram <- ggplot(
    
    kpi_data,
    
    aes(x = measured_value)
    
  ) +
    
    geom_histogram(
      
      aes(y = after_stat(density)),
      
      bins = 15,
      
      fill = "steelblue",
      
      color = "white",
      
      alpha = 0.7
      
    ) +
    
    stat_function(
      
      fun = dnorm,
      
      args = list(
        mean = stats$mean,
        sd = stats$sd
      ),
      
      color = "red",
      
      linewidth = 1.1
      
    ) +
    
    geom_vline(
      
      xintercept = stats$mean,
      
      color = "darkgreen",
      
      linetype = "dashed",
      
      linewidth = 0.9
      
    ) +
    
    labs(
      
      title = "Histogram & Normal Distribution",
      
      x = paste0(
        "Measured value (",
        kpi_data$unit[1],
        ")"
      ),
      
      y = "Density"
      
    ) +
    
    theme_minimal(base_size = 12)
  
  # Q-Q plot
  
  qq_chart <- ggplot(
    
    kpi_data,
    
    aes(sample = measured_value)
    
  ) +
    
    stat_qq(
      
      color = "steelblue",
      
      size = 2
      
    ) +
    
    stat_qq_line(
      
      color = "red",
      
      linewidth = 0.9
      
    ) +
    
    labs(
      
      title = "Normal Q-Q Plot",
      
      x = "Theoretical quantiles",
      
      y = "Sample quantiles"
      
    ) +
    
    theme_minimal(base_size = 12)
  
  # Combine plots
  
  combined_chart <- (
    
    histogram | qq_chart
    
  ) +
    
    plot_annotation(
      
      title = "QDIS - Normality Analysis",
      
      subtitle = paste(
        
        kpi_data$company_name[1],
        
        kpi_data$process_name[1],
        
        kpi_data$kpi_name[1],
        
        sep = " | "
        
      ),
      
      caption = paste(
        
        "Shapiro-Wilk p-value:",
        
        format.pval(
          stats$p_value,
          digits = 6
        ),
        
        "|",
        
        stats$conclusion
        
      )
      
    )
  
  output_path <- file.path(
    
    NORMALITY_DIR,
    
    paste0(
      "kpi_",
      selected_kpi,
      "_normality.png"
    )
    
  )
  
  ggsave(
    
    filename = output_path,
    
    plot = combined_chart,
    
    width = 14,
    
    height = 7,
    
    dpi = 300
    
  )
  
  print(combined_chart)
  
  cat(
    "\nNormality chart saved to:",
    output_path,
    "\n"
  )
  
  return(invisible(combined_chart))
  
}
