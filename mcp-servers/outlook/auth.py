import os
import sys
import msal
from dotenv import load_dotenv

# Azure App Registration Client ID
# For Calendar access, you MUST create your own Azure app registration
# Set OUTLOOK_CLIENT_ID environment variable or it will use VS Code client (mail-only)

load_dotenv()  # Load variables from .env if present

# Prefer environment variables; do not hardcode IDs here.
# Support both OUTLOOK_CLIENT_ID and AZURE_CLIENT_ID for convenience.
CLIENT_ID = (
    os.getenv("OUTLOOK_CLIENT_ID")
    or os.getenv("AZURE_CLIENT_ID")
    or "aebc6443-996d-45c2-90f0-388ff96faa56"  # VS Code default if none provided
)
# Remove-Item ~/.outlook_mcp_token_cache.bin -ErrorAction SilentlyContinue

# Microsoft Graph API Authority and Scopes
# Using delegated permissions that only require user consent
AUTHORITY = "https://login.microsoftonline.com/common"

# Scopes - Calendar write requires custom Azure app.
# Read-only calendar may still be restricted for first-party clients,
# so we make it opt-in via environment variable.
BASE_SCOPES = [
    "https://graph.microsoft.com/Mail.ReadWrite",
    "https://graph.microsoft.com/Mail.Send",
    "https://graph.microsoft.com/User.Read",
    "https://graph.microsoft.com/Contacts.Read",
    "https://graph.microsoft.com/Tasks.ReadWrite"
]

# Always request Calendar ReadWrite along with mail scopes
SCOPES = list(BASE_SCOPES)
SCOPES.append("https://graph.microsoft.com/Calendars.ReadWrite")

# Token cache file location
CACHE_FILE = os.path.expanduser("~/.outlook_mcp_token_cache.bin")

def _load_cache():
    """Load token cache from file"""
    cache = msal.SerializableTokenCache()
    if os.path.exists(CACHE_FILE):
        try:
            with open(CACHE_FILE, "r") as f:
                cache.deserialize(f.read())
        except Exception as e:
            print(f"Warning: Could not load token cache: {e}", file=sys.stderr)
    return cache

def _save_cache(cache):
    """Save token cache to file"""
    if cache.has_state_changed:
        try:
            with open(CACHE_FILE, "w") as f:
                f.write(cache.serialize())
        except Exception as e:
            print(f"Warning: Could not save token cache: {e}", file=sys.stderr)

def get_auth_headers():
    """
    Authenticates the user using Device Code Flow with MSAL.
    This method allows authentication without requiring Azure app registration.
    Users will see a code and URL to visit for authentication.
    Token is cached for future use.
    """
    try:
        # Allow custom tenant via environment variable (default to 'common')
        tenant_id = os.getenv("AZURE_TENANT_ID", "common")
        authority = f"https://login.microsoftonline.com/{tenant_id}"
        
        # Load token cache
        cache = _load_cache()
        
        # Create MSAL public client application
        app = msal.PublicClientApplication(
            CLIENT_ID,
            authority=authority,
            token_cache=cache
        )
        
        # Try to get cached token first
        accounts = app.get_accounts()
        if accounts:
            result = app.acquire_token_silent(SCOPES, account=accounts[0])
            if result and "access_token" in result:
                print("✅ Authentication successful (using cached token)", file=sys.stderr)
                _save_cache(cache)
                return {
                    'Authorization': f'Bearer {result["access_token"]}',
                    'Content-Type': 'application/json'
                }
        
        # No cached token, initiate device code flow
        print("\n" + "="*70, file=sys.stderr)
        print("🔐 OUTLOOK MCP SERVER - AUTHENTICATION REQUIRED", file=sys.stderr)
        print("="*70, file=sys.stderr)
        
        flow = app.initiate_device_flow(scopes=SCOPES)
        if "user_code" not in flow:
            raise Exception("Failed to create device flow. Check your internet connection.")
        
        # Display the authentication message
        print(f"\n{flow['message']}", file=sys.stderr)
        print("\n" + "="*70, file=sys.stderr)
        print("Waiting for authentication...", file=sys.stderr)
        print("="*70 + "\n", file=sys.stderr)
        
        # Wait for user to authenticate
        result = app.acquire_token_by_device_flow(flow)
        
        if "access_token" in result:
            _save_cache(cache)
            print("✅ Authentication successful!", file=sys.stderr)
            print(f"📧 Token cached at: {CACHE_FILE}", file=sys.stderr)
            return {
                'Authorization': f'Bearer {result["access_token"]}',
                'Content-Type': 'application/json'
            }
        else:
            error_desc = result.get('error_description', 'Unknown error')
            raise Exception(f"Authentication failed: {error_desc}")
        
    except Exception as e:
        error_msg = f"\n❌ Authentication error: {e}\n\nPlease try again and make sure to:\n1. Complete the browser authentication\n2. Enter the code correctly\n3. Grant all requested permissions\n"
        print(error_msg, file=sys.stderr)
        raise

if __name__ == "__main__":
    """Run authentication when script is executed directly"""
    print("Starting Outlook MCP authentication...\n")
    
    current_client = CLIENT_ID or "(unset)"
    current_tenant = os.getenv("AZURE_TENANT_ID", "common")
    print(f"Using client ID: {current_client}")
    print(f"Tenant: {current_tenant}\n")
    
    try:
        get_auth_headers()
        print("\n✅ Authentication complete! Token has been cached.")
        print(f"📁 Token location: {CACHE_FILE}")
        # Describe granted permissions based on requested scopes
        perms = [
            "Mail.ReadWrite" if any(s.endswith("Mail.ReadWrite") for s in SCOPES) else None,
            "Mail.Send" if any(s.endswith("Mail.Send") for s in SCOPES) else None,
            "User.Read" if any(s.endswith("User.Read") for s in SCOPES) else None,
            "Calendars.ReadWrite" if any(s.endswith("Calendars.ReadWrite") for s in SCOPES) else None
        ]
        perms = [p for p in perms if p]
        print("\n✅ Permissions granted/requested: " + ", ".join(perms))
        print("\nℹ️ Calendar access requested: Calendars.ReadWrite (requires your Azure app)")
        print("\nYou can now use the Outlook MCP servers:")
        print("  • Mail server: send/read mail")
        print("  • Calendar server: read/write events (if consented)")
        print("  • Contacts server: list contacts")
        print("  • To Do server: create/list/complete tasks")
        print("\nNote: If your current client ID is preauthorized for mail only, calendar write operations will be gated. Set OUTLOOK_CLIENT_ID to your Azure app for full calendar support.")
    except Exception as e:
        print(f"\n❌ Authentication failed: {e}")
        sys.exit(1)
