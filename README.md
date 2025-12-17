# Airmax Flight Tracker

A Python application that monitors Airmax API for flight information changes and tracks them in a PostgreSQL database.

## Features

- **Automated Flight Monitoring**: Fetches flight data from Airmax API every 60 minutes between 6am-10pm (UTC-4)
- **22 Route Tracking**: Monitors 22 different flight routes (11 outbound, 11 return)
- **14-Day Lookahead**: Tracks flights for the next 14 days
- **Change Detection**: Automatically detects and logs:
  - Field changes (Origin, Destination, Flight Number, Departure Time, Tail Number)
  - Weight alerts (when BookedWeight is within 185 lbs of MaxWeight)
  - New flights
  - Cancelled flights
- **PostgreSQL Storage**: Stores all flight data and change history in PostgreSQL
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
    │   └── change_detector.py   # Change detection logic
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

## Usage

### Run with Scheduler (Continuous Monitoring)

```bash
python main.py
```

This will:
- Start the scheduler
- Run flight tracking every 60 minutes between 6am-10pm (UTC-4)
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

- **Schedule**: `SCHEDULE_START_HOUR`, `SCHEDULE_END_HOUR`, `SCHEDULE_INTERVAL_MINUTES`
- **Time Zone**: `TIMEZONE` (default: "America/New_York" for UTC-4)
- **Days Ahead**: `DAYS_AHEAD` (default: 14)
- **Weight Threshold**: `WEIGHT_THRESHOLD` (default: 185)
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
2. **Weight Alerts**: When `(MaxWeight - BookedWeight) < 185`
3. **New Flights**: Flights that appear for the first time
4. **Cancelled Flights**: Flights that existed previously but no longer appear in API response

## Logging

Logs are written to:
- **Console**: INFO level and above
- **File**: `airmax_tracker.log` (DEBUG level and above)

Log format: `YYYY-MM-DD HH:MM:SS - logger_name - LEVEL - message`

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
```

## Notes

- The API call uses POST method (standard for requests with JSON bodies)
- First-time flights are automatically inserted into the database
- Subsequent calls compare against existing data to detect changes
- All changes are logged to both console and database
- The scheduler automatically skips runs outside the 6am-10pm window

