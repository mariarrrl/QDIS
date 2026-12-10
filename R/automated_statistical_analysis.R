
# ==========================================
# QDIS - Automated Statistical Analysis
# ==========================================

source("R/capability_analysis.R")


# ==========================================
# Report directory
# ==========================================

STATISTICAL_DIR <- file.path(
  "reports",
  "statistical_analysis"
)

dir.create(
  STATISTICAL_DIR,
  recursive = TRUE,
  showWarnings = FALSE
)


# ==========================================
# Analyze a single KPI
# ==========================================

analyze_single_kpi <- function(
    spc_data,
    selected_kpi
) {
  
  # Prepare KPI data
  
  kpi_data <- get_kpi_data(
    spc_data,
    selected_kpi
  )
  
  # Statistical Process Control
  
  spc_result <- calculate_individual_limits(
    kpi_data
  )
  
  spc_result <- calculate_moving_range_limits(
    spc_result
  )
  
  spc_result <- detect_special_causes(
    spc_result
  )
  
  # Normality analysis
  
  normality_result <- calculate_normality(
    kpi_data
  )
  
  # Process capability
  
  capability_result <- calculate_capability(
    spc_result,
    normality_result
  )
  
  # Process performance
  
  performance_result <- calculate_performance(
    capability_result
  )
  
  # Extract results
  
  limits <- spc_result$limits
  
  spc <- spc_result$data
  
  normality <- normality_result$statistics
  
  stats <- performance_result$statistics
  
  # Build KPI summary
  
  summary_df <- data.frame(
    
    KPI_ID = selected_kpi,
    
    Company = kpi_data$company_name[1],
    
    Industry = kpi_data$industry[1],
    
    Department = kpi_data$department_name[1],
    
    Process = kpi_data$process_name[1],
    
    KPI = kpi_data$kpi_name[1],
    
    Unit = kpi_data$unit[1],
    
    Direction = kpi_data$direction[1],
    
    Measurements = stats$n,
    
    Mean = stats$mean,
    
    Median = normality$median,
    
    Target = stats$target,
    
    LSL = stats$lsl,
    
    USL = stats$usl,
    
    Sigma_Within = stats$sigma_within,
    
    Sigma_Overall = stats$sigma_overall,
    
    Sigma_Ratio = stats$sigma_ratio,
    
    CL = limits$center_line,
    
    UCL = limits$ucl,
    
    LCL = limits$lcl,
    
    Average_MR = limits$mr_bar,
    
    MR_UCL = limits$mr_ucl,
    
    MR_LCL = limits$mr_lcl,
    
    Individual_OOC = sum(
      spc$out_of_control
    ),
    
    MR_OOC = sum(
      spc$mr_out_of_control,
      na.rm = TRUE
    ),
    
    Nelson_R1 = sum(spc$nelson_rule_1),
    
    Nelson_R2 = sum(spc$nelson_rule_2),
    
    Nelson_R3 = sum(spc$nelson_rule_3),
    
    Nelson_R4 = sum(spc$nelson_rule_4),
    
    Nelson_R5 = sum(spc$nelson_rule_5),
    
    Nelson_R6 = sum(spc$nelson_rule_6),
    
    Nelson_R7 = sum(spc$nelson_rule_7),
    
    Nelson_R8 = sum(spc$nelson_rule_8),
    
    Nelson_Flagged = sum(
      spc$special_cause_signal
    ),
    
    Skewness = normality$skewness,
    
    Kurtosis = normality$kurtosis,
    
    Shapiro_W = normality$W,
    
    Shapiro_P_Value = normality$p_value,
    
    Cp = stats$cp,
    
    Cpu = stats$cpu,
    
    Cpl = stats$cpl,
    
    Cpk = stats$cpk,
    
    Pp = stats$pp,
    
    Ppu = stats$ppu,
    
    Ppl = stats$ppl,
    
    Ppk = stats$ppk,
    
    Below_LSL = stats$below_lsl,
    
    Above_USL = stats$above_usl,
    
    OOS_Count = stats$observed_oos,
    
    OOS_Rate = stats$observed_oos_rate,
    
    Conformity = stats$observed_conformity,
    
    Stability = stats$stability,
    
    Normality = stats$normality,
    
    Capability_Classification =
      stats$classification,
    
    Performance_Classification =
      stats$performance_classification,
    
    Interpretation = stats$interpretation,
    
    Warnings = paste(
      stats$warnings,
      collapse = "; "
    ),
    
    stringsAsFactors = FALSE
    
  )
  
  return(summary_df)
  
}

