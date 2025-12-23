# Airmax Flight Tracker

A Python application that monitors Airmax API for flight information changes and tracks them in a PostgreSQL database.

## Features

- **Automated Flight Monitoring**: Fetches flight data from Airmax API twice daily at 12pm and 6pm (GMT-5)
- **22 Route Tracking**: Monitors 22 different flight routes (11 outbound, 11 return)
- **14-Day Lookahead**: Tracks flights for the next 14 days
- **Change Detection**: Automatically detects and logs:
  - Field changes (Origin, Destination, Flight Number, Departure Time, Tail Number)
  - Weight alerts (when BookedWeight is within 150 lbs of MaxWeight)
  - New flights
  - Cancelled flights
- **PostgreSQL Storage**: Stores all flight data and change history in PostgreSQL
- **CSV Reports**: Generates detailed CSV reports for each tracking cycle with detected changes
- **Google Drive Integration**: Automatically uploads CSV reports to Google Drive folder
- **Slack Notifications**: Sends change summaries to Slack with Google Drive download links
- **Comprehensive Logging**: Detailed logging to both console and file

## Project Structure

```
new_product/
├── main.py                 # Main entry point
├── config.py              # Configuration settings
├── requirements.txt       # Python dependencies
├── README.md             # This file
└── src/
    ├── api/
    │   └── airmax_client.py      # Airmax API client
    ├── database/
    │   ├── models.py              # Data models
    │   └── db_manager.py         # Database operations
    ├── services/
    │   ├── flight_fetcher.py     # Flight fetching service
    │   ├── change_detector.py   # Change detection logic
    │   ├── csv_reporter.py      # CSV report generation
    │   ├── slack_uploader.py    # Slack integration
    │   └── google_drive_uploader.py  # Google Drive integration
    ├── scheduler/
    │   └── flight_scheduler.py  # Scheduling logic
    └── utils/
        └── logger.py            # Logging utility
```

## Installation

1. **Install Python dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Set up PostgreSQL database:**
   - Create a PostgreSQL database
   - Update database credentials in `config.py` or set environment variables:
     - `DB_HOST` (default: localhost)
     - `DB_PORT` (default: 5432)
     - `DB_NAME` (default: airmax_flights)
     - `DB_USER` (default: postgres)
     - `DB_PASSWORD` (default: postgres)

3. **Configure API endpoint (if needed):**
   - Update `AIRMAX_API_URL` in `config.py` or set `AIRMAX_API_URL` environment variable

