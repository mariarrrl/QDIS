
import sqlite3
from pathlib import Path
import random
from datetime import date, timedelta

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "database" / "qdis.db"


def generate_companies():

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")

    companies = [
        (1, "Pharma Solutions", "Pharmaceutical", "Italy"),
        (2, "AutoTech", "Automotive", "Germany"),
        (3, "Global Logistics", "Logistics", "Spain"),
        (4, "Food Quality", "Food", "France"),
        (5, "Digital Solutions", "Technology", "Italy")
    ]

    try:
        conn.executemany("""
            INSERT INTO companies (
                company_id,
                company_name,
                industry,
                country
            )
            VALUES (?, ?, ?, ?)
            ON CONFLICT(company_id) DO NOTHING
        """, companies)

        conn.commit()

        results = conn.execute("""
            SELECT company_id, company_name, industry, country
            FROM companies
            ORDER BY company_id
        """).fetchall()

        print("QDIS - Company Data")
        print("-" * 50)

        for row in results:
            print(row)

        print(f"\nTotal companies: {len(results)}")

    except sqlite3.Error:
        conn.rollback()
        raise

    finally:
        conn.close()


def generate_departments():

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")

    departments_by_company = {
        1: [
            "Quality Assurance",
            "Quality Control",
            "Production",
            "Validation",
            "Maintenance"
        ],
        2: [
            "Production",
            "Quality",
            "Engineering",
            "Logistics",
            "Maintenance"
        ],
        3: [
            "Transport",
            "Warehouse",
            "Operations",
            "Customer Service",
            "Quality"
        ],
        4: [
            "Food Safety",
            "Production",
            "Packaging",
            "Quality Control",
            "Logistics"
        ],
        5: [
            "IT",
            "Development",
            "Customer Support",
            "Operations",
            "Quality"
        ]
    }

    departments = []

    for company_id, names in departments_by_company.items():

        for name in names:

            departments.append((company_id, name))

    try:

        conn.executemany("""
            INSERT INTO departments (
                company_id,
                department_name
            )
            VALUES (?, ?)
            ON CONFLICT(company_id, department_name)
            DO NOTHING
        """, departments)

        conn.commit()

        results = conn.execute("""
            SELECT
                c.company_name,
                d.department_name
            FROM departments d
            INNER JOIN companies c
                ON d.company_id = c.company_id
            ORDER BY c.company_id, d.department_id
        """).fetchall()

        print("\nQDIS - Department Data")
        print("-" * 50)

        for company, department in results:
            print(f"{company} | {department}")

        print(f"\nTotal departments: {len(results)}")

    except sqlite3.Error:
        conn.rollback()
        raise

    finally:
        conn.close()


