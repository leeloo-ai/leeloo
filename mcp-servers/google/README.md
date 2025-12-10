# Google MCP Servers

This folder contains all Google-related MCP servers that share the same OAuth authentication.

## Services

### Gmail MCP (`gmail_server.py`)
- List, read, search emails
- Send, reply to messages
- Archive, delete, modify labels
- Create drafts

### Google Calendar MCP (`calendar_server.py`)
- List calendars and events
- Create, update, delete events
- Check availability (free/busy)
- Search events
- Manage recurring events

### Google Drive MCP (`drive_server.py`)
- List files and folders
- Search files
- Read file content
- Download files
- Get file metadata
- Create folders

### Google Contacts MCP (`contacts_server.py`)
- List contacts with name, email, phone
- Search contacts by name or email
- Get detailed contact information
- Create new contacts
- Update existing contacts
- Delete contacts

## Shared Authentication

All four services use the same OAuth 2.0 authentication via `auth.py`:
- **Credentials**: `credentials.json` (from Google Cloud Console)
- **Token**: `token.json` (auto-generated after first auth)
- **Scopes**: Combined scopes for Gmail, Calendar, Drive, and Contacts

## Setup

### 1. Get Google Cloud Credentials

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing
3. Enable APIs:
   - Gmail API
   - Google Calendar API
   - Google Drive API
   - People API (for Contacts)
4. Create OAuth 2.0 credentials (Desktop app)
5. Download as `credentials.json` and place in this folder

### 2. Authenticate

Run authentication once for all services:

```powershell
cd mcp-servers\google
python auth.py
```

This will:
- Open browser for Google sign-in
- Request permissions for Gmail, Calendar, Drive, and Contacts
- Save token to `token.json`

### 3. Configure MCP Client

**For Claude Desktop** (`claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "google-gmail": {
      "command": "python",
      "args": ["c:\\src\\leeloomcp-servers\\google\\gmail_server.py"],
      "env": {
        "PYTHONIOENCODING": "utf-8"
      }
    },
    "google-calendar": {
      "command": "python",
      "args": ["c:\\src\\leeloomcp-servers\\google\\calendar_server.py"],
      "env": {
        "PYTHONIOENCODING": "utf-8"
      }
    },
    "google-drive": {
      "command": "python",
      "args": ["c:\\src\\leeloomcp-servers\\google\\drive_server.py"],
      "env": {
        "PYTHONIOENCODING": "utf-8"
      }
    },
    "google-contacts": {
      "command": "python",
      "args": ["c:\\src\\leeloomcp-servers\\google\\contacts_server.py"],
      "env": {
        "PYTHONIOENCODING": "utf-8"
      }
    }
  }
}
```

**For Gemini CLI** (`.gemini/settings.json`):

```json
{
  "mcpServers": {
    "google-gmail": {
      "command": "python",
      "args": ["c:\\src\\leeloomcp-servers\\google\\gmail_server.py"]
    },
    "google-calendar": {
      "command": "python",
      "args": ["c:\\src\\leeloomcp-servers\\google\\calendar_server.py"]
    },
    "google-drive": {
      "command": "python",
      "args": ["c:\\src\\leeloomcp-servers\\google\\drive_server.py"]
    },
    "google-contacts": {
      "command": "python",
      "args": ["c:\\src\\leeloomcp-servers\\google\\contacts_server.py"]
    }
  }
}
```

## Installation

```powershell
cd mcp-servers\google
pip install -r requirements.txt
```

## Reset Authentication

If you need to re-authenticate or change Google accounts:

```powershell
cd mcp-servers\google
Remove-Item token.json
python auth.py
```

## Troubleshooting

### "credentials.json not found"
- Download OAuth credentials from Google Cloud Console
- Place in this folder as `credentials.json`

### "Token expired" or "Invalid token"
- Delete `token.json`
- Run `python auth.py` again

### "Insufficient permissions"
- Check that all required APIs are enabled in Google Cloud Console
- Delete `token.json` and re-authenticate with updated scopes

## File Structure

```
google/
├── gmail_server.py          # Gmail MCP server
├── calendar_server.py       # Calendar MCP server
├── drive_server.py          # Drive MCP server
├── contacts_server.py       # Contacts MCP server
├── auth.py                  # Shared OAuth authentication
├── credentials.json         # OAuth credentials (from Google Cloud)
├── token.json              # OAuth token (auto-generated)
├── requirements.txt         # Python dependencies
├── .gitignore              # Ignore credentials and tokens
└── README.md               # This file
```

## Benefits of Unified Structure

✅ **Single authentication** - One OAuth flow for all Google services
✅ **Shared credentials** - One `credentials.json` and `token.json`
✅ **Easier maintenance** - Update auth logic in one place
✅ **Simpler setup** - Authenticate once, use all services
✅ **Consistent experience** - All Google services work the same way

## Migration Notes

This replaces the previous structure:
- `mcp-servers/gmail/` → `mcp-servers/google/gmail_server.py`
- `mcp-servers/gcalendar/` → `mcp-servers/google/calendar_server.py`
- `mcp-servers/gdrive/` → `mcp-servers/google/drive_server.py`

The old folders can be removed after verifying the new structure works.
