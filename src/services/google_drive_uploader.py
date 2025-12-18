"""
Google Drive Integration for uploading CSV reports
"""
import os
from pathlib import Path
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from googleapiclient.errors import HttpError
import pickle
import config
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

# Scopes required for Google Drive API
SCOPES = ['https://www.googleapis.com/auth/drive.file']


class GoogleDriveUploader:
    """Handles uploading CSV reports to Google Drive"""
    
    def __init__(self, credentials_file: str = None, token_file: str = None):
        """
        Initialize Google Drive uploader
        
        Args:
            credentials_file: Path to credentials.json file
            token_file: Path to store/load token.pickle file
        """
        self.credentials_file = (
            credentials_file or 
            config.GOOGLE_DRIVE_CREDENTIALS
        )
        self.token_file = token_file or 'token.pickle'
        self.service = None
        self._authenticate()
    
    def _authenticate(self):
        """Authenticate and create Drive service"""
        creds = None
        
        # Load existing token if available
        if os.path.exists(self.token_file):
            try:
                with open(self.token_file, 'rb') as token:
                    creds = pickle.load(token)
            except Exception as e:
                logger.warning(f"Could not load token: {e}")
        
        # If no valid credentials, authenticate
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                if not os.path.exists(self.credentials_file):
                    logger.error(
                        f"Credentials file not found: {self.credentials_file}"
                    )
                    return
                
                flow = InstalledAppFlow.from_client_secrets_file(
                    self.credentials_file, SCOPES
                )
                creds = flow.run_local_server(port=0)
            
            # Save credentials for next run
            with open(self.token_file, 'wb') as token:
                pickle.dump(creds, token)
        
        # Build Drive service
        try:
            self.service = build('drive', 'v3', credentials=creds)
            logger.info("Google Drive authentication successful")
        except Exception as e:
            logger.error(f"Failed to create Drive service: {e}")
    
    def upload_file(
        self,
        file_path: str,
        folder_id: str = None,
        share_with_anyone: bool = True
    ) -> dict:
        """
        Upload file to Google Drive
        
        Args:
            file_path: Path to file to upload
            folder_id: Optional Google Drive folder ID to upload to
            share_with_anyone: If True, makes file publicly accessible
            
        Returns:
            Dictionary with 'file_id' and 'web_view_link' or None if failed
        """
        if not self.service:
            logger.error("Google Drive service not initialized")
            return None
        
        file_path_obj = Path(file_path)
        if not file_path_obj.exists():
            logger.error(f"File not found: {file_path}")
            return None
        
        try:
            # File metadata
            file_metadata = {
                'name': file_path_obj.name
            }
            
            # Add folder if specified
            if folder_id:
                file_metadata['parents'] = [folder_id]
            
            # Upload file
            media = MediaFileUpload(
                str(file_path_obj),
                mimetype='text/csv',
                resumable=True
            )
            
            file = self.service.files().create(
                body=file_metadata,
                media_body=media,
                fields='id, webViewLink, webContentLink'
            ).execute()
            
            file_id = file.get('id')
            logger.info(f"File uploaded to Google Drive: {file_id}")
            
            # Make file publicly accessible if requested
            if share_with_anyone:
                permission = {
                    'type': 'anyone',
                    'role': 'reader'
                }
                self.service.permissions().create(
                    fileId=file_id,
                    body=permission
                ).execute()
                logger.info("File made publicly accessible")
            
            # Get the shareable link
            file_info = self.service.files().get(
                fileId=file_id,
                fields='id, webViewLink, webContentLink'
            ).execute()
            
            return {
                'file_id': file_id,
                'web_view_link': file_info.get('webViewLink'),
                'web_content_link': file_info.get('webContentLink'),
                'file_name': file_path_obj.name
            }
            
        except HttpError as e:
            logger.error(f"Google Drive API error: {e}")
            return None
        except Exception as e:
            logger.error(f"Error uploading to Google Drive: {e}")
            return None

