"""
Airmax API Client
"""
import requests
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import config
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

class AirmaxClient:
    """Client for interacting with Airmax API"""
    
    def __init__(self, api_url: str = None, api_key: str = None):
        """
        Initialize Airmax API client
        
        Args:
            api_url: API endpoint URL
            api_key: API key for authentication
        """
        self.api_url = api_url or config.AIRMAX_API_URL
        self.api_key = api_key or config.AIRMAX_API_KEY
        self.session = requests.Session()
        
        # Set API key in headers
        if self.api_key:
            self.session.headers.update({
                'X-API-Key': self.api_key
            })
    
    def get_one_way_flights(
        self,
        origin: str,
        destination: str,
        depart_date_start: str,
        depart_date_end: str,
        adult_count: int = None,
        infant_count: int = None,
        is_depart_first_class: bool = None
    ) -> Optional[Dict]:
        """
        Get one-way flights for date range
        
        Args:
            origin: Origin airport code
            destination: Destination airport code
            depart_date_start: Start date (YYYY-M-D format)
            depart_date_end: End date (YYYY-M-D format)
            adult_count: Number of adults
            infant_count: Number of infants
            is_depart_first_class: First class flag
            
        Returns:
            API response dictionary or None if error
        """
        payload = {
            "DepartDateStart": depart_date_start,
            "DepartDateEnd": depart_date_end,
            "DepartOrigin": origin,
            "DepartDestination": destination,
            "AdultCount": adult_count or config.ADULT_COUNT,
            "InfantCount": infant_count or config.INFANT_COUNT,
            "IsDepartFirstClass": is_depart_first_class if is_depart_first_class is not None else config.IS_DEPART_FIRST_CLASS
        }
        
        try:
            logger.debug(f"Making API call: {origin} -> {destination}, {depart_date_start} to {depart_date_end}")
            # Using POST since request has a body (GET requests typically don't have request bodies)
            response = self.session.post(self.api_url, json=payload, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            logger.info(f"Successfully retrieved flights for {origin} -> {destination}")
            return data
            
        except requests.exceptions.RequestException as e:
            logger.error(f"API request failed for {origin} -> {destination}: {str(e)}")
            return None
        except ValueError as e:
            logger.error(f"Failed to parse JSON response for {origin} -> {destination}: {str(e)}")
            return None
    
    def get_flights_for_next_days(
        self,
        origin: str,
        destination: str,
        days_ahead: int = None
    ) -> Optional[Dict]:
        """
        Get flights for the next N days
        
        Args:
            origin: Origin airport code
            destination: Destination airport code
            days_ahead: Number of days ahead to search
            
        Returns:
            API response dictionary or None if error
        """
        days_ahead = days_ahead or config.DAYS_AHEAD
        today = datetime.now()
        # Format dates as YYYY-M-D (non-zero-padded) to match API example
        start_date = f"{today.year}-{today.month}-{today.day}"
        end_date_obj = today + timedelta(days=days_ahead)
        end_date = f"{end_date_obj.year}-{end_date_obj.month}-{end_date_obj.day}"
        
        return self.get_one_way_flights(
            origin=origin,
            destination=destination,
            depart_date_start=start_date,
            depart_date_end=end_date
        )

