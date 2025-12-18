"""
CSV Report Generator for Flight Changes
"""
import csv
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional
import config
from src.database.models import FlightChange
from src.database.db_manager import DatabaseManager
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

class CSVReporter:
    """Generates CSV reports for flight changes"""
    
    def __init__(self, output_dir: str = None, db_manager: DatabaseManager = None):
        """
        Initialize CSV reporter
        
        Args:
            output_dir: Directory to save CSV files (default: ./reports)
            db_manager: Database manager instance to fetch flight details
        """
        self.output_dir = Path(output_dir or "reports")
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.db_manager = db_manager
    
    def generate_report(
        self,
        all_changes: List[FlightChange],
        summary: Dict
    ) -> str:
        """
        Generate CSV report for all changes
        
        Args:
            all_changes: List of all FlightChange objects
            summary: Summary statistics dictionary
            
        Returns:
            Path to generated CSV file
        """
        # Generate filename with timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"flight_changes_{timestamp}.csv"
        filepath = self.output_dir / filename
        
        try:
            with open(filepath, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.writer(csvfile)
                
                # Write header
                writer.writerow([
                    'Timestamp',
                    'Change Type',
                    'Route',
                    'Flight Identifier',
                    'Flight Number',
                    'Flight Date',
                    'Field Name',
                    'Old Value',
                    'New Value',
                    'Origin',
                    'Destination',
                    'Departure Time',
                    'Arrival Time',
                    'Tail Number',
                    'Max Weight',
                    'Booked Weight',
                    'Available Weight',
                    'Weight Threshold Alert'
                ])
                
                # Write changes
                for change in all_changes:
                    # Get additional flight details from database if available
                    flight_date_str = change.flight_date.strftime('%Y-%m-%d %H:%M:%S')
                    detected_at_str = change.detected_at.strftime('%Y-%m-%d %H:%M:%S')
                    
                    # Try to get flight details from database (including route info)
                    flight = None
                    origin = ''
                    destination = ''
                    if self.db_manager:
                        flight = self.db_manager.get_flight_by_identifier(
                            change.flight_identifier,
                            change.flight_date
                        )
                        if flight:
                            origin = flight.origin
                            destination = flight.destination
                        
                        # Extract flight details
                        flight_number = flight.flight_number if flight else self._extract_flight_number(change)
                        departure_time = flight.departure_at if flight else self._extract_departure_time(change)
                        arrival_time = flight.arrival_at if flight else self._extract_arrival_time(change)
                        tail_number = flight.tail_number if flight else self._extract_tail_number(change)
                        
                        # For weight alerts, get weight info from flight or change data
                        if change.change_type == 'weight_alert':
                            if flight:
                                max_weight = str(flight.max_weight) if flight.max_weight else ''
                                booked_weight = str(flight.current_booked_weight) if flight.current_booked_weight else ''
                                available_weight = str(flight.max_weight - flight.current_booked_weight) if (flight.max_weight and flight.current_booked_weight) else ''
                            else:
                                max_weight = self._extract_max_weight(change)
                                booked_weight = self._extract_booked_weight(change)
                                available_weight = self._extract_available_weight(change)
                            weight_alert = 'Yes'
                        else:
                            if flight:
                                max_weight = str(flight.max_weight) if flight.max_weight else ''
                                booked_weight = str(flight.current_booked_weight) if flight.current_booked_weight else ''
                                available_weight = str(flight.max_weight - flight.current_booked_weight) if (flight.max_weight and flight.current_booked_weight) else ''
                            else:
                                max_weight = ''
                                booked_weight = ''
                                available_weight = ''
                            weight_alert = 'No'
                        
                        writer.writerow([
                            detected_at_str,
                            change.change_type,
                            f"{origin} -> {destination}",
                            change.flight_identifier,
                            flight_number,
                            flight_date_str,
                            change.field_name,
                            change.old_value,
                            change.new_value,
                            origin,
                            destination,
                            departure_time,
                            arrival_time,
                            tail_number,
                            max_weight,
                            booked_weight,
                            available_weight,
                            weight_alert
                        ])
                
                # Write summary section
                writer.writerow([])  # Empty row
                writer.writerow(['SUMMARY'])
                writer.writerow(['Routes Processed', summary.get('routes_processed', 0)])
                writer.writerow(['Total Flights Fetched', summary.get('total_flights_fetched', 0)])
                writer.writerow(['New Flights', summary.get('total_new_flights', 0)])
                writer.writerow(['Updated Flights', summary.get('total_updated_flights', 0)])
                writer.writerow(['Cancelled Flights', summary.get('total_cancelled_flights', 0)])
                writer.writerow(['Weight Alerts', summary.get('total_weight_alerts', 0)])
                writer.writerow(['Total Changes', summary.get('total_changes', 0)])
                writer.writerow(['Report Generated', datetime.now().strftime('%Y-%m-%d %H:%M:%S')])
            
            logger.info(f"CSV report generated: {filepath}")
            return str(filepath)
            
        except Exception as e:
            logger.error(f"Failed to generate CSV report: {str(e)}")
            raise
    
    def _extract_flight_number(self, change: FlightChange) -> str:
        """Extract flight number from change data"""
        if change.change_type == 'new_flight':
            # Format: "New flight: 2404 from FXE to TYM"
            parts = change.new_value.split()
            if len(parts) >= 3:
                return parts[2]  # Flight number
        return ''
    
    def _extract_departure_time(self, change: FlightChange) -> str:
        """Extract departure time from change data"""
        # This would need to be enhanced if we store more flight details
        return ''
    
    def _extract_arrival_time(self, change: FlightChange) -> str:
        """Extract arrival time from change data"""
        return ''
    
    def _extract_tail_number(self, change: FlightChange) -> str:
        """Extract tail number from change data"""
        return ''
    
    def _extract_max_weight(self, change: FlightChange) -> str:
        """Extract max weight from change data"""
        if change.change_type == 'weight_alert':
            # Format: "MaxWeight: 1420, BookedWeight: 1304 (Difference: 116 < 185)"
            if 'MaxWeight:' in change.new_value:
                try:
                    parts = change.new_value.split('MaxWeight:')[1].split(',')[0].strip()
                    return parts
                except:
                    pass
        return ''
    
    def _extract_booked_weight(self, change: FlightChange) -> str:
        """Extract booked weight from change data"""
        if change.change_type == 'weight_alert':
            # Format: "MaxWeight: 1420, BookedWeight: 1304 (Difference: 116 < 185)"
            if 'BookedWeight:' in change.new_value:
                try:
                    parts = change.new_value.split('BookedWeight:')[1].split()[0].strip()
                    return parts
                except:
                    pass
        return ''
    
    def _extract_available_weight(self, change: FlightChange) -> str:
        """Extract available weight from change data"""
        if change.change_type == 'weight_alert':
            # Format: "MaxWeight: 1420, BookedWeight: 1304 (Difference: 116 < 185)"
            if 'Difference:' in change.new_value:
                try:
                    parts = change.new_value.split('Difference:')[1].split()[0].strip()
                    return parts
                except:
                    pass
        return ''

