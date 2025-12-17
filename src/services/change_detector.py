"""
Flight change detection service
"""
from typing import List, Dict, Optional
from datetime import datetime
import config
from src.database.models import Flight, FlightChange
from src.database.db_manager import DatabaseManager
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

class ChangeDetector:
    """Detects and tracks changes in flight data"""
    
    def __init__(self, db_manager: DatabaseManager):
        """
        Initialize change detector
        
        Args:
            db_manager: Database manager instance
        """
        self.db_manager = db_manager
        self.tracked_fields = [
            'origin', 'destination', 'flight_number', 'departure_at', 'tail_number'
        ]
    
    def detect_changes(
        self,
        new_flight: Flight,
        existing_flight: Optional[Flight] = None
    ) -> List[FlightChange]:
        """
        Detect changes between new and existing flight
        
        Args:
            new_flight: New flight data from API
            existing_flight: Existing flight from database (None if new)
            
        Returns:
            List of FlightChange objects
        """
        changes = []
        
        if existing_flight is None:
            # New flight detected
            change = FlightChange(
                flight_identifier=new_flight.flight_identifier,
                change_type='new_flight',
                field_name='all',
                old_value='',
                new_value=f"New flight: {new_flight.flight_number} from {new_flight.origin} to {new_flight.destination}",
                flight_date=new_flight.flight_date
            )
            changes.append(change)
            logger.info(
                f"NEW FLIGHT DETECTED - "
                f"ID: {new_flight.flight_identifier}, "
                f"Flight: {new_flight.flight_number}, "
                f"Route: {new_flight.origin} -> {new_flight.destination}, "
                f"Date: {new_flight.flight_date.strftime('%Y-%m-%d')}, "
                f"Departure: {new_flight.departure_at}, "
                f"Tail: {new_flight.tail_number}"
            )
        else:
            # Check for field changes
            for field in self.tracked_fields:
                old_val = str(getattr(existing_flight, field, ''))
                new_val = str(getattr(new_flight, field, ''))
                
                if old_val != new_val:
                    change = FlightChange(
                        flight_identifier=new_flight.flight_identifier,
                        change_type='field_change',
                        field_name=field,
                        old_value=old_val,
                        new_value=new_val,
                        flight_date=new_flight.flight_date
                    )
                    changes.append(change)
                    logger.warning(
                        f"FIELD CHANGE DETECTED - "
                        f"ID: {new_flight.flight_identifier}, "
                        f"Flight: {new_flight.flight_number}, "
                        f"Route: {new_flight.origin} -> {new_flight.destination}, "
                        f"Date: {new_flight.flight_date.strftime('%Y-%m-%d')}, "
                        f"Field: {field.upper()}, "
                        f"Old Value: '{old_val}' -> New Value: '{new_val}'"
                    )
            
            # Check for weight threshold alert
            weight_diff = new_flight.max_weight - new_flight.current_booked_weight
            old_weight_diff = existing_flight.max_weight - existing_flight.current_booked_weight
            if weight_diff < config.WEIGHT_THRESHOLD:
                change = FlightChange(
                    flight_identifier=new_flight.flight_identifier,
                    change_type='weight_alert',
                    field_name='weight',
                    old_value=f"MaxWeight: {existing_flight.max_weight}, BookedWeight: {existing_flight.current_booked_weight}",
                    new_value=f"MaxWeight: {new_flight.max_weight}, BookedWeight: {new_flight.current_booked_weight} (Difference: {weight_diff} < {config.WEIGHT_THRESHOLD})",
                    flight_date=new_flight.flight_date
                )
                changes.append(change)
                logger.warning(
                    f"WEIGHT ALERT - "
                    f"ID: {new_flight.flight_identifier}, "
                    f"Flight: {new_flight.flight_number}, "
                    f"Route: {new_flight.origin} -> {new_flight.destination}, "
                    f"Date: {new_flight.flight_date.strftime('%Y-%m-%d')}, "
                    f"MaxWeight: {new_flight.max_weight} lbs, "
                    f"BookedWeight: {new_flight.current_booked_weight} lbs, "
                    f"Available: {weight_diff} lbs (Threshold: {config.WEIGHT_THRESHOLD} lbs), "
                    f"Previous Available: {old_weight_diff} lbs"
                )
        
        return changes
    
    def detect_cancelled_flights(
        self,
        existing_flight_identifiers: List[str],
        new_flight_identifiers: List[str],
        flight_date: datetime
    ) -> List[FlightChange]:
        """
        Detect cancelled flights (exist in DB but not in new API response)
        
        Args:
            existing_flight_identifiers: List of flight identifiers from database
            new_flight_identifiers: List of flight identifiers from API
            flight_date: Flight date
            
        Returns:
            List of FlightChange objects for cancelled flights
        """
        changes = []
        cancelled = set(existing_flight_identifiers) - set(new_flight_identifiers)
        
        for flight_id in cancelled:
            # Try to get flight details from database for better logging
            cancelled_flight = self.db_manager.get_flight_by_identifier(
                flight_id, flight_date
            )
            
            change = FlightChange(
                flight_identifier=flight_id,
                change_type='cancelled',
                field_name='status',
                old_value='active',
                new_value='cancelled',
                flight_date=flight_date
            )
            changes.append(change)
            
            if cancelled_flight:
                logger.error(
                    f"FLIGHT CANCELLED - "
                    f"ID: {flight_id}, "
                    f"Flight: {cancelled_flight.flight_number}, "
                    f"Route: {cancelled_flight.origin} -> {cancelled_flight.destination}, "
                    f"Date: {flight_date.strftime('%Y-%m-%d')}, "
                    f"Departure: {cancelled_flight.departure_at}, "
                    f"Tail: {cancelled_flight.tail_number}"
                )
            else:
                logger.error(
                    f"FLIGHT CANCELLED - "
                    f"ID: {flight_id}, "
                    f"Date: {flight_date.strftime('%Y-%m-%d')}"
                )
            
            # Delete cancelled flight from database
            self.db_manager.delete_flight(flight_id, flight_date)
        
        return changes
    
    def process_flight_changes(
        self,
        new_flights: List[Flight],
        route_origin: str,
        route_destination: str
    ) -> Dict[str, any]:
        """
        Process all flight changes for a route
        
        Args:
            new_flights: List of new flights from API
            route_origin: Route origin
            route_destination: Route destination
            
        Returns:
            Dictionary with change summary
        """
        all_changes = []
        new_flight_count = 0
        updated_flight_count = 0
        cancelled_flight_count = 0
        weight_alert_count = 0
        
        # Get existing flights for this route and date range
        if new_flights:
            min_date = min(f.flight_date for f in new_flights)
            max_date = max(f.flight_date for f in new_flights)
            existing_flights = self.db_manager.get_all_flights_for_date_range(min_date, max_date)
            
            # Filter existing flights for this route
            existing_flights_dict = {
                (f.flight_identifier, f.flight_date): f
                for f in existing_flights
                if f.origin == route_origin and f.destination == route_destination
            }
        else:
            existing_flights_dict = {}
        
        # Process each new flight
        new_flight_identifiers = []
        for new_flight in new_flights:
            new_flight_identifiers.append(new_flight.flight_identifier)
            key = (new_flight.flight_identifier, new_flight.flight_date)
            existing_flight = existing_flights_dict.get(key)
            
            if existing_flight is None:
                # First time seeing this flight - insert it
                flight_id = self.db_manager.insert_flight(new_flight)
                if flight_id:
                    new_flight_count += 1
                    changes = self.detect_changes(new_flight, None)
                    all_changes.extend(changes)
            else:
                # Flight exists - check for changes and always update to keep all data current
                changes = self.detect_changes(new_flight, existing_flight)
                
                # Separate field changes from weight alerts
                # Weight alerts should be logged but not count as "updated flights"
                field_changes = [
                    c for c in changes
                    if c.change_type != 'weight_alert'
                ]
                
                # Always update flight in database to keep all fields current
                # (including non-tracked fields like seats, weight, arrival time, etc.)
                if self.db_manager.update_flight(new_flight):
                    # Only count as "updated" if there were actual field changes
                    # (not just weight alerts)
                    if field_changes:
                        updated_flight_count += 1
                
                # Add detected changes to list (including weight alerts for logging)
                if changes:
                    all_changes.extend(changes)
        
        # Detect cancelled flights (group by date)
        if existing_flights_dict:
            # Group new flights by date
            new_flights_by_date = {}
            for flight in new_flights:
                date_key = flight.flight_date.date()
                if date_key not in new_flights_by_date:
                    new_flights_by_date[date_key] = []
                new_flights_by_date[date_key].append(flight.flight_identifier)
            
            # Group existing flights by date
            existing_flights_by_date = {}
            for (flight_id, flight_date), flight in existing_flights_dict.items():
                date_key = flight_date.date()
                if date_key not in existing_flights_by_date:
                    existing_flights_by_date[date_key] = []
                existing_flights_by_date[date_key].append(flight_id)
            
            # Check for cancelled flights per date
            for date_key, existing_ids in existing_flights_by_date.items():
                new_ids = new_flights_by_date.get(date_key, [])
                cancelled_changes = self.detect_cancelled_flights(
                    existing_ids,
                    new_ids,
                    datetime.combine(date_key, datetime.min.time())
                )
                all_changes.extend(cancelled_changes)
                cancelled_flight_count += len(cancelled_changes)
        
        # Count weight alerts
        weight_alert_count = sum(1 for c in all_changes if c.change_type == 'weight_alert')
        
        # Store all changes in database
        for change in all_changes:
            self.db_manager.insert_flight_change(change)
        
        return {
            'total_changes': len(all_changes),
            'new_flights': new_flight_count,
            'updated_flights': updated_flight_count,
            'cancelled_flights': cancelled_flight_count,
            'weight_alerts': weight_alert_count,
            'changes': all_changes
        }

