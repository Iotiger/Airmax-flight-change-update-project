"""
Database manager for PostgreSQL operations
"""
import psycopg2
from psycopg2.extras import RealDictCursor
from psycopg2 import sql
from datetime import datetime
from typing import List, Optional, Dict
import config
from src.database.models import Flight, FlightChange
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

class DatabaseManager:
    """Manages PostgreSQL database operations"""
    
    def __init__(self):
        """Initialize database connection"""
        self.conn = None
        self._connect()
        self._create_tables()
    
    def _connect(self):
        """Establish database connection"""
        try:
            self.conn = psycopg2.connect(
                host=config.DB_HOST,
                port=config.DB_PORT,
                database=config.DB_NAME,
                user=config.DB_USER,
                password=config.DB_PASSWORD
            )
            logger.info("Database connection established")
        except psycopg2.Error as e:
            logger.error(f"Failed to connect to database: {str(e)}")
            raise
    
    def _create_tables(self):
        """Create database tables if they don't exist"""
        try:
            with self.conn.cursor() as cur:
                # Flights table
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS flights (
                        id SERIAL PRIMARY KEY,
                        flight_identifier VARCHAR(255) NOT NULL,
                        flight_number VARCHAR(50),
                        origin VARCHAR(10),
                        destination VARCHAR(10),
                        origin_name VARCHAR(255),
                        destination_name VARCHAR(255),
                        flight_date TIMESTAMP NOT NULL,
                        departure_at VARCHAR(50),
                        arrival_at VARCHAR(50),
                        stops INTEGER,
                        regular_available_seats INTEGER,
                        first_class_available_seats INTEGER,
                        current_booked_weight INTEGER,
                        max_weight INTEGER,
                        tail_number VARCHAR(50),
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        UNIQUE(flight_identifier, flight_date)
                    )
                """)
                
                # Create index on flight_identifier for faster lookups
                cur.execute("""
                    CREATE INDEX IF NOT EXISTS idx_flight_identifier 
                    ON flights(flight_identifier, flight_date)
                """)
                
                # Flight changes table
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS flight_changes (
                        id SERIAL PRIMARY KEY,
                        flight_identifier VARCHAR(255) NOT NULL,
                        change_type VARCHAR(50) NOT NULL,
                        field_name VARCHAR(100),
                        old_value TEXT,
                        new_value TEXT,
                        flight_date TIMESTAMP NOT NULL,
                        detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                # Create index on flight_identifier and detected_at
                cur.execute("""
                    CREATE INDEX IF NOT EXISTS idx_flight_changes_identifier 
                    ON flight_changes(flight_identifier, detected_at)
                """)
                
                self.conn.commit()
                logger.info("Database tables created/verified")
        except psycopg2.Error as e:
            logger.error(f"Failed to create tables: {str(e)}")
            self.conn.rollback()
            raise
    
    def get_flight_by_identifier(
        self,
        flight_identifier: str,
        flight_date: datetime
    ) -> Optional[Flight]:
        """
        Get flight by identifier and date
        
        Args:
            flight_identifier: Flight identifier
            flight_date: Flight date
            
        Returns:
            Flight object or None if not found
        """
        try:
            with self.conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute("""
                    SELECT * FROM flights
                    WHERE flight_identifier = %s AND flight_date = %s
                """, (flight_identifier, flight_date))
                
                row = cur.fetchone()
                if row:
                    return self._row_to_flight(dict(row))
                return None
        except psycopg2.Error as e:
            logger.error(f"Failed to get flight: {str(e)}")
            return None
    
    def insert_flight(self, flight: Flight) -> Optional[int]:
        """
        Insert new flight into database
        
        Args:
            flight: Flight object
            
        Returns:
            Inserted flight ID or None if error
        """
        try:
            with self.conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO flights (
                        flight_identifier, flight_number, origin, destination,
                        origin_name, destination_name, flight_date, departure_at,
                        arrival_at, stops, regular_available_seats,
                        first_class_available_seats, current_booked_weight,
                        max_weight, tail_number, created_at, updated_at
                    ) VALUES (
                        %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
                    )
                    RETURNING id
                """, (
                    flight.flight_identifier, flight.flight_number, flight.origin,
                    flight.destination, flight.origin_name, flight.destination_name,
                    flight.flight_date, flight.departure_at, flight.arrival_at,
                    flight.stops, flight.regular_available_seats,
                    flight.first_class_available_seats, flight.current_booked_weight,
                    flight.max_weight, flight.tail_number, flight.created_at, flight.updated_at
                ))
                
                flight_id = cur.fetchone()[0]
                self.conn.commit()
                logger.debug(f"Inserted flight {flight.flight_identifier} with ID {flight_id}")
                return flight_id
        except psycopg2.IntegrityError:
            # Flight already exists
            self.conn.rollback()
            return None
        except psycopg2.Error as e:
            logger.error(f"Failed to insert flight: {str(e)}")
            self.conn.rollback()
            return None
    
    def update_flight(self, flight: Flight) -> bool:
        """
        Update existing flight
        
        Args:
            flight: Flight object with updated data
            
        Returns:
            True if successful, False otherwise
        """
        try:
            with self.conn.cursor() as cur:
                flight.updated_at = datetime.now()
                cur.execute("""
                    UPDATE flights SET
                        flight_number = %s,
                        origin = %s,
                        destination = %s,
                        origin_name = %s,
                        destination_name = %s,
                        departure_at = %s,
                        arrival_at = %s,
                        stops = %s,
                        regular_available_seats = %s,
                        first_class_available_seats = %s,
                        current_booked_weight = %s,
                        max_weight = %s,
                        tail_number = %s,
                        updated_at = %s
                    WHERE flight_identifier = %s AND flight_date = %s
                """, (
                    flight.flight_number, flight.origin, flight.destination,
                    flight.origin_name, flight.destination_name, flight.departure_at,
                    flight.arrival_at, flight.stops, flight.regular_available_seats,
                    flight.first_class_available_seats, flight.current_booked_weight,
                    flight.max_weight, flight.tail_number, flight.updated_at,
                    flight.flight_identifier, flight.flight_date
                ))
                
                self.conn.commit()
                logger.debug(f"Updated flight {flight.flight_identifier}")
                return cur.rowcount > 0
        except psycopg2.Error as e:
            logger.error(f"Failed to update flight: {str(e)}")
            self.conn.rollback()
            return False
    
    def insert_flight_change(self, change: FlightChange) -> Optional[int]:
        """
        Insert flight change record
        
        Args:
            change: FlightChange object
            
        Returns:
            Inserted change ID or None if error
        """
        try:
            with self.conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO flight_changes (
                        flight_identifier, change_type, field_name,
                        old_value, new_value, flight_date, detected_at
                    ) VALUES (%s, %s, %s, %s, %s, %s, %s)
                    RETURNING id
                """, (
                    change.flight_identifier, change.change_type, change.field_name,
                    change.old_value, change.new_value, change.flight_date, change.detected_at
                ))
                
                change_id = cur.fetchone()[0]
                self.conn.commit()
                logger.debug(f"Inserted flight change {change_id}")
                return change_id
        except psycopg2.Error as e:
            logger.error(f"Failed to insert flight change: {str(e)}")
            self.conn.rollback()
            return None
    
    def delete_flight(self, flight_identifier: str, flight_date: datetime) -> bool:
        """
        Delete flight from database
        
        Args:
            flight_identifier: Flight identifier
            flight_date: Flight date
            
        Returns:
            True if successful, False otherwise
        """
        try:
            with self.conn.cursor() as cur:
                cur.execute("""
                    DELETE FROM flights
                    WHERE flight_identifier = %s AND flight_date = %s
                """, (flight_identifier, flight_date))
                
                self.conn.commit()
                deleted = cur.rowcount > 0
                if deleted:
                    logger.info(f"Deleted cancelled flight: {flight_identifier} on {flight_date}")
                return deleted
        except psycopg2.Error as e:
            logger.error(f"Failed to delete flight: {str(e)}")
            self.conn.rollback()
            return False
    
    def get_all_flights_for_date_range(
        self,
        start_date: datetime,
        end_date: datetime
    ) -> List[Flight]:
        """
        Get all flights for a date range
        
        Args:
            start_date: Start date
            end_date: End date
            
        Returns:
            List of Flight objects
        """
        try:
            with self.conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute("""
                    SELECT * FROM flights
                    WHERE flight_date >= %s AND flight_date <= %s
                    ORDER BY flight_date, flight_identifier
                """, (start_date, end_date))
                
                rows = cur.fetchall()
                return [self._row_to_flight(dict(row)) for row in rows]
        except psycopg2.Error as e:
            logger.error(f"Failed to get flights: {str(e)}")
            return []
    
    def _row_to_flight(self, row: dict) -> Flight:
        """Convert database row to Flight object"""
        return Flight(
            id=row.get('id'),
            flight_identifier=row.get('flight_identifier'),
            flight_number=row.get('flight_number'),
            origin=row.get('origin'),
            destination=row.get('destination'),
            origin_name=row.get('origin_name'),
            destination_name=row.get('destination_name'),
            flight_date=row.get('flight_date'),
            departure_at=row.get('departure_at'),
            arrival_at=row.get('arrival_at'),
            stops=row.get('stops'),
            regular_available_seats=row.get('regular_available_seats'),
            first_class_available_seats=row.get('first_class_available_seats'),
            current_booked_weight=row.get('current_booked_weight'),
            max_weight=row.get('max_weight'),
            tail_number=row.get('tail_number'),
            created_at=row.get('created_at'),
            updated_at=row.get('updated_at')
        )
    
    def close(self):
        """Close database connection"""
        if self.conn:
            self.conn.close()
            logger.info("Database connection closed")

