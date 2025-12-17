"""
Main entry point for Airmax Flight Tracker
"""
import sys
from src.database.db_manager import DatabaseManager
from src.api.airmax_client import AirmaxClient
from src.services.flight_fetcher import FlightFetcher
from src.services.change_detector import ChangeDetector
from src.services.csv_reporter import CSVReporter
from src.services.slack_uploader import SlackUploader
from src.scheduler.flight_scheduler import FlightScheduler
from src.utils.logger import setup_logger
import config

logger = setup_logger(__name__)

class FlightTracker:
    """Main flight tracking application"""
    
    def __init__(self):
        """Initialize flight tracker"""
        self.db_manager = DatabaseManager()
        self.api_client = AirmaxClient()
        self.flight_fetcher = FlightFetcher(self.api_client)
        self.change_detector = ChangeDetector(self.db_manager)
        self.csv_reporter = CSVReporter(db_manager=self.db_manager)
        self.slack_uploader = (
            SlackUploader(
                bot_token=config.SLACK_BOT_TOKEN,
                channel=config.SLACK_CHANNEL
            ) if config.SLACK_ENABLED else None
        )
    
    def run_tracking_cycle(self):
        """Run a single cycle of flight tracking"""
        logger.info("=" * 80)
        logger.info("Starting flight tracking cycle")
        logger.info("=" * 80)
        
        total_summary = {
            'routes_processed': 0,
            'total_flights_fetched': 0,
            'total_new_flights': 0,
            'total_updated_flights': 0,
            'total_cancelled_flights': 0,
            'total_weight_alerts': 0,
            'total_changes': 0
        }
        
        # Store all changes by route for CSV reporting
        all_changes_by_route = {}
        
        # Fetch flights for all routes
        all_flights = self.flight_fetcher.fetch_all_routes()
        
        # Process each route
        for (origin, destination), flights in all_flights.items():
            total_summary['routes_processed'] += 1
            total_summary['total_flights_fetched'] += len(flights)
            
            logger.info(f"\nProcessing route: {origin} -> {destination}")
            logger.info(f"Found {len(flights)} flights")
            
            # Detect and process changes
            change_summary = self.change_detector.process_flight_changes(
                flights,
                origin,
                destination
            )
            
            # Update totals
            total_summary['total_new_flights'] += change_summary['new_flights']
            total_summary['total_updated_flights'] += change_summary['updated_flights']
            total_summary['total_cancelled_flights'] += change_summary['cancelled_flights']
            total_summary['total_weight_alerts'] += change_summary['weight_alerts']
            total_summary['total_changes'] += change_summary['total_changes']
            
            # Store changes by route for CSV reporting
            if change_summary['changes']:
                all_changes_by_route[(origin, destination)] = change_summary['changes']
            
            # Print route summary
            if change_summary['total_changes'] > 0:
                logger.info("")
                logger.info(f"  {'='*76}")
                logger.info(f"  ROUTE: {origin} -> {destination}")
                logger.info(f"  {'='*76}")
                logger.info(f"    Summary:")
                logger.info(f"      - New flights: {change_summary['new_flights']}")
                logger.info(f"      - Updated flights: {change_summary['updated_flights']}")
                logger.info(f"      - Cancelled flights: {change_summary['cancelled_flights']}")
                logger.info(f"      - Weight alerts: {change_summary['weight_alerts']}")
                logger.info(f"      - Total changes: {change_summary['total_changes']}")
                logger.info("")
                
                # Group changes by type for better readability
                new_flights = [c for c in change_summary['changes'] if c.change_type == 'new_flight']
                field_changes = [c for c in change_summary['changes'] if c.change_type == 'field_change']
                weight_alerts = [c for c in change_summary['changes'] if c.change_type == 'weight_alert']
                cancelled = [c for c in change_summary['changes'] if c.change_type == 'cancelled']
                
                # Print detailed changes by category
                if new_flights:
                    logger.info(f"    NEW FLIGHTS ({len(new_flights)}):")
                    for change in new_flights:
                        logger.info(f"      • Flight ID: {change.flight_identifier}")
                        logger.info(f"        Details: {change.new_value}")
                        logger.info(f"        Date: {change.flight_date.strftime('%Y-%m-%d %H:%M:%S')}")
                
                if field_changes:
                    logger.info(f"    FIELD CHANGES ({len(field_changes)}):")
                    for change in field_changes:
                        logger.info(f"      • Flight ID: {change.flight_identifier}")
                        logger.info(f"        Field: {change.field_name.upper()}")
                        logger.info(f"        Old: {change.old_value}")
                        logger.info(f"        New: {change.new_value}")
                        logger.info(f"        Date: {change.flight_date.strftime('%Y-%m-%d %H:%M:%S')}")
                
                if weight_alerts:
                    logger.info(f"    WEIGHT ALERTS ({len(weight_alerts)}):")
                    for change in weight_alerts:
                        logger.info(f"      • Flight ID: {change.flight_identifier}")
                        logger.info(f"        {change.new_value}")
                        logger.info(f"        Date: {change.flight_date.strftime('%Y-%m-%d %H:%M:%S')}")
                
                if cancelled:
                    logger.info(f"    CANCELLED FLIGHTS ({len(cancelled)}):")
                    for change in cancelled:
                        logger.info(f"      • Flight ID: {change.flight_identifier}")
                        logger.info(f"        Status: {change.old_value} -> {change.new_value}")
                        logger.info(f"        Date: {change.flight_date.strftime('%Y-%m-%d %H:%M:%S')}")
                
                logger.info(f"  {'='*76}")
            else:
                logger.info(f"  No changes detected for {origin} -> {destination}")
        
        # Print overall summary
        logger.info("\n" + "=" * 80)
        logger.info("Flight Tracking Cycle Summary")
        logger.info("=" * 80)
        logger.info(f"Routes processed: {total_summary['routes_processed']}")
        logger.info(f"Total flights fetched: {total_summary['total_flights_fetched']}")
        logger.info(f"New flights: {total_summary['total_new_flights']}")
        logger.info(f"Updated flights: {total_summary['total_updated_flights']}")
        logger.info(f"Cancelled flights: {total_summary['total_cancelled_flights']}")
        logger.info(f"Weight alerts: {total_summary['total_weight_alerts']}")
        logger.info(f"Total changes: {total_summary['total_changes']}")
        logger.info("=" * 80 + "\n")
        
        # Generate CSV report if there are any changes
        if all_changes_by_route:
            try:
                csv_file = self.csv_reporter.generate_report(
                    all_changes_by_route,
                    total_summary
                )
                logger.info(f"CSV report saved: {csv_file}")
                
                # Upload to Slack if enabled
                if self.slack_uploader:
                    try:
                        self.slack_uploader.upload_csv_file(
                            csv_file,
                            total_summary
                        )
                    except Exception as e:
                        logger.error(f"Failed to upload CSV to Slack: {str(e)}")
            except Exception as e:
                logger.error(f"Failed to generate CSV report: {str(e)}")
        else:
            logger.info("No changes detected - CSV report not generated")
    
    def run_scheduled(self):
        """Run tracker with scheduler"""
        scheduler = FlightScheduler(self.run_tracking_cycle)
        
        try:
            scheduler.start()
        except KeyboardInterrupt:
            logger.info("Received interrupt signal, shutting down...")
            scheduler.stop()
            self.db_manager.close()
            sys.exit(0)
    
    def run_once(self):
        """Run tracker once (for testing)"""
        try:
            self.run_tracking_cycle()
        finally:
            self.db_manager.close()

def main():
    """Main entry point"""
    tracker = FlightTracker()
    
    # Check command line arguments
    if len(sys.argv) > 1 and sys.argv[1] == '--once':
        # Run once and exit
        logger.info("Running flight tracker once (--once flag)")
        tracker.run_once()
    else:
        # Run with scheduler
        logger.info("Starting flight tracker with scheduler")
        tracker.run_scheduled()

if __name__ == "__main__":
    main()

