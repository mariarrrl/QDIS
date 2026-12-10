
PRAGMA foreign_keys = ON;

-- 1. COMPANIES
CREATE TABLE IF NOT EXISTS companies (
    company_id INTEGER PRIMARY KEY,
    company_name TEXT NOT NULL,
    industry TEXT NOT NULL,
    country TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

-- 2. DEPARTMENTS
CREATE TABLE IF NOT EXISTS departments (
    department_id INTEGER PRIMARY KEY,
    company_id INTEGER NOT NULL,
    department_name TEXT NOT NULL,
    FOREIGN KEY (company_id)
        REFERENCES companies(company_id),
    UNIQUE (company_id, department_name)
);

-- 3. PROCESSES
CREATE TABLE IF NOT EXISTS processes (
    process_id INTEGER PRIMARY KEY,
    department_id INTEGER NOT NULL,
    process_name TEXT NOT NULL,
    description TEXT,
    FOREIGN KEY (department_id)
        REFERENCES departments(department_id)
);

-- 4. KEY PERFORMANCE INDICATORS
CREATE TABLE IF NOT EXISTS kpis (
    kpi_id INTEGER PRIMARY KEY,
    process_id INTEGER NOT NULL,
    kpi_name TEXT NOT NULL,
    unit TEXT NOT NULL,
    target_value REAL,
    lower_spec_limit REAL,
    upper_spec_limit REAL,
    direction TEXT NOT NULL CHECK (
        direction IN ('higher', 'lower', 'range')
    ),
    CHECK (
        lower_spec_limit IS NULL
        OR upper_spec_limit IS NULL
        OR lower_spec_limit <= upper_spec_limit
    ),
    FOREIGN KEY (process_id)
        REFERENCES processes(process_id)
);

-- 5. MEASUREMENTS
CREATE TABLE IF NOT EXISTS measurements (
    measurement_id INTEGER PRIMARY KEY,
    kpi_id INTEGER NOT NULL,
    measurement_date TEXT NOT NULL,
    measured_value REAL NOT NULL,
    notes TEXT,
    FOREIGN KEY (kpi_id)
        REFERENCES kpis(kpi_id)
);

-- 6. NON-CONFORMITIES
CREATE TABLE IF NOT EXISTS non_conformities (
    nc_id INTEGER PRIMARY KEY,
    process_id INTEGER NOT NULL,
    detected_date TEXT NOT NULL,
    description TEXT NOT NULL,
    root_cause TEXT,
    severity TEXT NOT NULL CHECK (
        severity IN ('Low', 'Medium', 'High', 'Critical')
    ),
    status TEXT NOT NULL DEFAULT 'Open' CHECK (
        status IN ('Open', 'In Progress', 'Closed')
    ),
    closed_date TEXT,
    cost REAL DEFAULT 0 CHECK (cost >= 0),
    FOREIGN KEY (process_id)
        REFERENCES processes(process_id)
);

-- 7. CORRECTIVE AND PREVENTIVE ACTIONS
CREATE TABLE IF NOT EXISTS capa (
    capa_id INTEGER PRIMARY KEY,
    nc_id INTEGER NOT NULL,
    action_type TEXT NOT NULL CHECK (
        action_type IN ('Corrective', 'Preventive')
    ),
    description TEXT NOT NULL,
    responsible TEXT,
    opened_date TEXT NOT NULL,
    due_date TEXT NOT NULL,
    closed_date TEXT,
    status TEXT DEFAULT 'Open' CHECK (
        status IN ('Open', 'In Progress', 'Closed')
    ),
    FOREIGN KEY (nc_id)
        REFERENCES non_conformities(nc_id)
);

-- 8. RISK MANAGEMENT
CREATE TABLE IF NOT EXISTS risks (
    risk_id INTEGER PRIMARY KEY,
    process_id INTEGER NOT NULL,
    description TEXT NOT NULL,
    severity INTEGER NOT NULL CHECK (
        severity BETWEEN 1 AND 10
    ),
    occurrence INTEGER NOT NULL CHECK (
        occurrence BETWEEN 1 AND 10
    ),
    detection INTEGER NOT NULL CHECK (
        detection BETWEEN 1 AND 10
    ),
    rpn INTEGER GENERATED ALWAYS AS (
        severity * occurrence * detection
    ) STORED,
    mitigation_action TEXT,
    FOREIGN KEY (process_id)
        REFERENCES processes(process_id)
);
