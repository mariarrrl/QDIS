# QDIS — Database Dictionary

This dictionary is generated from SQLite metadata.

## capa

Records: 169

| cid | name | type | notnull | dflt_value | pk | hidden |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | capa_id | INTEGER | 0 | nan | 1 | 0 |
| 1 | nc_id | INTEGER | 1 | nan | 0 | 0 |
| 2 | action_type | TEXT | 1 | nan | 0 | 0 |
| 3 | description | TEXT | 1 | nan | 0 | 0 |
| 4 | responsible | TEXT | 0 | nan | 0 | 0 |
| 5 | opened_date | TEXT | 1 | nan | 0 | 0 |
| 6 | due_date | TEXT | 1 | nan | 0 | 0 |
| 7 | closed_date | TEXT | 0 | nan | 0 | 0 |
| 8 | status | TEXT | 0 | 'Open' | 0 | 0 |

### Foreign Keys

| id | seq | table | from | to | on_update | on_delete | match |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | 0 | non_conformities | nc_id | nc_id | NO ACTION | NO ACTION | NONE |

## companies

Records: 5

| cid | name | type | notnull | dflt_value | pk | hidden |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | company_id | INTEGER | 0 | nan | 1 | 0 |
| 1 | company_name | TEXT | 1 | nan | 0 | 0 |
| 2 | industry | TEXT | 1 | nan | 0 | 0 |
| 3 | country | TEXT | 0 | nan | 0 | 0 |
| 4 | created_at | TEXT | 0 | CURRENT_TIMESTAMP | 0 | 0 |

### Foreign Keys

No foreign keys.

## departments

Records: 25

| cid | name | type | notnull | dflt_value | pk | hidden |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | department_id | INTEGER | 0 | None | 1 | 0 |
| 1 | company_id | INTEGER | 1 | None | 0 | 0 |
| 2 | department_name | TEXT | 1 | None | 0 | 0 |

### Foreign Keys

| id | seq | table | from | to | on_update | on_delete | match |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | 0 | companies | company_id | company_id | NO ACTION | NO ACTION | NONE |

## kpis

Records: 100

| cid | name | type | notnull | dflt_value | pk | hidden |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | kpi_id | INTEGER | 0 | None | 1 | 0 |
| 1 | process_id | INTEGER | 1 | None | 0 | 0 |
| 2 | kpi_name | TEXT | 1 | None | 0 | 0 |
| 3 | unit | TEXT | 1 | None | 0 | 0 |
| 4 | target_value | REAL | 0 | None | 0 | 0 |
| 5 | lower_spec_limit | REAL | 0 | None | 0 | 0 |
| 6 | upper_spec_limit | REAL | 0 | None | 0 | 0 |
| 7 | direction | TEXT | 1 | None | 0 | 0 |

### Foreign Keys

| id | seq | table | from | to | on_update | on_delete | match |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | 0 | processes | process_id | process_id | NO ACTION | NO ACTION | NONE |

## measurements

Records: 10,000

| cid | name | type | notnull | dflt_value | pk | hidden |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | measurement_id | INTEGER | 0 | None | 1 | 0 |
| 1 | kpi_id | INTEGER | 1 | None | 0 | 0 |
| 2 | measurement_date | TEXT | 1 | None | 0 | 0 |
| 3 | measured_value | REAL | 1 | None | 0 | 0 |
| 4 | notes | TEXT | 0 | None | 0 | 0 |

### Foreign Keys

| id | seq | table | from | to | on_update | on_delete | match |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | 0 | kpis | kpi_id | kpi_id | NO ACTION | NO ACTION | NONE |

## non_conformities

Records: 187

| cid | name | type | notnull | dflt_value | pk | hidden |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | nc_id | INTEGER | 0 | nan | 1 | 0 |
| 1 | process_id | INTEGER | 1 | nan | 0 | 0 |
| 2 | detected_date | TEXT | 1 | nan | 0 | 0 |
| 3 | description | TEXT | 1 | nan | 0 | 0 |
| 4 | root_cause | TEXT | 0 | nan | 0 | 0 |
| 5 | severity | TEXT | 1 | nan | 0 | 0 |
| 6 | status | TEXT | 1 | 'Open' | 0 | 0 |
| 7 | closed_date | TEXT | 0 | nan | 0 | 0 |
| 8 | cost | REAL | 0 | 0 | 0 | 0 |

### Foreign Keys

| id | seq | table | from | to | on_update | on_delete | match |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | 0 | processes | process_id | process_id | NO ACTION | NO ACTION | NONE |

## processes

Records: 50

| cid | name | type | notnull | dflt_value | pk | hidden |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | process_id | INTEGER | 0 | None | 1 | 0 |
| 1 | department_id | INTEGER | 1 | None | 0 | 0 |
| 2 | process_name | TEXT | 1 | None | 0 | 0 |
| 3 | description | TEXT | 0 | None | 0 | 0 |

### Foreign Keys

| id | seq | table | from | to | on_update | on_delete | match |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | 0 | departments | department_id | department_id | NO ACTION | NO ACTION | NONE |

## risks

Records: 100

| cid | name | type | notnull | dflt_value | pk | hidden |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | risk_id | INTEGER | 0 | None | 1 | 0 |
| 1 | process_id | INTEGER | 1 | None | 0 | 0 |
| 2 | description | TEXT | 1 | None | 0 | 0 |
| 3 | severity | INTEGER | 1 | None | 0 | 0 |
| 4 | occurrence | INTEGER | 1 | None | 0 | 0 |
| 5 | detection | INTEGER | 1 | None | 0 | 0 |
| 6 | rpn | INTEGER | 0 | None | 0 | 3 |
| 7 | mitigation_action | TEXT | 0 | None | 0 | 0 |

### Foreign Keys

| id | seq | table | from | to | on_update | on_delete | match |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | 0 | processes | process_id | process_id | NO ACTION | NO ACTION | NONE |
