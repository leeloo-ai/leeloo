# Outlook MCP Servers

Model Context Protocol (MCP) servers providing Microsoft Outlook operations for AI assistants. This repo includes separate servers for Mail, Calendar, Contacts, and Microsoft To Do.

## Features

✅ **Email Management**
- List messages with pagination
- Read email content (plain text and HTML)
- Search emails with filters
- Manage folders and categories

✅ **Email Actions**
- Send new emails
- Reply and reply-all
- Forward emails
- Delete, archive, and mark as read/unread
- Set importance levels
- Add categories (labels)

✅ **Attachments**
- Download email attachments
- Send emails with attachments

## Quick Setup

### 1. Install Dependencies
```powershell
cd mcp-servers\outlook
pip install -r requirements.txt
```

### 2. Authenticate
Uses Microsoft Device Code Flow. Mail-only mode works without an Azure app; Calendar write requires your Azure app consented for `Calendars.ReadWrite`.

Run the authentication script to get your device code and cache a token:
```powershell
python auth.py
```

This will prompt you to:
1. Visit https://microsoft.com/devicelogin
2. Enter the provided code
3. Sign in with your Microsoft account

**Reset Authentication:** To force re-authentication (e.g., switch accounts or tenant):
```powershell
Remove-Item ~\.outlook_mcp_token_cache.bin
python auth.py
```

For calendar write access, register an Azure app and set your client ID:
```powershell
[System.Environment]::SetEnvironmentVariable('OUTLOOK_CLIENT_ID', '<your-client-id-guid>', 'User')
```
Then run `python auth.py` and consent the requested permissions.

### 3. Configure AI Assistant
See [Claude Desktop Setup Guide](../docs/claude-desktop-setup.md) for configuration details.

## Available Tools

- `list_messages` - List emails with pagination
- `get_message` - Get full email details
- `search_messages` - Search with filters
- `send_message` - Send new email
- `reply_to_message` - Reply to email
- `forward_message` - Forward email
- `move_message` - Move to folder
- `delete_message` - Delete email
- `archive_message` - Archive email
- `mark_as_read` - Mark read
- `mark_as_unread` - Mark unread
- `add_categories` - Add labels/categories
- `set_importance` - Set importance level
- `list_folders` - List all folders
- `download_attachment` - Download attachments

### Calendar Server
- `list_calendars` - List calendars
- `list_events` - List events in a calendar
- `get_event` - Get a single event by ID
- `search_events` - Search events by keyword/time range
- `get_free_busy` - Free/busy summary
- `create_event` - Create an event (requires `Calendars.ReadWrite`)
- `update_event` - Update an event (requires `Calendars.ReadWrite`)
- `delete_event` - Delete an event (requires `Calendars.ReadWrite`)

### Contacts Server
- `list_contacts` - List contacts with names, emails, and phones

### To Do Server
- `list_todo_lists` - List To Do lists (name and ID)
- `add_todo_task` - Create a task in a chosen list
- `list_todo_tasks` - List tasks (filter by status, limit results)
- `complete_todo_task` - Mark a task as completed

## Usage Examples

```
Show me my latest 10 emails
Search for emails from my boss
Reply to the latest email
Archive all emails from newsletters
Tag this email as "Important"
```

## Documentation

- [Main Documentation](../docs/README.md)
- [Claude Desktop Setup](../docs/claude-desktop-setup.md)
- [Azure App Setup](./AZURE_APP_SETUP.md)

## Calendar Access Notes

- Mail-only mode: no Azure app needed—just run `python auth.py`.
- Calendar write operations: require your Azure app with `Calendars.ReadWrite` granted. Tools are gated if not consented.
- See [AZURE_APP_SETUP.md](./AZURE_APP_SETUP.md) to configure your app (≈5 minutes).

## Notes

- Uses Microsoft Device Code Flow
- Tokens are cached in `~/.outlook_mcp_token_cache.bin`
- Works with Outlook.com, Office 365, and personal Microsoft accounts
- Calendar requires custom Azure app (see AZURE_APP_SETUP.md)
- Local operation only (not for remote hosting)

## Server Entrypoints
- Mail: `mcp-servers/outlook/server.py`
- Calendar: `mcp-servers/outlook/calendar_server.py`
- Contacts: `mcp-servers/outlook/contacts_server.py`
- To Do: `mcp-servers/outlook/todo_server.py`
