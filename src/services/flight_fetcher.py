"""
Flight fetcher service
"""
from typing import List, Dict
import config
from src.api.airmax_client import AirmaxClient
from src.database.models import Flight
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

class FlightFetcher:
    """Service for fetching flights from Airmax API"""
    
    def __init__(self, api_client: AirmaxClient = None):
        """
        Initialize flight fetcher
        
        Args:
            api_client: Airmax API client instance
        """
        self.api_client = api_client or AirmaxClient()
    
    def fetch_flights_for_route(
        self,
        origin: str,
        destination: str
    ) -> List[Flight]:
        """
        Fetch flights for a specific route
        
        Args:
            origin: Origin airport code
            destination: Destination airport code
            
        Returns:
            List of Flight objects
        """
        logger.info(f"Fetching flights for route: {origin} -> {destination}")
        
        response = self.api_client.get_flights_for_next_days(
            origin=origin,
            destination=destination,
            days_ahead=config.DAYS_AHEAD
        )
        
        if not response or 'DepartFlights' not in response:
            logger.warning(f"No flights found or invalid response for {origin} -> {destination}")
            return []
        
        flights = []
        for flight_data in response.get('DepartFlights', []):
            try:
                flight = Flight.from_api_response(flight_data)
                flights.append(flight)
            except Exception as e:
                logger.error(f"Failed to parse flight data: {str(e)}")
                continue
        
        logger.info(f"Fetched {len(flights)} flights for {origin} -> {destination}")
        return flights
    
    def fetch_all_routes(self) -> Dict[tuple, List[Flight]]:
        """
        Fetch flights for all configured routes
        
        Returns:
            Dictionary mapping (origin, destination) tuples to lists of flights
        """
        all_flights = {}
        
        for origin, destination in config.ROUTES:
            try:
                flights = self.fetch_flights_for_route(origin, destination)
                all_flights[(origin, destination)] = flights
            except Exception as e:
                logger.error(f"Error fetching flights for {origin} -> {destination}: {str(e)}")
                all_flights[(origin, destination)] = []
        
        return all_flights