def generate_processes():

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")

    processes_by_department = {

        # Pharma Solutions
        (1, "Quality Assurance"): [
            "Document Control", "Internal Audits"
        ],
        (1, "Quality Control"): [
            "Laboratory Testing", "Sample Management"
        ],
        (1, "Production"): [
            "Manufacturing", "Batch Processing"
        ],
        (1, "Validation"): [
            "Equipment Qualification", "Process Validation"
        ],
        (1, "Maintenance"): [
            "Preventive Maintenance", "Corrective Maintenance"
        ],

        # AutoTech
        (2, "Production"): [
            "Assembly", "Welding"
        ],
        (2, "Quality"): [
            "Product Inspection", "Defect Management"
        ],
        (2, "Engineering"): [
            "Product Design", "Process Engineering"
        ],
        (2, "Logistics"): [
            "Inventory Management", "Distribution"
        ],
        (2, "Maintenance"): [
            "Equipment Inspection", "Machine Repair"
        ],

        # Global Logistics
        (3, "Transport"): [
            "Route Planning", "Delivery Management"
        ],
        (3, "Warehouse"): [
            "Goods Reception", "Order Picking"
        ],
        (3, "Operations"): [
            "Order Processing", "Resource Planning"
        ],
        (3, "Customer Service"): [
            "Complaint Handling", "Customer Support"
        ],
        (3, "Quality"): [
            "Service Audits", "Incident Management"
        ],

        # Food Quality
        (4, "Food Safety"): [
            "Hygiene Control", "Contamination Control"
        ],
        (4, "Production"): [
            "Food Processing", "Mixing"
        ],
        (4, "Packaging"): [
            "Product Packaging", "Label Verification"
        ],
        (4, "Quality Control"): [
            "Product Testing", "Temperature Control"
        ],
        (4, "Logistics"): [
            "Storage Management", "Cold Chain"
        ],

        # Digital Solutions
        (5, "IT"): [
            "System Monitoring", "Cybersecurity"
        ],
        (5, "Development"): [
            "Software Development", "Software Testing"
        ],
        (5, "Customer Support"): [
            "Ticket Management", "Issue Resolution"
        ],
        (5, "Operations"): [
            "Service Delivery", "Capacity Planning"
        ],
        (5, "Quality"): [
            "Software Audits", "Quality Assurance"
        ]
    }

    try:

        for (company_id, department_name), names in \
                processes_by_department.items():

            department = conn.execute("""
                SELECT department_id
                FROM departments
                WHERE company_id = ?
                AND department_name = ?
            """, (company_id, department_name)).fetchone()

            if department is None:
                raise ValueError(
                    f"Department not found: "
                    f"{company_id} - {department_name}"
                )

            department_id = department[0]

            for process_name in names:

                conn.execute("""
                    INSERT INTO processes (
                        department_id,
                        process_name
                    )
                    SELECT ?, ?
                    WHERE NOT EXISTS (
                        SELECT 1
                        FROM processes
                        WHERE department_id = ?
                        AND process_name = ?
                    )
                """, (
                    department_id,
                    process_name,
                    department_id,
                    process_name
                ))

        conn.commit()

        results = conn.execute("""
            SELECT
                c.company_name,
                d.department_name,
                p.process_name
            FROM processes p
            INNER JOIN departments d
                ON p.department_id = d.department_id
            INNER JOIN companies c
                ON d.company_id = c.company_id
            ORDER BY c.company_id, d.department_id
        """).fetchall()

        print("\nQDIS - Process Data")
        print("-" * 70)

        for company, department, process in results:
            print(f"{company} | {department} | {process}")

        print(f"\nTotal processes: {len(results)}")

    except (sqlite3.Error, ValueError):
        conn.rollback()
        raise

    finally:
        conn.close()



