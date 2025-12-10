
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from google.auth.transport.requests import Request
import os

# Define the scope for Google Drive (file access only)
SCOPES = ['https://www.googleapis.com/auth/drive.file']

def authenticate_google_drive(user_id):
    """Authenticate with Google Drive for a specific user and return the service object."""
    creds = None
    # The token file for storing credentials, per user
    token_file = f'token_{user_id}.txt'
    # The client secrets file (update this to your actual file name if different)
    creds_file = 'client_secret_576410642227-ebid8c34u0dg3bndief4kjvlt0r5r4th.apps.googleusercontent.com.json'
    
    # Check if the user's token file exists (stores previous credentials)
    if os.path.exists(token_file):
        creds = Credentials.from_authorized_user_file(token_file, SCOPES)
    # If no valid credentials, prompt user to log in
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(creds_file, SCOPES)
            creds = flow.run_local_server(port=0)
        # Save credentials to the user's token file for future use
        with open(token_file, 'w') as token:
            token.write(creds.to_json())
    # Build and return the Drive API service
    return build('drive', 'v3', credentials=creds)

def get_or_create_folder_id(service, folder_name):
    """Get the ID of the folder with the given name, or create it if it doesn't exist."""
    query = f"name='{folder_name}' and mimeType='application/vnd.google-apps.folder'"
    results = service.files().list(q=query, fields="files(id, name)").execute()
    items = results.get('files', [])
    if items:
        print(f"Folder '{folder_name}' found. Using existing folder.")
        return items[0]['id']  # Return the first match
    else:
        print(f"Folder '{folder_name}' not found. Creating new folder.")
        # Create the folder
        folder_metadata = {
            'name': folder_name,
            'mimeType': 'application/vnd.google-apps.folder'
        }
        folder = service.files().create(body=folder_metadata, fields='id').execute()
        folder_id = folder.get('id')
        print(f"Folder '{folder_name}' created with ID: {folder_id}")
        return folder_id

def upload_file_to_drive(service, file_path, file_name, folder_id):
    """Upload the specified file to Google Drive in the specified folder."""
    # Verify the file exists
    if not os.path.exists(file_path):
        print(f"Error: File '{file_path}' not found.")
        return
    # Define file metadata (name as it will appear in Google Drive)
    file_metadata = {'name': file_name, 'parents': [folder_id]}
    # Specify the MIME type for CSV files
    media = MediaFileUpload(file_path, mimetype='text/csv')
    # Upload the file and get its ID
    try:
        file = service.files().create(body=file_metadata, media_body=media, fields='id').execute()
        print(f"File '{file_name}' uploaded successfully to folder '{folder_id}'. File ID: {file.get('id')}")
    except Exception as e:
        print(f"Error uploading file: {e}")

def main():
    # Prompt for user ID
    user_id = input("Enter user ID: ").strip()
    if not user_id:
        print("User ID cannot be empty.")
        return
    
    # Check if the user is already authenticated (token file exists and is valid)
    token_file = f'token_{user_id}.txt'
    creds = None
    if os.path.exists(token_file):
        creds = Credentials.from_authorized_user_file(token_file, SCOPES)
        if creds and creds.valid:
            print(f"User {user_id} is authenticated. Proceeding with upload.")
            service = build('drive', 'v3', credentials=creds)
        else:
            print(f"Token for user {user_id} is invalid or expired. Re-authenticating...")
            service = authenticate_google_drive(user_id)
    else:
        print(f"No token found for user {user_id}. Authenticating...")
        service = authenticate_google_drive(user_id)
    
    # Get or create the folder ID for "FYP"
    folder_name = "FYP"
    folder_id = get_or_create_folder_id(service, folder_name)
    
    # Path to your CSV file (update this to the actual path)
    file_path = r'C:\Users\sn417\Desktop\New folder (2)\labeled_data_openai_checkpoint_batch_24.csv'  # Use raw string for Windows paths
    # Name of the file in Google Drive
    file_name = 'reddit_full_data.csv'
    # Upload the file to the "FYP" folder
    upload_file_to_drive(service, file_path, file_name, folder_id)

if __name__ == '__main__':
    main()