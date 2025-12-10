# Azure App Registration Setup for Calendar Access

Microsoft's first-party client IDs (VS Code, Azure CLI, etc.) cannot request Calendar permissions due to internal restrictions. To use Calendar features, you must create your own Azure app registration.

## Prerequisites

**You only need a Microsoft account** - no Azure admin access required!

- Personal Microsoft account (e.g., @outlook.com, @hotmail.com, @live.com) - **Recommended**
- OR Work/School account (if your organization allows app registrations)
- No Azure subscription needed (100% free)
- No admin permissions required

If your organization blocks app registrations, use **Google Calendar** instead (already set up in `mcp-servers/google/`).

## Quick Setup (5 minutes)

### Step 1: Create Azure App Registration

**Note**: If you don't have access to Azure Portal, see the "Alternative: Use Google Calendar" section below.

1. Go to [Azure Portal - App Registrations](https://portal.azure.com/#view/Microsoft_AAD_RegisteredApps/ApplicationsListBlade)
2. Sign in with your **personal Microsoft account** (not work account if restricted)
3. Click **"New registration"**
4. Fill in:
   - **Name**: `Outlook MCP Server` (or any name you prefer)
   - **Supported account types**: `Accounts in any organizational directory and personal Microsoft accounts`
   - **Redirect URI**: Leave blank (we'll use Device Code Flow)
5. Click **"Register"**

**Can't access Azure Portal?** See "Alternative: Use Google Calendar" below.

### Step 2: Copy Application (client) ID

1. On the app's **Overview** page, find **Application (client) ID**
2. Copy this GUID (e.g., `12345678-1234-1234-1234-123456789abc`)
3. **Save it** - you'll need this in Step 4

### Step 3: Enable Public Client Flow

1. Go to **Authentication** (left sidebar)
2. Scroll down to **Advanced settings**
3. Find **Allow public client flows**
4. Toggle **"Yes"**
5. Click **"Save"** at the top

### Step 4: Configure API Permissions

1. Go to **API permissions** (left sidebar)
2. Click **"Add a permission"**
3. Select **Microsoft Graph**
4. Select **Delegated permissions**
5. Search and add these permissions:
   - `Mail.ReadWrite`
   - `Mail.Send`
   - `Calendars.ReadWrite`
   - `User.Read`
6. Click **"Add permissions"**

**Note**: You don't need admin consent for these delegated permissions - user consent is sufficient.

### Step 5: Set Environment Variable

**Windows PowerShell:**
```powershell
# Set permanently (User level)
[System.Environment]::SetEnvironmentVariable('OUTLOOK_CLIENT_ID', 'YOUR_CLIENT_ID_HERE', 'User')

# Restart your terminal, then verify
$env:OUTLOOK_CLIENT_ID
```

**Windows Command Prompt:**
```cmd
setx OUTLOOK_CLIENT_ID "YOUR_CLIENT_ID_HERE"
```

**For current session only:**
```powershell
$env:OUTLOOK_CLIENT_ID = "YOUR_CLIENT_ID_HERE"
```

### Step 6: Authenticate

```powershell
cd c:\src\leeloo\mcp-servers\outlook

# Azure App Setup (LynxDI)

This guide explains how to configure your Azure app registration to use the Outlook MCP servers for Mail, Calendar, Contacts, and To Do. Below is the current permission state and the recommended configuration.

## Current Granted Permissions (Delegated)

Microsoft Graph (Configured):
- Calendars.ReadWrite — Have full access to user calendars (Granted for LynxDI)
- Mail.ReadWrite — Read and write access to user mail (Granted for LynxDI)
- Mail.Send — Send mail as a user (Granted for LynxDI)
- User.Read — Sign in and read user profile (Granted for LynxDI)

Microsoft Graph (Other permissions granted for LynxDI):
- Calendars.Read — Read user calendars (Granted for LynxDI)
- Contacts.Read — Read user contacts (Granted for LynxDI)
- Tasks.ReadWrite — Create, read, update, and delete user’s tasks and task lists (Granted for LynxDI)
- offline_access — Maintain access to data you have given it access to (Granted for LynxDI)
- openid — Sign users in (Granted for LynxDI)
- profile — View users' basic profile (Granted for LynxDI)

If your application requires any permissions listed under “Other permissions granted” consistently, add them to the configured permissions list in Azure Portal to keep configuration explicit and stable.

## Recommended Configuration Steps

1. App Registration
  - Portal: Microsoft Entra ID → App registrations → New registration
  - Name: LynxDI (or your preferred name)
  - Supported account types: Accounts in any organizational directory and personal Microsoft accounts
  - Redirect URI: None (Device Code Flow)

2. Authentication
  - Enable “Allow public client flows” (Authentication → Advanced settings)

3. API Permissions (Delegated)
  - Ensure the following are in Configured permissions, then grant admin consent if required:
    - Calendars.ReadWrite
    - Mail.ReadWrite
    - Mail.Send
    - User.Read
    - Contacts.Read
    - Tasks.ReadWrite
    - offline_access
    - openid
    - profile

4. Certificates & Secrets
  - Not required for Device Code Flow

5. Client ID
  - Copy the Application (client) ID and set locally:
    ```powershell
    [System.Environment]::SetEnvironmentVariable('OUTLOOK_CLIENT_ID', '<your-client-id-guid>', 'User')
    ```

6. Tool Behavior and Consent
  - The MCP servers request Mail, Calendar (ReadWrite), Contacts, Tasks by default.
  - Calendar write operations require consent for `Calendars.ReadWrite`; tools are gated if not granted.

7. Test Authentication
  ```powershell
  cd c:\src\leeloo\mcp-servers\outlook
  python .\auth.py
  ```
  - The script prints your `CLIENT_ID`, tenant, and granted/requested permissions.

8. MCP Servers
  - Mail: `mcp-servers/outlook/server.py`
  - Calendar: `mcp-servers/outlook/calendar_server.py`
  - Contacts: `mcp-servers/outlook/contacts_server.py`
  - To Do: `mcp-servers/outlook/todo_server.py`
This uses VS Code's client ID and provides:
- ✅ Full email access (read, write, send, delete)
- ❌ No calendar access

## Configuration Files

### Claude Desktop

See [Claude Desktop Setup Guide](../docs/claude-desktop-setup.md) for configuration details.


### Gemini CLI
See [Gemini Cli Setup Guide](../docs/gemini-setup.md) for configuration details.



## Security Notes

### Is this safe?

✅ **Yes, this is the recommended approach:**
- Your app registration is private to your account
- No client secrets needed (public client flow)
- Tokens stored locally only
- Standard OAuth 2.0 Device Code Flow
- Same method used by Azure CLI, VS Code, etc.

### Client ID vs Client Secret

- **Client ID** (Application ID): Public identifier, safe to share
- **Client Secret**: Private credential, NOT needed for device code flow
- We use **Device Code Flow** which doesn't require secrets

### Permissions Scope

The permissions requested are **delegated** (on behalf of user):
- Only access your own data
- No access to organization data
- User consent only (no admin approval needed)
- Can be revoked anytime at https://account.microsoft.com/consent

## Visual Guide

### Finding Application (client) ID

After creating the app, on the **Overview** page:

```
┌─────────────────────────────────────────────┐
│ Outlook MCP Server                          │
├─────────────────────────────────────────────┤
│ Application (client) ID:                    │
│ 12345678-1234-1234-1234-123456789abc  [Copy]│  ← Copy this
├─────────────────────────────────────────────┤
│ Directory (tenant) ID:                      │
│ common                                      │
└─────────────────────────────────────────────┘
```

### Enable Public Client Flow

In **Authentication** settings:

```
Advanced settings
├─ Allow public client flows
│  ├─ Enable mobile and desktop flows  ← Set to "Yes"
│  └─ [Toggle: Yes ✓]
└─ [Save]
```

### API Permissions

Should look like this after adding:

```
API / Permissions name          Type        Status
────────────────────────────────────────────────────
Microsoft Graph
├─ Mail.ReadWrite              Delegated   ✓ Granted
├─ Mail.Send                   Delegated   ✓ Granted  
├─ Calendars.ReadWrite         Delegated   ✓ Granted
└─ User.Read                   Delegated   ✓ Granted
```

## References

- [Azure App Registration Docs](https://learn.microsoft.com/en-us/azure/active-directory/develop/quickstart-register-app)
- [Device Code Flow](https://learn.microsoft.com/en-us/azure/active-directory/develop/v2-oauth2-device-code)
- [Microsoft Graph Permissions](https://learn.microsoft.com/en-us/graph/permissions-reference)

## Need Help?

### Common Issues

1. **"Application not found"** - Make sure you copied the correct Client ID
2. **"Consent required"** - First-time login requires accepting permissions
3. **"Invalid client"** - Enable public client flows in Authentication settings
4. **"Unauthorized client"** - Check API permissions are added correctly


