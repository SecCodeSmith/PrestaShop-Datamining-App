"""Import all models so that Base.metadata is fully populated."""
from app.models.metric_snapshot import MetricSnapshot
from app.models.prestashop_connection import PrestashopConnection
from app.models.report_schedule import ReportSchedule
from app.models.smtp_config import SmtpConfig
from app.models.user import User

__all__ = [
    "User",
    "PrestashopConnection",
    "SmtpConfig",
    "ReportSchedule",
    "MetricSnapshot",
]
