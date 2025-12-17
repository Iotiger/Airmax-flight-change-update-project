"""
Flight tracking scheduler
"""
import schedule
import time
from datetime import datetime
import pytz
from typing import Callable
import config
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

class FlightScheduler:
    """Scheduler for running flight tracking tasks"""
    
    def __init__(self, task_function: Callable):
        """
        Initialize scheduler
        
        Args:
            task_function: Function to execute on schedule
        """
        self.task_function = task_function
        self.timezone = pytz.timezone(config.TIMEZONE)
        self.running = False
    
    def _is_within_schedule_hours(self) -> bool:
        """
        Check if current time is within scheduled hours (6am-10pm UTC-4)
        
        Returns:
            True if within schedule, False otherwise
        """
        now = datetime.now(self.timezone)
        current_hour = now.hour
        
        return config.SCHEDULE_START_HOUR <= current_hour < config.SCHEDULE_END_HOUR
    
    def _scheduled_task(self):
        """Wrapper for scheduled task that checks time window"""
        if not self._is_within_schedule_hours():
            logger.info("Outside scheduled hours, skipping task")
            return
        
        try:
            logger.info("Starting scheduled flight tracking task")
            self.task_function()
            logger.info("Completed scheduled flight tracking task")
        except Exception as e:
            logger.error(f"Error in scheduled task: {str(e)}", exc_info=True)
    
    def start(self):
        """Start the scheduler"""
        logger.info("Starting flight tracking scheduler")
        
        # Schedule task to run every N minutes
        schedule.every(config.SCHEDULE_INTERVAL_MINUTES).minutes.do(self._scheduled_task)
        
        # Also run immediately if within schedule hours
        if self._is_within_schedule_hours():
            logger.info("Running initial task immediately")
            self._scheduled_task()
        
        self.running = True
        
        # Run scheduler loop
        while self.running:
            schedule.run_pending()
            time.sleep(1)
    
    def stop(self):
        """Stop the scheduler"""
        logger.info("Stopping flight tracking scheduler")
        self.running = False
        schedule.clear()

