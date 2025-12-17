"""
Database models and schema definitions
"""
from datetime import datetime
from typing import Optional

class Flight:
    """Flight data model"""
    
    def __init__(
        self,
        flight_identifier: str,
        flight_number: str,
        origin: str,
        destination: str,
        origin_name: str,
        destination_name: str,
        flight_date: datetime,
        departure_at: str,
        arrival_at: str,
        stops: int,
        regular_available_seats: int,
        first_class_available_seats: int,
        current_booked_weight: int,
        max_weight: int,
        tail_number: str,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None,
        id: Optional[int] = None
    ):
        self.id = id
        self.flight_identifier = flight_identifier
        self.flight_number = flight_number
        self.origin = origin
        self.destination = destination
        self.origin_name = origin_name
        self.destination_name = destination_name
        self.flight_date = flight_date
        self.departure_at = departure_at
        self.arrival_at = arrival_at
        self.stops = stops
        self.regular_available_seats = regular_available_seats
        self.first_class_available_seats = first_class_available_seats
        self.current_booked_weight = current_booked_weight
        self.max_weight = max_weight
        self.tail_number = tail_number
        self.created_at = created_at or datetime.now()
        self.updated_at = updated_at or datetime.now()
    
    @classmethod
    def from_api_response(cls, api_flight: dict) -> 'Flight':
        """
        Create Flight instance from API response
        
        Args:
            api_flight: Flight data from API response
            
        Returns:
            Flight instance
        """
        from dateutil import parser
        
        return cls(
            flight_identifier=api_flight.get("FlightIdentifier", ""),
            flight_number=api_flight.get("FlightNumber", ""),
            origin=api_flight.get("Origin", ""),
            destination=api_flight.get("Destination", ""),
            origin_name=api_flight.get("OriginName", ""),
            destination_name=api_flight.get("DestinationName", ""),
            flight_date=parser.parse(api_flight.get("FlightDate", "")),
            departure_at=api_flight.get("DepartureAt", ""),
            arrival_at=api_flight.get("ArrivalAt", ""),
            stops=api_flight.get("Stops", 0),
            regular_available_seats=api_flight.get("RegularAvailableSeats", 0),
            first_class_available_seats=api_flight.get("FirstClassAvailableSeats", 0),
            current_booked_weight=api_flight.get("CurrentBookedWeight", 0),
            max_weight=api_flight.get("MaxWeight", 0),
            tail_number=api_flight.get("TailNumber", "")
        )
    
    def to_dict(self) -> dict:
        """Convert Flight to dictionary"""
        return {
            "id": self.id,
            "flight_identifier": self.flight_identifier,
            "flight_number": self.flight_number,
            "origin": self.origin,
            "destination": self.destination,
            "origin_name": self.origin_name,
            "destination_name": self.destination_name,
            "flight_date": self.flight_date,
            "departure_at": self.departure_at,
            "arrival_at": self.arrival_at,
            "stops": self.stops,
            "regular_available_seats": self.regular_available_seats,
            "first_class_available_seats": self.first_class_available_seats,
            "current_booked_weight": self.current_booked_weight,
            "max_weight": self.max_weight,
            "tail_number": self.tail_number,
            "created_at": self.created_at,
            "updated_at": self.updated_at
        }

class FlightChange:
    """Flight change tracking model"""
    
    def __init__(
        self,
        flight_identifier: str,
        change_type: str,
        field_name: str,
        old_value: str,
        new_value: str,
        flight_date: datetime,
        detected_at: Optional[datetime] = None,
        id: Optional[int] = None
    ):
        self.id = id
        self.flight_identifier = flight_identifier
        self.change_type = change_type  # 'field_change', 'new_flight', 'cancelled', 'weight_alert'
        self.field_name = field_name
        self.old_value = old_value
        self.new_value = new_value
        self.flight_date = flight_date
        self.detected_at = detected_at or datetime.now()

