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
    
    def process_all_flights(
        self,
        all_api_flights: Dict[tuple, List[Flight]]
    ) -> Dict[str, any]:
        """
        Process all flights from all routes together
        
        Steps:
        1. Get all flights from all routes (API)
        2. Get all flights from database
        3. Detect changes (identify by flight_identifier only)
        4. Update database
        
        Args:
            all_api_flights: Dictionary mapping (origin, destination) to list of flights
            
        Returns:
            Dictionary with change summary and changes by route
        """
        logger.info("=" * 80)
        logger.info("Step 1: Collecting all flights from all routes")
        logger.info("=" * 80)
        
        # Step 1: Collect all flights from API (all routes)
        all_api_flights_list = []
        for flights in all_api_flights.values():
            all_api_flights_list.extend(flights)
        
        logger.info(f"Total flights from API: {len(all_api_flights_list)}")
        
        if not all_api_flights_list:
            logger.info("No flights found in API response")
            return {
                'total_changes': 0,
                'new_flights': 0,
                'updated_flights': 0,
                'cancelled_flights': 0,
                'weight_alerts': 0,
                'changes_by_route': {}
            }
        
        # Step 2: Get all flights from database
        min_date = min(f.flight_date for f in all_api_flights_list)
        max_date = max(f.flight_date for f in all_api_flights_list)
        
        logger.info("=" * 80)
        logger.info(
            f"Step 2: Getting all flights from database "
            f"(date range: {min_date.date()} to {max_date.date()})"
        )
        logger.info("=" * 80)
        
        all_existing_flights = self.db_manager.get_all_flights_for_date_range(
            min_date, max_date
        )
        
        # Create dictionary of existing flights by flight_identifier only
        # (origin and destination are changeable fields, not used for identification)
        existing_flights_dict = {
            f.flight_identifier: f
            for f in all_existing_flights
        }
        
        logger.info(f"Found {len(existing_flights_dict)} existing flights in database")
        
        # Step 3: Detect all changes (without updating database)
        logger.info("=" * 80)
        logger.info("Step 3: Detecting changes (identify by flight_identifier only)")
        logger.info("=" * 80)
        
        all_changes_by_route = {}
        flights_to_insert = []
        flights_to_update = []
        flights_to_delete = []
        
        new_flight_count = 0
        updated_flight_count = 0
        cancelled_flight_count = 0
        weight_alert_count = 0
        
        # Collect all new flight identifiers
        new_flight_identifiers = set(f.flight_identifier for f in all_api_flights_list)
        
        # Process each flight from API
        for api_flight in all_api_flights_list:
            existing_flight = existing_flights_dict.get(api_flight.flight_identifier)
            
            # Get route for this flight (for organizing changes by route)
            route_key = (api_flight.origin, api_flight.destination)
            if route_key not in all_changes_by_route:
                all_changes_by_route[route_key] = []
            
            if existing_flight is None:
                # New flight
                changes = self.detect_changes(api_flight, None)
                all_changes_by_route[route_key].extend(changes)
                flights_to_insert.append(api_flight)
                if changes:
                    new_flight_count += 1
            else:
                # Existing flight - check for changes
                changes = self.detect_changes(api_flight, existing_flight)
                
                if changes:
                    all_changes_by_route[route_key].extend(changes)
                    
                    # Count field changes (not weight alerts)
                    field_changes = [
                        c for c in changes
                        if c.change_type != 'weight_alert'
                    ]
                    if field_changes:
                        updated_flight_count += 1
                    
                    # Count weight alerts
                    weight_alerts = [
                        c for c in changes
                        if c.change_type == 'weight_alert'
                    ]
                    if weight_alerts:
                        weight_alert_count += len(weight_alerts)
                
                # Always update flight to keep data current
                # (including non-tracked fields like seats, weight, arrival time, etc.)
                flights_to_update.append(api_flight)
        
        # Detect cancelled flights (exist in DB but not in API)
        existing_identifiers = set(existing_flights_dict.keys())
        cancelled_identifiers = existing_identifiers - new_flight_identifiers
        
        logger.info(f"Found {len(cancelled_identifiers)} cancelled flights")
        
        for cancelled_id in cancelled_identifiers:
            cancelled_flight = existing_flights_dict[cancelled_id]
            route_key = (cancelled_flight.origin, cancelled_flight.destination)
            
            if route_key not in all_changes_by_route:
                all_changes_by_route[route_key] = []
            
            change = FlightChange(
                flight_identifier=cancelled_id,
                change_type='cancelled',
                field_name='status',
                old_value='active',
                new_value='cancelled',
                flight_date=cancelled_flight.flight_date
            )
            all_changes_by_route[route_key].append(change)
            flights_to_delete.append((cancelled_id, cancelled_flight))
            cancelled_flight_count += 1
            
            logger.error(
                f"FLIGHT CANCELLED - "
                f"ID: {cancelled_id}, "
                f"Flight: {cancelled_flight.flight_number}, "
                f"Route: {cancelled_flight.origin} -> {cancelled_flight.destination}, "
                f"Date: {cancelled_flight.flight_date.strftime('%Y-%m-%d')}, "
                f"Departure: {cancelled_flight.departure_at}, "
                f"Tail: {cancelled_flight.tail_number}"
            )
        
        # Step 4: Update database after detecting all changes
        logger.info("=" * 80)
        logger.info("Step 4: Updating database")
        logger.info(f"  Inserting {len(flights_to_insert)} new flights")
        logger.info(f"  Updating {len(flights_to_update)} existing flights")
        logger.info(f"  Deleting {len(flights_to_delete)} cancelled flights")
        logger.info("=" * 80)
        
        # Insert new flights
        for flight in flights_to_insert:
            self.db_manager.insert_flight(flight)
        
        # Update existing flights
        for flight in flights_to_update:
            self.db_manager.update_flight(flight)
        
        # Delete cancelled flights
        for cancelled_id, cancelled_flight in flights_to_delete:
            self.db_manager.delete_flight(cancelled_id, cancelled_flight.flight_date)
        
        total_changes = sum(len(changes) for changes in all_changes_by_route.values())
        
        return {
            'total_changes': total_changes,
            'new_flights': new_flight_count,
            'updated_flights': updated_flight_count,
            'cancelled_flights': cancelled_flight_count,
            'weight_alerts': weight_alert_count,
            'changes_by_route': all_changes_by_route
        }