def generate_kpis():

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")

    # Process-specific indicators
    # Name, unit, target, LSL, USL, direction

    specific_kpis = {

        "Document Control": (
            "Document error rate", "%", 2, 0, 5, "lower"
        ),

        "Internal Audits": (
            "Audit compliance", "%", 95, 90, 100, "higher"
        ),

        "Laboratory Testing": (
            "Test pass rate", "%", 98, 95, 100, "higher"
        ),

        "Manufacturing": (
            "Defect rate", "%", 2, 0, 5, "lower"
        ),

        "Batch Processing": (
            "Batch acceptance rate", "%", 98, 95, 100, "higher"
        ),

        "Assembly": (
            "First pass yield", "%", 98, 95, 100, "higher"
        ),

        "Welding": (
            "Welding defect rate", "%", 1, 0, 3, "lower"
        ),

        "Product Inspection": (
            "Inspection pass rate", "%", 98, 95, 100, "higher"
        ),

        "Delivery Management": (
            "On-time delivery", "%", 98, 95, 100, "higher"
        ),

        "Order Picking": (
            "Picking accuracy", "%", 99, 95, 100, "higher"
        ),

        "Complaint Handling": (
            "Resolution time", "hours", 24, 0, 48, "lower"
        ),

        "Customer Support": (
            "Customer satisfaction", "%", 95, 85, 100, "higher"
        ),

        "Temperature Control": (
            "Storage temperature", "C", 22, 18, 25, "range"
        ),

        "Cold Chain": (
            "Refrigeration temperature", "C", 4, 2, 8, "range"
        ),

        "Label Verification": (
            "Label error rate", "%", 1, 0, 3, "lower"
        ),

        "System Monitoring": (
            "System availability", "%", 99.9, 99, 100, "higher"
        ),

        "Cybersecurity": (
            "Security response time", "hours", 4, 0, 12, "lower"
        ),

        "Software Testing": (
            "Software test pass rate", "%", 98, 95, 100, "higher"
        ),

        "Ticket Management": (
            "Ticket resolution time", "hours", 12, 0, 24, "lower"
        )
    }

    try:

        processes = conn.execute("""
            SELECT process_id, process_name
            FROM processes
        """).fetchall()

        for process_id, process_name in processes:

            # KPI 1: specific or generic indicator

            first_kpi = specific_kpis.get(
                process_name,
                (
                    "Process compliance",
                    "%",
                    95,
                    85,
                    100,
                    "higher"
                )
            )

            # KPI 2: common performance indicator

            second_kpi = (
                "On-time completion",
                "%",
                98,
                90,
                100,
                "higher"
            )

            for kpi in [first_kpi, second_kpi]:

                conn.execute("""
                    INSERT INTO kpis (
                        process_id,
                        kpi_name,
                        unit,
                        target_value,
                        lower_spec_limit,
                        upper_spec_limit,
                        direction
                    )
                    SELECT ?, ?, ?, ?, ?, ?, ?
                    WHERE NOT EXISTS (
                        SELECT 1
                        FROM kpis
                        WHERE process_id = ?
                        AND kpi_name = ?
                    )
                """, (
                    process_id,
                    *kpi,
                    process_id,
                    kpi[0]
                ))

        conn.commit()

        results = conn.execute("""
            SELECT
                c.company_name,
                p.process_name,
                k.kpi_name,
                k.unit,
                k.target_value
            FROM kpis k

            INNER JOIN processes p
                ON k.process_id = p.process_id

            INNER JOIN departments d
                ON p.department_id = d.department_id

            INNER JOIN companies c
                ON d.company_id = c.company_id

            ORDER BY c.company_id, p.process_id
        """).fetchall()

        print("\nQDIS - KPI Data")
        print("-" * 70)

        for company, process, kpi, unit, target in results:

            print(
                f"{company} | {process} | "
                f"{kpi} | Target: {target} {unit}"
            )

        print(f"\nTotal KPIs: {len(results)}")

    except sqlite3.Error:
        conn.rollback()
        raise

    finally:
        conn.close()



def generate_measurements():

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")

    rng = random.Random(42)

    start_date = date(2026, 1, 1)
    number_of_days = 100

    measurements = []

    try:

        kpis = conn.execute("""
            SELECT
                kpi_id,
                kpi_name,
                unit,
                target_value,
                lower_spec_limit,
                upper_spec_limit,
                direction
            FROM kpis
            ORDER BY kpi_id
        """).fetchall()

        for kpi in kpis:

            (
                kpi_id,
                kpi_name,
                unit,
                target,
                lsl,
                usl,
                direction
            ) = kpi

            # Calculate process variability

            sigma = (usl - lsl) / 6

            # Select process behaviour

            behaviour = rng.choices(
                ["stable", "drift", "unstable"],
                weights=[70, 20, 10],
                k=1
            )[0]

            # Generate daily measurements

            for day in range(number_of_days):

                measurement_date = (
                    start_date + timedelta(days=day)
                ).isoformat()

                mean = target
                current_sigma = sigma

                # Progressive deterioration

                if behaviour == "drift":

                    drift = sigma * 3 * (
                        day / (number_of_days - 1)
                    )

                    if direction == "higher":
                        mean -= drift
                    else:
                        mean += drift

                # Increased process variability

                if behaviour == "unstable":
                    current_sigma *= 2

                value = rng.gauss(mean, current_sigma)

                # Introduce occasional anomalies

                if rng.random() < 0.03:

                    if direction == "higher":
                        value -= sigma * 4
                    else:
                        value += sigma * 4

                # Respect physical measurement limits

                if unit == "%":
                    value = max(0, min(100, value))

                elif unit == "hours":
                    value = max(0, value)

                value = round(value, 2)

                measurements.append((
                    kpi_id,
                    measurement_date,
                    value
                ))

        conn.executemany("""
            INSERT INTO measurements (
                kpi_id,
                measurement_date,
                measured_value
            )
            SELECT ?, ?, ?
            WHERE NOT EXISTS (
                SELECT 1
                FROM measurements
                WHERE kpi_id = ?
                AND measurement_date = ?
            )
        """, [
            (kpi_id, day, value, kpi_id, day)
            for kpi_id, day, value in measurements
        ])

        conn.commit()

        total = conn.execute("""
            SELECT COUNT(*)
            FROM measurements
        """).fetchone()[0]

        print("\nQDIS - Measurement Data")
        print("-" * 50)

        print(f"Total KPIs: {len(kpis)}")
        print(f"Days per KPI: {number_of_days}")
        print(f"Total measurements: {total}")

    except sqlite3.Error:
        conn.rollback()
        raise

    finally:
        conn.close()



