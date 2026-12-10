
# ==========================================
# QDIS - Dashboard Configuration
# ==========================================

from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[2]

DATABASE_PATH = BASE_DIR / "database" / "qdis.db"

REPORTS_DIR = BASE_DIR / "reports"

DATA_QUALITY_DIR = (
    REPORTS_DIR / "data_quality"
)

STATISTICAL_DIR = (
    REPORTS_DIR / "statistical_analysis"
)

ADVANCED_QUALITY_DIR = (
    REPORTS_DIR / "advanced_quality"
)

ADVANCED_DATA_DIR = (
    ADVANCED_QUALITY_DIR / "data"
)

ADVANCED_CHARTS_DIR = (
    ADVANCED_QUALITY_DIR / "charts"
)

APP_NAME = "QDIS"

APP_VERSION = "0.1.0"

CACHE_TTL = 300


DATABASE_TABLES = [
    "companies",
    "departments",
    "processes",
    "kpis",
    "measurements",
    "non_conformities",
    "capa",
    "risks"
]


QUALITY_COLORS = {
    "primary": "#31567B",
    "navy": "#142B44",
    "critical": "#B91C1C",
    "high": "#EA580C",
    "medium": "#D4A72C",
    "low": "#33966B",
    "neutral": "#94A3B8"
}
