import os

# Base directory
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Database
DB_NAME = "pcn_eol_manager.db"
DB_PATH = os.path.join(BASE_DIR, DB_NAME)
SQLALCHEMY_DATABASE_URI = f"sqlite:///{DB_PATH}"

# Notifications
CRITICAL_SEVERITIES = ["Critical", "High"]
STAKEHOLDER_EMAILS = [
    "hardware.lead@esab.com",
    "firmware.lead@esab.com",
    "procurement@esab.com",
    "quality@esab.com"
]

# SMTP settings (Mocked for now)
SMTP_SERVER = "smtp.mock.com"
SMTP_PORT = 587
SMTP_USER = "bot@esab.com"
SMTP_PASS = "secret"