def generate_non_conformities():

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")

    rng = random.Random(43)

    # Possible simulated root causes
    root_causes = [
        "Human error",
        "Equipment malfunction",
        "Inadequate procedure",
        "Insufficient training",
        "Material issue",
        "Environmental conditions",
        "Maintenance failure",
        "Process variation"
    ]

    try:

        # Identify out-of-specification measurements

        results = conn.execute("""
            SELECT
                m.measurement_id,
                m.measurement_date,
                m.measured_value,
                k.process_id,
                k.kpi_name,
                k.unit,
                k.lower_spec_limit,
                k.upper_spec_limit
            FROM measurements m

            INNER JOIN kpis k
                ON m.kpi_id = k.kpi_id

            WHERE
                (
                    k.lower_spec_limit IS NOT NULL
                    AND m.measured_value < k.lower_spec_limit
                )
                OR
                (
                    k.upper_spec_limit IS NOT NULL
                    AND m.measured_value > k.upper_spec_limit
                )

            ORDER BY m.measurement_id
        """).fetchall()

        for row in results:

            (
                measurement_id,
                detected_date,
                value,
                process_id,
                kpi_name,
                unit,
                lsl,
                usl
            ) = row

            # Calculate deviation

            if lsl is not None and value < lsl:
                deviation = lsl - value
                limit = lsl

            else:
                deviation = value - usl
                limit = usl

            # Normalize the deviation

            if lsl is not None and usl is not None:
                tolerance = usl - lsl
            else:
                tolerance = max(abs(limit), 1)

            tolerance = max(tolerance, 0.000001)

            relative_deviation = deviation / tolerance

            # Assign simulated severity

            if relative_deviation <= 0.10:
                severity = "Low"
                cost = rng.uniform(20, 150)

            elif relative_deviation <= 0.25:
                severity = "Medium"
                cost = rng.uniform(150, 500)

            elif relative_deviation <= 0.50:
                severity = "High"
                cost = rng.uniform(500, 2000)

            else:
                severity = "Critical"
                cost = rng.uniform(2000, 10000)

            # Simulate root cause

            root_cause = rng.choice(root_causes)

            # Simulate current status

            status = rng.choices(
                ["Open", "In Progress", "Closed"],
                weights=[20, 25, 55],
                k=1
            )[0]

            closed_date = None

            if status == "Closed":

                closed_date = (
                    date.fromisoformat(detected_date)
                    + timedelta(days=rng.randint(1, 30))
                ).isoformat()

            # Create description

            description = (
                f"Measurement {measurement_id}: "
                f"{kpi_name} out of specification. "
                f"Measured value: {value} {unit}. "
                f"Specification limit: {limit} {unit}."
            )

            # Insert non-conformity

            conn.execute("""
                INSERT INTO non_conformities (
                    process_id,
                    detected_date,
                    description,
                    root_cause,
                    severity,
                    status,
                    closed_date,
                    cost
                )
                SELECT ?, ?, ?, ?, ?, ?, ?, ?

                WHERE NOT EXISTS (
                    SELECT 1
                    FROM non_conformities
                    WHERE process_id = ?
                    AND description = ?
                )
            """, (
                process_id,
                detected_date,
                description,
                root_cause,
                severity,
                status,
                closed_date,
                round(cost, 2),
                process_id,
                description
            ))

        conn.commit()

        total = conn.execute("""
            SELECT COUNT(*)
            FROM non_conformities
        """).fetchone()[0]

        print("\nQDIS - Non-Conformity Data")
        print("-" * 50)

        print(f"Out-of-spec measurements: {len(results)}")
        print(f"Total non-conformities: {total}")

        summary = conn.execute("""
            SELECT severity, COUNT(*)
            FROM non_conformities
            GROUP BY severity
        """).fetchall()

        print("\nNon-conformities by severity:")

        for severity, count in summary:
            print(f" - {severity}: {count}")

    except sqlite3.Error:
        conn.rollback()
        raise

    finally:
        conn.close()



