import os.path
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

# If modifying these scopes, delete the file token.json.
SCOPES = [
    # Gmail scopes
    'https://www.googleapis.com/auth/gmail.modify',
    'https://www.googleapis.com/auth/gmail.compose',
    # Calendar scopes
    'https://www.googleapis.com/auth/calendar',
    'https://www.googleapis.com/auth/calendar.events',
    # Drive scopes
    'https://www.googleapis.com/auth/drive',
    'https://www.googleapis.com/auth/drive.file',
    # Contacts scopes
    'https://www.googleapis.com/auth/contacts',
    'https://www.googleapis.com/auth/contacts.readonly'
]

def get_google_credentials():
    """Get authenticated credentials for Google APIs (Gmail, Calendar, Drive).
    Returns credentials that can be used to build any Google API service.
    """
    # Get the directory where this script is located
    current_dir = os.path.dirname(os.path.abspath(__file__))
    token_path = os.path.join(current_dir, 'token.json')
    credentials_path = os.path.join(current_dir, 'credentials.json')

    creds = None
    # The file token.json stores the user's access and refresh tokens, and is
    # created automatically when the authorization flow completes for the first
    # time.
    if os.path.exists(token_path):
        creds = Credentials.from_authorized_user_file(token_path, SCOPES)
    
    # If there are no (valid) credentials available, let the user log in.
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists(credentials_path):
                raise FileNotFoundError(f"credentials.json not found at {credentials_path}. Please download it from Google Cloud Console.")
            
            flow = InstalledAppFlow.from_client_secrets_file(
                credentials_path, SCOPES)
            creds = flow.run_local_server(port=0)
        
        # Save the credentials for the next run
        with open(token_path, 'w') as token:
            token.write(creds.to_json())

    return creds

def get_gmail_service():
    """Get authenticated Gmail service."""
    creds = get_google_credentials()
    return build('gmail', 'v1', credentials=creds)

def get_calendar_service():
    """Get authenticated Calendar service."""
    creds = get_google_credentials()
    return build('calendar', 'v3', credentials=creds)

def get_drive_service():
    """Get authenticated Drive service."""
    creds = get_google_credentials()
    return build('drive', 'v3', credentials=creds)

def get_contacts_service():
    """Get authenticated People API (Contacts) service."""
    creds = get_google_credentials()
    return build('people', 'v1', credentials=creds)

if __name__ == "__main__":
    """Run authentication when script is executed directly"""
    print("Starting Google Services (Gmail, Calendar, Drive, Contacts) authentication...\n")
    try:
        service = get_gmail_service()
        print("\n✅ Authentication complete! Token has been saved.")
        
        # Test the connection by getting user profile
        profile = service.users().getProfile(userId='me').execute()
        print(f"📧 Authenticated as: {profile.get('emailAddress')}")
        print(f"📁 Token location: {os.path.join(os.path.dirname(os.path.abspath(__file__)), 'token.json')}")
        print("\n✅ Scopes granted:")
        print("   • Gmail (modify & compose)")
        print("   • Calendar (full access)")
        print("   • Drive (full access)")
        print("   • Contacts (full access)")
        print("\nYou can now use all Google MCP servers (Gmail, Calendar, Drive, Contacts) in Claude Desktop.")
    except Exception as e:
        print(f"\n❌ Authentication failed: {e}")
        import sys
        sys.exit(1)
