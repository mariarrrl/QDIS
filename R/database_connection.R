
# ==========================================
# QDIS - Database Connection
# ==========================================

library(DBI)
library(RSQLite)


# ==========================================
# Database path
# ==========================================

DB_PATH <- file.path(
  "database",
  "qdis.db"
)


# ==========================================
# Connect to database
# ==========================================

connect_database <- function() {
  
  if (!file.exists(DB_PATH)) {
    
    stop("QDIS database not found.")
    
  }
  
  connection <- dbConnect(
    SQLite(),
    dbname = DB_PATH,
    flags = RSQLite::SQLITE_RO
  )
  
  return(connection)
  
}


# ==========================================
# Load database tables
# ==========================================

load_data <- function() {
  
  connection <- connect_database()
  
  on.exit(dbDisconnect(connection))
  
  tables <- c(
    "companies",
    "departments",
    "processes",
    "kpis",
    "measurements",
    "non_conformities",
    "capa",
    "risks"
  )
  
  data <- list()
  
  for (table in tables) {
    
    data[[table]] <- dbReadTable(
      connection,
      table
    )
    
  }
  
  return(data)
  
}


# ==========================================
# Database overview
# ==========================================

database_overview <- function(data) {
  
  overview <- data.frame(
    
    Table = names(data),
    
    Rows = sapply(data, nrow),
    
    Columns = sapply(data, ncol),
    
    row.names = NULL
    
  )
  
  return(overview)
  
}


# ==========================================
# Test database connection
# ==========================================

test_connection <- function() {
  
  data <- load_data()
  
  overview <- database_overview(data)
  
  cat("\n")
  cat("=========================================\n")
  cat("QDIS - R DATABASE CONNECTION\n")
  cat("=========================================\n\n")
  
  print(overview, row.names = FALSE)
  
  cat("\nTotal tables:", length(data))
  cat("\nTotal records:", sum(overview$Rows))
  cat("\nTotal columns:", sum(overview$Columns))
  
  cat("\n\nDatabase connection successful.\n")
  
  return(invisible(overview))
  
}
