"""
Configuration file for Airmax Flight Tracker
"""
import os
from typing import List, Tuple

# API Configuration
_DEFAULT_API_URL = (
    "https://testapi.makerssuite.com/api/"
    "FlightSearch/GetOneWayFlightsForDateRange"
)
AIRMAX_API_URL = os.getenv("AIRMAX_API_URL", _DEFAULT_API_URL)
AIRMAX_API_KEY = os.getenv(
    "AIRMAX_API_KEY",
    "AD3236C8-E7E8-4D81-A73A-E389F4ADE35B"
)

# Database Configuration
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME", "airmax_flights")
DB_USER = os.getenv("DB_USER", "fred")
DB_PASSWORD = os.getenv("DB_PASSWORD", "1qaz@WSX#EDC!")

# Scheduler Configuration
# Schedule at specific times: 12pm and 6pm (GMT-5 / EST)
SCHEDULE_TIMES = ["12:00", "18:00"]  # 12pm and 6pm
TIMEZONE = "America/New_York"  # UTC-5 in winter (EST), UTC-4 in summer (EDT)

# Flight Search Configuration
DAYS_AHEAD = 14
ADULT_COUNT = 1
INFANT_COUNT = 0
IS_DEPART_FIRST_CLASS = False

# Weight Threshold
WEIGHT_THRESHOLD = 150  # Alert when (MaxWeight - BookedWeight) < 150

# Routes to track: (Origin, Destination)
ROUTES: List[Tuple[str, str]] = [
    ("FXE", "TYM"),
    ("FXE", "SAQ"),
    ("FXE", "COX"),
    ("FXE", "ASD"),
    ("FXE", "ELH"),
    ("FXE", "TBI"),
    ("FXE", "SML"),
    ("FXE", "GHB"),
    ("FXE", "GHC"),
    ("FXE", "CCZ"),
    ("FXE", "RSD"),
    ("TYM", "FXE"),
    ("SAQ", "FXE"),
    ("COX", "FXE"),
    ("ASD", "FXE"),
    ("ELH", "FXE"),
    ("TBI", "FXE"),
    ("SML", "FXE"),
    ("GHB", "FXE"),
    ("GHC", "FXE"),
    ("CCZ", "FXE"),
    ("RSD", "FXE"),
]

# Logging Configuration
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_FILE = os.getenv("LOG_FILE", "airmax_tracker.log")

# Slack Configuration
_DEFAULT_SLACK_WEBHOOK = (
    "https://hooks.slack.com/services/T09L9A82JP4/"
    "B0A3TB8BWHM/gIlGdkecEGZofcWP93jZKAlV"
)
SLACK_WEBHOOK_URL = os.getenv("SLACK_WEBHOOK_URL", _DEFAULT_SLACK_WEBHOOK)
SLACK_ENABLED = os.getenv("SLACK_ENABLED", "true").lower() == "true"

# Google Drive Configuration
GOOGLE_DRIVE_ENABLED = (
    os.getenv("GOOGLE_DRIVE_ENABLED", "true").lower() == "true"
)
GOOGLE_DRIVE_CREDENTIALS = os.getenv(
    "GOOGLE_DRIVE_CREDENTIALS",
    "credentials.json"
)
GOOGLE_DRIVE_FOLDER_ID = os.getenv(
    "GOOGLE_DRIVE_FOLDER_ID",
    "1yBEXRpax_BqzGzaTDcyRwpQGp-hKXDD7"
)
GOOGLE_DRIVE_SHARE_PUBLIC = (
    os.getenv("GOOGLE_DRIVE_SHARE_PUBLIC", "true").lower() == "true"
)
