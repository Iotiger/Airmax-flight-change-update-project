"""
Slack Integration for uploading CSV reports
"""
import requests
from pathlib import Path
import config
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

class SlackUploader:
    """Handles uploading CSV reports to Slack"""
    
    def __init__(self, webhook_url: str = None):
        """
        Initialize Slack uploader
        
        Args:
            webhook_url: Slack webhook URL
        """
        self.webhook_url = webhook_url or config.SLACK_WEBHOOK_URL
    
    def upload_csv_file(
        self,
        csv_file_path: str,
        summary: dict = None,
        google_drive_link: str = None
    ) -> bool:
        """
        Upload CSV file to Slack channel
        
        Args:
            csv_file_path: Path to CSV file
            summary: Summary statistics dictionary
            google_drive_link: Optional Google Drive download link
            
        Returns:
            True if successful, False otherwise
        """
        if not self.webhook_url:
            logger.warning("Slack webhook URL not configured, skipping upload")
            return False
        
        file_path = Path(csv_file_path)
        if not file_path.exists():
            logger.error(f"CSV file not found: {csv_file_path}")
            return False
        
        try:
            # Read CSV file content
            with open(file_path, 'r', encoding='utf-8') as f:
                csv_content = f.read()
            
            # Prepare message
            message = self._prepare_message(
                file_path.name,
                summary,
                google_drive_link
            )
            
            # Send file using Slack webhook with file upload
            # Note: Webhooks have limitations, so we'll send the content as text
            # or use files.upload API if a token is available
            success = self._send_file_via_webhook(
                message,
                csv_content,
                file_path.name
            )
            
            if success:
                logger.info(f"CSV file uploaded to Slack: {file_path.name}")
            else:
                logger.error(f"Failed to upload CSV file to Slack: {file_path.name}")
            
            return success
            
        except Exception as e:
            logger.error(f"Error uploading CSV to Slack: {str(e)}")
            return False
    
    def _prepare_message(
        self,
        filename: str,
        summary: dict = None,
        google_drive_link: str = None
    ) -> str:
        """Prepare Slack message with summary"""
        message = "*Flight Changes Report Generated*\n"
        message += f"File: `{filename}`\n\n"
        
        if summary:
            message += "*Summary:*\n"
            message += (
                f"• Routes Processed: "
                f"{summary.get('routes_processed', 0)}\n"
            )
            message += (
                f"• Total Flights: "
                f"{summary.get('total_flights_fetched', 0)}\n"
            )
            message += (
                f"• New Flights: "
                f"{summary.get('total_new_flights', 0)}\n"
            )
            message += (
                f"• Updated Flights: "
                f"{summary.get('total_updated_flights', 0)}\n"
            )
            message += (
                f"• Cancelled Flights: "
                f"{summary.get('total_cancelled_flights', 0)}\n"
            )
            message += (
                f"• Weight Alerts: "
                f"{summary.get('total_weight_alerts', 0)}\n"
            )
            message += (
                f"• Total Changes: "
                f"{summary.get('total_changes', 0)}\n"
            )
        
        # Add Google Drive download link if provided
        if google_drive_link:
            message += f"\n*Download CSV:* {google_drive_link}\n"
        
        return message
    
    def _send_file_via_webhook(
        self,
        message: str,
        file_content: str,
        filename: str
    ) -> bool:
        """
        Send file to Slack using webhook
        Since webhooks don't support file uploads directly,
        we'll upload to Slack API using the webhook URL as reference
        or send the file content in a message
        """
        try:
            # Send file content in message (webhooks have limitations)
            # For small files, send content; for large files, send summary
            max_chars = 3000  # Leave room for message formatting
            
            if len(file_content) <= max_chars:
                # Send entire file content as code block
                full_message = (
                    f"{message}\n\n"
                    f"*CSV Content:*\n"
                    f"```\n{file_content}\n```"
                )
                payload = {"text": full_message}
            else:
                # File too large, send summary only
                file_size_kb = len(file_content) / 1024
                full_message = (
                    f"{message}\n\n"
                    f"*Note:* CSV file is too large to display "
                    f"({file_size_kb:.1f} KB). "
                    f"File saved as: `{filename}`"
                )
                payload = {"text": full_message}
            
            response = requests.post(
                self.webhook_url,
                json=payload,
                timeout=30
            )
            response.raise_for_status()
            
            return True
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to send message to Slack: {str(e)}")
            return False
    