# ==========================================
# Analyze all KPIs
# ==========================================

analyze_all_kpis <- function(spc_data) {
  
  kpi_ids <- sort(
    unique(spc_data$kpi_id)
  )
  
  total_kpis <- length(kpi_ids)
  
  results <- vector(
    "list",
    total_kpis
  )
  
  errors <- list()
  
  cat("\n")
  cat("=========================================\n")
  cat("QDIS - AUTOMATED STATISTICAL ANALYSIS\n")
  cat("=========================================\n\n")
  
  cat("Total KPIs:", total_kpis, "\n\n")
  
  # Start timer
  
  start_time <- Sys.time()
  
  # Loop over all KPIs
  
  for (i in seq_along(kpi_ids)) {
    
    selected_kpi <- kpi_ids[i]
    
    cat(
      sprintf(
        "[%03d/%03d] Analyzing KPI %s ... ",
        i,
        total_kpis,
        selected_kpi
      )
    )
    
    analysis <- tryCatch(
      
      {
        
        analyze_single_kpi(
          spc_data,
          selected_kpi
        )
        
      },
      
      error = function(e) {
        
        errors[[length(errors) + 1]] <<-
          data.frame(
            
            KPI_ID = selected_kpi,
            
            Error = conditionMessage(e)
            
          )
        
        return(NULL)
        
      }
      
    )
    
    if (is.null(analysis)) {
      
      cat("FAILED\n")
      
    } else {
      
      results[[i]] <- analysis
      
      cat("OK\n")
      
    }
    
  }
  
  # Combine successful analyses
  
  results_df <- bind_rows(results)
  
  errors_df <- if (length(errors) > 0) {
    
    bind_rows(errors)
    
  } else {
    
    data.frame(
      
      KPI_ID = integer(),
      
      Error = character()
      
    )
    
  }
  
  # Execution time
  
  elapsed_time <- as.numeric(
    
    difftime(
      Sys.time(),
      start_time,
      units = "secs"
    )
    
  )
  
  cat("\n")
  cat("=========================================\n")
  cat("QDIS - EXECUTION SUMMARY\n")
  cat("=========================================\n\n")
  
  cat("Total KPIs:", total_kpis, "\n")
  
  cat(
    "Successfully analyzed:",
    nrow(results_df),
    "\n"
  )
  
  cat(
    "Failed analyses:",
    nrow(errors_df),
    "\n"
  )
  
  cat(
    "Execution time:",
    round(elapsed_time, 2),
    "seconds\n"
  )
  
  return(
    
    list(
      
      results = results_df,
      
      errors = errors_df,
      
      elapsed_time = elapsed_time,
      
      total_kpis = total_kpis
      
    )
    
  )
  
}

# ==========================================
# Export statistical results
# ==========================================

export_statistical_results <- function(
    batch_result
) {
  
  results_path <- file.path(
    
    STATISTICAL_DIR,
    
    "all_kpi_statistical_results.csv"
    
  )
  
  errors_path <- file.path(
    
    STATISTICAL_DIR,
    
    "statistical_analysis_errors.csv"
    
  )
  
  write.csv(
    
    batch_result$results,
    
    results_path,
    
    row.names = FALSE,
    
    fileEncoding = "UTF-8",
    
    na = ""
    
  )
  
  write.csv(
    
    batch_result$errors,
    
    errors_path,
    
    row.names = FALSE,
    
    fileEncoding = "UTF-8",
    
    na = ""
    
  )
  
  cat("\nStatistical results exported:\n")
  
  cat(results_path, "\n")
  
  cat("\nError log exported:\n")
  
  cat(errors_path, "\n")
  
}
