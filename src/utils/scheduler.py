from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
import logging
from datetime import datetime
from typing import Callable
from ..config.settings import settings

logger = logging.getLogger(__name__)

class NewsScheduler:
    """Schedule daily news aggregation and sending"""
    
    def __init__(self):
        self.scheduler = AsyncIOScheduler(timezone=settings.timezone)
        self.job = None
    
    def schedule_daily_news(self, callback: Callable):
        """Schedule daily news job"""
        try:
            # Parse time from settings (format: "HH:MM")
            hour, minute = map(int, settings.send_time.split(':'))
            
            # Create cron trigger for daily execution
            trigger = CronTrigger(
                hour=hour,
                minute=minute,
                timezone=settings.timezone
            )
            
            self.job = self.scheduler.add_job(
                callback,
                trigger=trigger,
                id='daily_news_job',
                name='Daily News Aggregation',
                replace_existing=True
            )
            
            logger.info(
                f"Scheduled daily news for {settings.send_time} {settings.timezone}"
            )
            
        except Exception as e:
            logger.error(f"Failed to schedule daily news: {e}")
            raise
    
    def start(self):
        """Start the scheduler"""
        if not self.scheduler.running:
            self.scheduler.start()
            logger.info("Scheduler started")
    
    def shutdown(self):
        """Shutdown the scheduler"""
        if self.scheduler.running:
            self.scheduler.shutdown()
            logger.info("Scheduler stopped")
    
    def run_now(self, callback: Callable):
        """Run the job immediately (for testing)"""
        try:
            self.scheduler.add_job(
                callback,
                'date',
                run_date=datetime.now(),
                id='immediate_job',
                replace_existing=True
            )
            logger.info("Scheduled immediate execution")
        except Exception as e:
            logger.error(f"Failed to run immediate job: {e}")
            raise
    
    def get_next_run_time(self) -> str:
        """Get next scheduled run time"""
        if self.job:
            next_run = self.job.next_run_time
            return next_run.strftime('%Y-%m-%d %H:%M:%S %Z')
        return "Not scheduled"