def generate_capa():

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")

    rng = random.Random(44)

    # Simulation reference date
    reference_date = date(2026, 11, 25)

    # Severity: probability, deadline in days
    capa_rules = {
        "Critical": (1.00, 7),
        "High": (1.00, 15),
        "Medium": (0.70, 30),
        "Low": (0.30, 60)
    }

    # Corrective actions by simulated root cause
    corrective_actions = {
        "Human error":
            "Review human factors and improve operating controls",

        "Equipment malfunction":
            "Repair equipment and investigate failure mechanism",

        "Inadequate procedure":
            "Review and update operating procedure",

        "Insufficient training":
            "Perform targeted training and competency assessment",

        "Material issue":
            "Investigate material quality and supplier controls",

        "Environmental conditions":
            "Review and improve environmental controls",

        "Maintenance failure":
            "Review and improve maintenance programme",

        "Process variation":
            "Investigate process variability and optimize parameters"
    }

    try:

        non_conformities = conn.execute("""
            SELECT
                nc_id,
                detected_date,
                root_cause,
                severity,
                status
            FROM non_conformities
            ORDER BY nc_id
        """).fetchall()

        for nc in non_conformities:

            (
                nc_id,
                detected_date,
                root_cause,
                severity,
                nc_status
            ) = nc

            probability, deadline = capa_rules[severity]

            if rng.random() >= probability:
                continue

            opened_date = (
                date.fromisoformat(detected_date)
                + timedelta(days=rng.randint(0, 3))
            )

            due_date = opened_date + timedelta(days=deadline)

            action_types = ["Corrective"]

            if severity in ["Critical", "High"]:
                action_types.append("Preventive")

            for action_type in action_types:

                if action_type == "Corrective":

                    description = corrective_actions.get(
                        root_cause,
                        "Investigate root cause and implement controls"
                    )

                    responsible = "Process Owner"

                else:

                    description = (
                        "Review similar processes for potential "
                        f"failures related to {root_cause}"
                    )

                    responsible = "Quality Manager"

                # Simulate CAPA status

                status = rng.choices(
                    ["Open", "In Progress", "Closed"],
                    weights=[15, 20, 65],
                    k=1
                )[0]

                closed_date = None

                if status == "Closed":

                    completion_days = rng.randint(
                        1, deadline * 2
                    )

                    completion_date = (
                        opened_date
                        + timedelta(days=completion_days)
                    )

                    if completion_date <= reference_date:
                        closed_date = completion_date.isoformat()
                    else:
                        status = "In Progress"

                conn.execute("""
                    INSERT INTO capa (
                        nc_id,
                        action_type,
                        description,
                        responsible,
                        opened_date,
                        due_date,
                        closed_date,
                        status
                    )
                    SELECT ?, ?, ?, ?, ?, ?, ?, ?

                    WHERE NOT EXISTS (
                        SELECT 1
                        FROM capa
                        WHERE nc_id = ?
                        AND action_type = ?
                    )
                """, (
                    nc_id,
                    action_type,
                    description,
                    responsible,
                    opened_date.isoformat(),
                    due_date.isoformat(),
                    closed_date,
                    status,
                    nc_id,
                    action_type
                ))

        conn.commit()

        total = conn.execute("""
            SELECT COUNT(*)
            FROM capa
        """).fetchone()[0]

        print("\nQDIS - CAPA Data")
        print("-" * 50)

        print(f"Total CAPA actions: {total}")

        # Summary by action type

        types = conn.execute("""
            SELECT action_type, COUNT(*)
            FROM capa
            GROUP BY action_type
        """).fetchall()

        print("\nCAPA by type:")

        for action_type, count in types:
            print(f" - {action_type}: {count}")

        # Summary by status

        statuses = conn.execute("""
            SELECT status, COUNT(*)
            FROM capa
            GROUP BY status
        """).fetchall()

        print("\nCAPA by status:")

        for status, count in statuses:
            print(f" - {status}: {count}")

        # Identify overdue actions

        overdue = conn.execute("""
            SELECT COUNT(*)
            FROM capa
            WHERE status != 'Closed'
            AND due_date < ?
        """, (
            reference_date.isoformat(),
        )).fetchone()[0]

        print(f"\nOverdue CAPA: {overdue}")

    except sqlite3.Error:
        conn.rollback()
        raise

    finally:
        conn.close()



