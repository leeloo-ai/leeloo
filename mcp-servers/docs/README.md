# MCP Servers Documentation

This directory contains setup instructions for Leeloo MCP servers and AI assistant platform integrations.

## AI Assistant Platform Setup

| Platform | Guide | Status | Notes |
|----------|-------|--------|-------|
| **Claude Desktop** | [`claude-desktop-setup.md`](claude-desktop-setup.md) | ✅ Fully Supported | Native MCP support, recommended |
| **Google Gemini** | [`gemini-setup.md`](gemini-setup.md) | ✅ API Integration | Built-in Gemini client, use via API |

## Quick Start

### For Claude Desktop (Recommended)

```powershell
# 1. Open config file
notepad "$env:APPDATA\Claude\claude_desktop_config.json"

# 2. Add configuration (see claude-desktop-setup.md)

# 3. Restart Claude Desktop
```

### For ChatGPT Desktop

```powershell
# 1. Open config file (try both locations)
notepad "$env:APPDATA\ChatGPT\config.json"
# or
notepad "$env:LOCALAPPDATA\ChatGPT\config.json"

# 2. Add configuration (see chatgpt-desktop-setup.md)

# 3. Restart ChatGPT Desktop
```

### For Google Gemini

```powershell
# 1. Set API key
$env:GEMINI_API_KEY = "your_api_key_here"

# 2. Use via MCP client (Claude/ChatGPT) or direct API
# See gemini-setup.md for details
```

## Configuration Template

### Basic Configuration (All Platforms)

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

**Important:** Adjust paths to match your repository location. Use double backslashes (`\\`) for Windows.

## Prerequisites

Before setting up any MCP servers:

1. **Python 3.7+** installed and in PATH
2. **Dependencies installed:**
   ```powershell
   # For Outlook
   cd mcp-servers/outlook
   pip install -r requirements.txt
   
   # For Gmail
   cd mcp-servers/gmail
   pip install -r requirements.txt
   ```

3. **Authentication completed:**
   - **Outlook:** Run `python -c "from auth import get_auth_headers; get_auth_headers()"`
   - **Gmail:** Place `credentials.json` in gmail directory
   - **Gemini:** Set `GEMINI_API_KEY` environment variable

## Feature Comparison

| Feature | Claude Desktop | ChatGPT Desktop | Gemini API |
|---------|---------------|-----------------|------------|
| Email Management | ✅ Full | ✅ Full | ✅ Full |
| Prompt Loading | ✅ Full | ✅ Full | ✅ Native |
| Batch Operations | ✅ Yes | ✅ Yes | ✅ Yes |
| Native MCP Support | ✅ Yes | ⚠️ Limited | ❌ API Only |
| Interactive Mode | ✅ Yes | ✅ Yes | ✅ Yes |
| Offline Usage | ❌ No | ❌ No | ❌ No |

## Troubleshooting

### Common Issues

**MCP Server Not Loading:**
- Check Python is in PATH: `python --version`
- Verify dependencies: `pip list | grep mcp`
- Check config file syntax (valid JSON)
- Restart AI assistant completely

**Authentication Errors:**
- Run authentication flow for each service
- Check token files exist (token.json, credentials.json)
- Verify API keys are set in environment

**Path Issues:**
- Use absolute paths in config files
- Use double backslashes (`\\`) on Windows
- Verify paths are correct: `Test-Path "c:\src\leeloo\mcp-servers\outlook\server.py"`

### Platform-Specific Issues

**Claude Desktop:**
- Config location: `%APPDATA%\Claude\claude_desktop_config.json`
- Quit via system tray (don't just close window)
- Check logs in Claude's developer console

**ChatGPT Desktop:**
- Try both `%APPDATA%` and `%LOCALAPPDATA%`
- May need ChatGPT Plus subscription
- Check OpenAI's latest MCP support docs

**Gemini:**
- Get API key from [Google AI Studio](https://makersuite.google.com/app/apikey)
- Set environment variable properly
- Use via MCP client (Claude/ChatGPT) for full features

## Testing Your Setup

After setup, test with these commands:

### Basic Tests
```
# In your AI assistant:
1. "List my email prompts"
2. "Show me my latest 5 emails"
3. "List my email folders"
```

### Advanced Tests
```
1. "Load the batch cleanup prompt"
2. "Help me organize my inbox"
3. "Tag all emails from example.com as 'Test'"
```

## What You Can Do

Once configured, use Leeloo to:

✅ **Interactive Email Management**
- Process emails one-by-one with AI guidance
- Natural language commands
- Smart categorization

✅ **Batch Operations**
- Tag emails by sender domain
- Archive old newsletters
- Bulk categorize by keywords

✅ **Custom Business Workflows**
- Load business-specific prompts
- Switch between multiple inbox contexts
- Process hundreds of different inboxes

✅ **AI-Powered Features**
- Use Gemini for intelligent processing
- Load custom prompts for different scenarios
- Automate routine email tasks

## Additional Documentation

- **Main README:** `/README.md` - Project overview
- **Quick Start:** `/QUICKSTART.md` - 5-minute setup
- **Gemini Integration:** `/GEMINI_INTEGRATION.md` - Technical details
- **Prompt Management:** `/prompts/README.md` - Custom prompts
- **Outlook Setup:** `/mcp-servers/outlook/README.md` - Outlook-specific
- **Gmail Setup:** `/mcp-servers/gmail/README.md` - Gmail-specific

## Getting Help

1. Check the relevant setup guide for your platform
2. Review troubleshooting sections
3. Check repository issues
4. See individual server READMEs for detailed information

## Contributing

Found an issue or have improvements?
- Open an issue in the repository
- Submit a pull request
- Share your custom prompts

