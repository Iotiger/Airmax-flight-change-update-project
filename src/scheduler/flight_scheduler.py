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
    
    def _scheduled_task(self):
        """Wrapper for scheduled task"""
        try:
            logger.info("Starting scheduled flight tracking task")
            self.task_function()
            logger.info("Completed scheduled flight tracking task")
        except Exception as e:
            logger.error(f"Error in scheduled task: {str(e)}", exc_info=True)
    
    def start(self):
        """Start the scheduler"""
        logger.info("Starting flight tracking scheduler")
        
        # Schedule task at specific times (12pm and 6pm GMT-5)
        for schedule_time in config.SCHEDULE_TIMES:
            schedule.every().day.at(schedule_time).do(self._scheduled_task)
            logger.info(f"Scheduled task to run daily at {schedule_time} {config.TIMEZONE}")
        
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