def generate_risks():

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")

    rng = random.Random(45)

    risk_templates = [
        (
            "Process performance failure",
            "Implement process monitoring, review operating "
            "procedures and establish performance alerts"
        ),
        (
            "Failure to detect quality deviations",
            "Improve inspection controls, monitoring "
            "and employee training"
        )
    ]

    try:

        processes = conn.execute("""
            SELECT process_id, process_name
            FROM processes
            ORDER BY process_id
        """).fetchall()

        for process_id, process_name in processes:

            # Retrieve historical non-conformities

            nc_count = conn.execute("""
                SELECT COUNT(*)
                FROM non_conformities
                WHERE process_id = ?
            """, (process_id,)).fetchone()[0]

            # Retrieve historical measurement count

            measurement_count = conn.execute("""
                SELECT COUNT(*)
                FROM measurements m
                INNER JOIN kpis k
                    ON m.kpi_id = k.kpi_id
                WHERE k.process_id = ?
            """, (process_id,)).fetchone()[0]

            # Calculate historical non-conformity rate

            nc_rate = (
                nc_count / measurement_count
                if measurement_count > 0
                else 0
            )

            # Simulated occurrence score

            occurrence = min(
                10,
                max(1, int(nc_rate * 100) + 1)
            )

            for risk_type, mitigation in risk_templates:

                description = (
                    f"{risk_type}: {process_name}"
                )

                # Simulated risk assessment

                severity = rng.randint(3, 10)
                detection = rng.randint(2, 8)

                conn.execute("""
                    INSERT INTO risks (
                        process_id,
                        description,
                        severity,
                        occurrence,
                        detection,
                        mitigation_action
                    )
                    SELECT ?, ?, ?, ?, ?, ?

                    WHERE NOT EXISTS (
                        SELECT 1
                        FROM risks
                        WHERE process_id = ?
                        AND description = ?
                    )
                """, (
                    process_id,
                    description,
                    severity,
                    occurrence,
                    detection,
                    mitigation,
                    process_id,
                    description
                ))

        conn.commit()

        total = conn.execute("""
            SELECT COUNT(*)
            FROM risks
        """).fetchone()[0]

        print("\nQDIS - Risk Management Data")
        print("-" * 50)

        print(f"Total risks: {total}")

        # Classify risks using RPN

        summary = conn.execute("""
            SELECT
                CASE
                    WHEN rpn < 50 THEN 'Low'
                    WHEN rpn < 100 THEN 'Medium'
                    WHEN rpn < 200 THEN 'High'
                    ELSE 'Critical'
                END AS risk_level,

                COUNT(*) AS total

            FROM risks
            GROUP BY risk_level
        """).fetchall()

        print("\nRisks by classification:")

        for level, count in summary:
            print(f" - {level}: {count}")

        # Identify the five highest RPN values

        top_risks = conn.execute("""
            SELECT
                p.process_name,
                r.description,
                r.severity,
                r.occurrence,
                r.detection,
                r.rpn

            FROM risks r

            INNER JOIN processes p
                ON r.process_id = p.process_id

            ORDER BY r.rpn DESC, r.risk_id

            LIMIT 5
        """).fetchall()

        print("\nTop 5 risks by RPN:")

        for process, description, s, o, d, rpn in top_risks:

            print(
                f"{description} | "
                f"S={s} | O={o} | D={d} | RPN={rpn}"
            )

    except sqlite3.Error:
        conn.rollback()
        raise

    finally:
        conn.close()


if __name__ == "__main__":
    generate_companies()
    generate_departments()
    generate_processes()
    generate_kpis()
    generate_measurements()
    generate_non_conformities()
    generate_capa()
    generate_risks()






