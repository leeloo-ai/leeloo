# Adding Leeloo MCP Servers to Claude Desktop (Windows)

## Quick Setup

### Step 1: Open Claude Desktop Config File

**Quick command:**
```powershell
code "$env:APPDATA\Claude\claude_desktop_config.json"
```

**Or manually navigate to:**
```
C:\Users\YOUR_USERNAME\AppData\Roaming\Claude\claude_desktop_config.json
```

### Step 2: Add Leeloo MCP Servers

Replace the contents with:

```json
{
  "mcpServers": {
    "outlook-mcp": {
      "command": "python",
      "args": ["c:\\src\\leeloo\\mcp-servers\\outlook\\server.py"],
      "env": {
        "PYTHONIOENCODING": "utf-8"
      }
    },
    "gmail-mcp": {
      "command": "python",
      "args": ["c:\\src\\leeloo\\mcp-servers\\gmail\\server.py"],
      "env": {
        "PYTHONIOENCODING": "utf-8"
      }
    }
  }
}
```

**Important:** Adjust the paths if your repository is in a different location. Use double backslashes (`\\`) for Windows paths.

### Step 3: Save and Restart Claude Desktop

1. Save the configuration file
2. **Completely quit** Claude Desktop (right-click system tray icon → Quit)
3. Restart Claude Desktop

### Step 4: Verify Installation

In Claude Desktop, test by asking:

```
Can you list my email prompts?
```

or

```
Show me my latest 10 emails from Outlook
```

---

## Configuration Options

### If Your Repository Is in a Different Location

Update the paths in the config:

```json
{
  "mcpServers": {
    "outlook-mcp": {
      "command": "python",
      "args": ["c:\\src\\leeloo\\mcp-servers\\outlook\\server.py"],
      "env": {
        "PYTHONIOENCODING": "utf-8"
      }
    }
  }
}
```

### Using Specific Python Interpreter

If you want to use a specific Python version or virtual environment:

```json
{
  "mcpServers": {
    "outlook-mcp": {
      "command": "C:\\Python311\\python.exe",
      "args": ["c:\\src\\leeloo\\mcp-servers\\outlook\\server.py"],
      "env": {
        "PYTHONIOENCODING": "utf-8"
      }
    }
  }
}
```

### Adding Only Outlook (Without Gmail)

```json
{
  "mcpServers": {
    "outlook-mcp": {
      "command": "python",
      "args": ["c:\\src\\leeloo\\mcp-servers\\outlook\\server.py"],
      "env": {
        "PYTHONIOENCODING": "utf-8"
      }
    }
  }
}
```

### Adding Environment Variables

If you need to pass environment variables (like API keys):

```json
{
  "mcpServers": {
    "outlook-mcp": {
      "command": "python",
      "args": ["c:\\src\\leeloo\\mcp-servers\\outlook\\server.py"],
      "env": {
        "PYTHONIOENCODING": "utf-8",
        "GEMINI_API_KEY": "your_api_key_here",
        "AZURE_CLIENT_ID": "your_azure_client_id",
        "AZURE_TENANT_ID": "your_azure_tenant_id"
      }
    }
  }
}
```

**Note:** It's better to use a `.env` file in the mcp-servers directory instead of hardcoding keys in the config.

---

## Troubleshooting

### MCP Server Not Showing Up

1. **Check the path:** Make sure the path to `server.py` is correct
2. **Verify Python is in PATH:** Open PowerShell and run `python --version`
3. **Check dependencies:** Make sure you've run `pip install -r requirements.txt`
4. **Restart Claude:** Fully quit and restart Claude Desktop

### "Python not found" Error

Make sure Python is installed and in your system PATH, or use the full path to python.exe:

```json
"command": "C:\\Users\\YourName\\AppData\\Local\\Programs\\Python\\Python311\\python.exe"
```

### Authentication Errors

**For Outlook:**
- Make sure you've run the authentication flow: `python -c "from auth import get_auth_headers; get_auth_headers()"`
- Check that `token.json` exists in the outlook directory

**For Gmail:**
- Make sure `credentials.json` is in the gmail directory
- Run the authentication flow

### MCP Server Crashes

Check the logs:
- Windows Event Viewer
- Or add logging to the server files

---

## Testing Your Setup

### Test Outlook MCP

In Claude Desktop, ask:
- "List my Outlook folders"
- "Show me my latest 5 emails"
- "Search for emails from boss@company.com"

### Test Gmail MCP

In Claude Desktop, ask:
- "List my Gmail labels"
- "Show me unread emails"
- "Search my Gmail for receipts"

### Test Gemini Integration

In Claude Desktop, ask:
- "List available email prompts"
- "Load the batch cleanup prompt into Gemini"
- "Use Gemini to help me clean up my inbox"

---

## Quick Copy-Paste Commands

### Open Config Directory
```powershell
explorer "%APPDATA%\Claude"
```

### Edit Config in Notepad
```powershell
notepad "$env:APPDATA\Claude\claude_desktop_config.json"
```

### Edit Config in VS Code
```powershell
code "$env:APPDATA\Claude\claude_desktop_config.json"
```

### Backup Current Config
```powershell
Copy-Item "$env:APPDATA\Claude\claude_desktop_config.json" "$env:APPDATA\Claude\claude_desktop_config.backup.json"
```

### Restart Claude (PowerShell)
```powershell
# Kill Claude process
Stop-Process -Name "Claude" -Force -ErrorAction SilentlyContinue

# Wait a moment
Start-Sleep -Seconds 2

# Start Claude again (adjust path if needed)
Start-Process "C:\Users\$env:USERNAME\AppData\Local\AnthropicClaude\Claude.exe"
```

---

## What You Can Do After Setup

Once configured, you can use Claude Desktop with Leeloo to:

✅ **Interactive Email Management**
- "Show me my inbox and let's clean it up"
- "Help me process my unread emails"

✅ **Batch Operations**
- "Tag all emails from newsletter@example.com as 'Newsletter'"
- "Archive all emails older than 30 days"

✅ **Search and Filter**
- "Find all emails from my boss this week"
- "Show me emails with attachments"

✅ **AI-Powered Processing with Gemini**
- "Load the batch cleanup prompt and help me organize my inbox"
- "Use Gemini to categorize my project emails"

✅ **Custom Business Workflows**
- "Load my sales team prompt and process today's leads"
- "Switch to my support inbox and handle tickets"