4. **Set up Google Drive (optional but recommended):**
   - Go to [Google Cloud Console](https://console.cloud.google.com/)
   - Create a new project or select existing
   - Enable Google Drive API:
     - Navigate to "APIs & Services" → "Enable APIs and Services"
     - Search for "Google Drive API" and enable it
   - Create OAuth 2.0 credentials:
     - Go to "APIs & Services" → "Credentials"
     - Click "Create Credentials" → "OAuth client ID"
     - Choose "Desktop app" as application type
     - Download the JSON file and save it as `credentials.json` in the project root
   - On first run, the application will open a browser for authentication
   - A `token.pickle` file will be created for future runs
   - The folder ID is already configured: `1yBEXRpax_BqzGzaTDcyRwpQGp-hKXDD7`

5. **Set up Slack (optional):**
   - The Slack webhook URL is already configured in `config.py`
   - To disable Slack notifications, set `SLACK_ENABLED=false` in environment variables

## Usage

### Run with Scheduler (Continuous Monitoring)

```bash
python main.py
```

This will:
- Start the scheduler
- Run flight tracking twice daily at 12pm and 6pm (GMT-5)
- Continue running until interrupted (Ctrl+C)

### Run Once (Testing)

```bash
python main.py --once
```

This will:
- Run a single flight tracking cycle
- Exit after completion
- Useful for testing or manual runs

## Configuration

Edit `config.py` to customize:

- **Schedule**: `SCHEDULE_TIMES` (default: ["12:00", "18:00"] for 12pm and 6pm)
- **Time Zone**: `TIMEZONE` (default: "America/New_York" - UTC-5 in winter/EST, UTC-4 in summer/EDT)
- **Days Ahead**: `DAYS_AHEAD` (default: 14)
- **Weight Threshold**: `WEIGHT_THRESHOLD` (default: 150)
- **Routes**: `ROUTES` list contains all 22 routes to track
- **Logging**: `LOG_LEVEL`, `LOG_FILE`

## Database Schema

### `flights` Table
Stores all flight information:
- `flight_identifier` (unique identifier)
- `flight_number`, `origin`, `destination`
- `flight_date`, `departure_at`, `arrival_at`
- `current_booked_weight`, `max_weight`
- `tail_number`, and other flight details
- `created_at`, `updated_at` timestamps

### `flight_changes` Table
Tracks all detected changes:
- `flight_identifier`
- `change_type` (field_change, new_flight, cancelled, weight_alert)
- `field_name`, `old_value`, `new_value`
- `flight_date`, `detected_at` timestamp

## Tracked Routes

The application monitors 22 routes:

**Outbound (FXE to destinations):**
- FXE → TYM, SAQ, COX, ASD, ELH, TBI, SML, GHB, GHC, CCZ, RSD

**Return (destinations to FXE):**
- TYM → FXE, SAQ → FXE, COX → FXE, ASD → FXE, ELH → FXE, TBI → FXE, SML → FXE, GHB → FXE, GHC → FXE, CCZ → FXE, RSD → FXE

## Change Detection

The system detects and logs:

1. **Field Changes**: Origin, Destination, Flight Number, Departure Time, Tail Number
2. **Weight Alerts**: When `(MaxWeight - BookedWeight) < 150`
3. **New Flights**: Flights that appear for the first time
4. **Cancelled Flights**: Flights that existed previously but no longer appear in API response

## Logging

Logs are written to:
- **Console**: INFO level and above
- **File**: `airmax_tracker.log` (DEBUG level and above)

Log format: `YYYY-MM-DD HH:MM:SS - logger_name - LEVEL - message`

## CSV Reports

When changes are detected, the application automatically:
1. Generates a CSV report with all detected changes
2. Saves the report to the `reports/` directory
3. Uploads the report to Google Drive (if enabled)
4. Sends a Slack notification with summary and download link

CSV reports include:
- Change type (new_flight, field_change, cancelled, weight_alert)
- Flight details (identifier, number, date, route)
- Field changes (old value → new value)
- Weight information (max weight, booked weight, available weight)
- Summary statistics

## Google Drive Integration

The application automatically uploads CSV reports to your Google Drive folder:
- **Folder ID**: `1yBEXRpax_BqzGzaTDcyRwpQGp-hKXDD7`
- Files are made publicly accessible for easy sharing
- Download links are included in Slack notifications

To configure:
- Place `credentials.json` in the project root (see Installation step 4)
- The folder ID is pre-configured in `config.py`
- To disable, set `GOOGLE_DRIVE_ENABLED=false` in environment variables

## Slack Integration

Slack notifications include:
- Summary of detected changes
- File name and location
- Direct download link to Google Drive

To configure:
- Webhook URL is pre-configured in `config.py`
- To disable, set `SLACK_ENABLED=false` in environment variables

## Environment Variables

You can override configuration using environment variables:

```bash
export DB_HOST=localhost
export DB_PORT=5432
export DB_NAME=airmax_flights
export DB_USER=postgres
export DB_PASSWORD=your_password
export AIRMAX_API_URL=https://testapi.makerssuite.com/api/FlightSearch/GetOneWayFlightsForDateRange
export LOG_LEVEL=INFO
export LOG_FILE=airmax_tracker.log

# Google Drive (optional)
export GOOGLE_DRIVE_ENABLED=true
export GOOGLE_DRIVE_CREDENTIALS=credentials.json
export GOOGLE_DRIVE_FOLDER_ID=1yBEXRpax_BqzGzaTDcyRwpQGp-hKXDD7
export GOOGLE_DRIVE_SHARE_PUBLIC=true

# Slack (optional)
export SLACK_ENABLED=true
export SLACK_WEBHOOK_URL=your_webhook_url
```

## Notes

- The API call uses POST method (standard for requests with JSON bodies)
- First-time flights are automatically inserted into the database
- Subsequent calls compare against existing data to detect changes
- All changes are logged to both console and database
- The scheduler runs at specific times (12pm and 6pm GMT-5) to generate reports for the audit workflow

