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
    
    def __init__(
        self,
        webhook_url: str = None,
        bot_token: str = None,
        channel: str = None
    ):
        """
        Initialize Slack uploader
        
        Args:
            webhook_url: Slack webhook URL (for messages)
            bot_token: Slack bot token for file uploads (xoxb-...)
            channel: Slack channel ID or name (e.g., #general or C1234567890)
        """
        self.webhook_url = webhook_url or config.SLACK_WEBHOOK_URL
        self.bot_token = bot_token or config.SLACK_BOT_TOKEN
        self.channel = channel or config.SLACK_CHANNEL
    
    def upload_csv_file(self, csv_file_path: str, summary: dict = None) -> bool:
        """
        Upload CSV file to Slack channel
        
        Args:
            csv_file_path: Path to CSV file
            summary: Summary statistics dictionary
            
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
            message = self._prepare_message(file_path.name, summary)
            
            # Send file - webhook for small files, API for large files
            success = self._send_file_via_webhook(
                message,
                csv_content,
                file_path.name,
                file_path  # Pass file_path for API upload
            )
            
            if success:
                logger.info(f"CSV file uploaded to Slack: {file_path.name}")
            else:
                logger.error(f"Failed to upload CSV file to Slack: {file_path.name}")
            
            return success
            
        except Exception as e:
            logger.error(f"Error uploading CSV to Slack: {str(e)}")
            return False
    
    def _prepare_message(self, filename: str, summary: dict = None) -> str:
        """Prepare Slack message with summary"""
        message = "*Flight Changes Report Generated*\n"
        message += f"File: `{filename}`\n\n"
        
        if summary:
            message += "*Summary:*\n"
            message += f"• Routes Processed: {summary.get('routes_processed', 0)}\n"
            message += f"• Total Flights: {summary.get('total_flights_fetched', 0)}\n"
            message += f"• New Flights: {summary.get('total_new_flights', 0)}\n"
            message += f"• Updated Flights: {summary.get('total_updated_flights', 0)}\n"
            message += f"• Cancelled Flights: {summary.get('total_cancelled_flights', 0)}\n"
            message += f"• Weight Alerts: {summary.get('total_weight_alerts', 0)}\n"
            message += f"• Total Changes: {summary.get('total_changes', 0)}\n"
        
        return message
    
    def _send_file_via_webhook(
        self,
        message: str,
        file_content: str,
        filename: str,
        file_path: Path = None
    ) -> bool:
        """
        Send file to Slack - uses webhook for small files, API for large files
        """
        try:
            max_chars = 3000  # Slack message limit
            
            if len(file_content) <= max_chars:
                # Small file - send content via webhook
                full_message = (
                    f"{message}\n\n"
                    f"*CSV Content:*\n"
                    f"```\n{file_content}\n```"
                )
                payload = {"text": full_message}
                
                response = requests.post(
                    self.webhook_url,
                    json=payload,
                    timeout=30
                )
                response.raise_for_status()
                return True
            else:
                # Large file - upload via API if token and channel available
                if self.bot_token and self.channel and file_path:
                    logger.info(
                        f"File too large for message ({len(file_content)/1024:.1f} KB), "
                        "uploading via Slack API..."
                    )
                    return self._upload_file_via_api(file_path, message)
                else:
                    # Fall back to summary message
                    file_size_kb = len(file_content) / 1024
                    missing_config = []
                    if not self.bot_token:
                        missing_config.append("SLACK_BOT_TOKEN")
                    if not self.channel:
                        missing_config.append("SLACK_CHANNEL")
                    
                    full_message = (
                        f"{message}\n\n"
                        f"*Note:* CSV file is too large to display "
                        f"({file_size_kb:.1f} KB). "
                        f"File saved as: `{filename}`"
                    )
                    if missing_config:
                        full_message += (
                            f"\n*Configure {', '.join(missing_config)} "
                            f"to enable file uploads.*"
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
            logger.error(f"Failed to send to Slack: {str(e)}")
            return False
    
    def _upload_file_via_api(
        self,
        file_path: Path,
        initial_comment: str
    ) -> bool:
        """
        Upload file to Slack using files.upload API
        
        Args:
            file_path: Path to file to upload
            initial_comment: Comment to include with file
            
        Returns:
            True if successful, False otherwise
        """
        if not self.bot_token or not self.channel:
            logger.warning(
                "Slack bot token or channel not configured for file upload"
            )
            return False
        
        try:
            with open(file_path, 'rb') as f:
                files = {'file': (file_path.name, f, 'text/csv')}
                data = {
                    'channels': self.channel,
                    'initial_comment': initial_comment,
                    'filename': file_path.name,
                    'title': 'Flight Changes Report'
                }
                headers = {
                    'Authorization': f'Bearer {self.bot_token}'
                }
                
                response = requests.post(
                    'https://slack.com/api/files.upload',
                    headers=headers,
                    files=files,
                    data=data,
                    timeout=60
                )
                
                result = response.json()
                if result.get('ok'):
                    logger.info(
                        f"File uploaded to Slack successfully: "
                        f"{file_path.name}"
                    )
                    return True
                else:
                    error = result.get('error', 'Unknown error')
                    logger.error(f"Slack API upload error: {error}")
                    return False
                    
        except Exception as e:
            logger.error(f"Error uploading file to Slack API: {str(e)}")
            return False
    
    def send_file_using_api(
        self,
        csv_file_path: str,
        slack_token: str,
        channel: str,
        summary: dict = None
    ) -> bool:
        """
        Upload file to Slack using files.upload API (requires bot token)
        This is the preferred method for file uploads
        
        Args:
            csv_file_path: Path to CSV file
            slack_token: Slack bot token (xoxb-...)
            channel: Slack channel ID or name (e.g., #general)
            summary: Summary statistics dictionary
            
        Returns:
            True if successful, False otherwise
        """
        file_path = Path(csv_file_path)
        if not file_path.exists():
            logger.error(f"CSV file not found: {csv_file_path}")
            return False
        
        try:
            # Prepare initial message
            message = self._prepare_message(file_path.name, summary)
            
            # Upload file using Slack API
            with open(file_path, 'rb') as f:
                files = {'file': (file_path.name, f, 'text/csv')}
                data = {
                    'token': slack_token,
                    'channels': channel,
                    'initial_comment': message,
                    'filename': file_path.name,
                    'title': 'Flight Changes Report'
                }
                
                response = requests.post(
                    'https://slack.com/api/files.upload',
                    headers={'Authorization': f'Bearer {slack_token}'},
                    files=files,
                    data=data,
                    timeout=30
                )
                
                result = response.json()
                if result.get('ok'):
                    logger.info(f"CSV file uploaded to Slack via API: {file_path.name}")
                    return True
                else:
                    logger.error(
                        f"Slack API error: {result.get('error', 'Unknown error')}"
                    )
                    return False
                    
        except Exception as e:
            logger.error(f"Error uploading file to Slack API: {str(e)}")
            return False

