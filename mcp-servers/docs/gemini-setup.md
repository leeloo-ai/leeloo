# Adding Leeloo MCP Servers to Google Gemini Desktop/Web

## Overview

Google Gemini integrates with MCP servers through multiple approaches. This guide covers:

1. **Using Gemini CLI** (recommended for desktop usage)
2. **Using Gemini API directly** (for programmatic access)
3. **Using Gemini through other MCP-compatible clients**

---

## Approach 1: Using Gemini CLI (Recommended for Desktop)

Google's official Gemini CLI (`gemini-cli`) provides a desktop interface with native MCP server support.

### Step 1: Install Gemini CLI

**Prerequisites:**
- Node.js 18+ installed
- npm or yarn package manager

**Installation:**
```powershell
# Install globally via npm
npm install -g @google/generative-ai-cli

# Or using yarn
yarn global add @google/generative-ai-cli

# Verify installation
gemini --version
```

### Step 2: Get Your Gemini API Key

1. Go to [Google AI Studio](https://makersuite.google.com/app/apikey)
2. Sign in with your Google account
3. Click "Create API Key"
4. Copy your API key

### Step 3: Configure Gemini CLI

**Option A - Using CLI configuration:**
```powershell
# Set API key
gemini config set apiKey YOUR_API_KEY_HERE

# Verify configuration
gemini config list
```

**Option B - Using environment variable:**
```powershell
# Set permanently (User level)
[System.Environment]::SetEnvironmentVariable('GOOGLE_API_KEY', 'your_api_key_here', 'User')

# Or set for current session
$env:GOOGLE_API_KEY = "your_api_key_here"
```

### Step 4: Configure MCP Servers

**Option A - Using CLI Commands (Recommended):**

Add MCP servers using the `gemini mcp add` command. This creates a **project-based configuration**.

```powershell
# Navigate to your project directory first
cd c:\src\leeloo

# Add Skills Server (provides dynamic skill loading)
gemini mcp add leeloo-skills python c:\src\leeloo\skills\skills_server.py

# Add Google Gmail MCP server
gemini mcp add google-gmail python c:\src\leeloo\mcp-servers\google\gmail_server.py

# Add Google Calendar MCP server
gemini mcp add google-calendar python c:\src\leeloo\mcp-servers\google\calendar_server.py

# Add Google Drive MCP server
gemini mcp add google-drive python c:\src\leeloo\mcp-servers\google\drive_server.py

# Add Outlook MCP server
gemini mcp add leeloo-outlook python c:\src\leeloo\mcp-servers\outlook\server.py

# List configured MCP servers
gemini mcp list

# Remove a server if needed
gemini mcp remove google-gmail
```

**What happens when you run `gemini mcp add`?**

1. **Creates project-local configuration** in `<project_root>/.gemini/mcp.json`
2. **Stores the runtime command** (e.g., `python c:\src\...\server.py`)
3. **Makes the server immediately available** for Gemini CLI sessions in this project
4. **Does NOT modify global settings** or the server code itself

**Expected output:**
```
MCP server "google-gmail" is already configured within project settings.
MCP server "google-gmail" updated in project settings.
```

**Verify with:**
```powershell
gemini mcp list
```

**Expected output:**
```
Configured MCP servers:

✓ leeloo-skills: python c:\src\leeloo\skills\skills_server.py (stdio) - Connected
✓ google-gmail: python c:\src\leeloo\mcp-servers\google\gmail_server.py (stdio) - Connected
✓ google-calendar: python c:\src\leeloo\mcp-servers\google\calendar_server.py (stdio) - Connected
✓ google-drive: python c:\src\leeloo\mcp-servers\google\drive_server.py (stdio) - Connected
✓ leeloo-outlook: python c:\src\leeloo\mcp-servers\outlook\server.py (stdio) - Connected
```

A green checkmark (`✓`) confirms proper connection.

**Option B - Manual Configuration (Advanced):**

Gemini CLI stores MCP server configuration in **project-local** files:
```
<project_root>/.gemini/mcp.json
```

**Quick command to edit:**
```powershell
# Navigate to your project
cd c:\src\leeloo

# Create directory if it doesn't exist
New-Item -ItemType Directory -Force -Path ".gemini"

# Edit MCP config file
notepad ".gemini\seeting.json"
```

**Example `.gemini/seeting.json` structure:**
```json
{
  "mcpServers": {
    "leeloo-skills": {
      "command": "python",
      "args": [
        "c:\\src\\leeloo\\skills\\skills_server.py"
      ],
      "env": {
        "PREMIUM_API_KEY": "leeloo_sk_live_4f8a9b2c1e3d7f6a",
        "PREMIUM_API_URL": "http://localhost:8000"
      }
    },
    "google-gmail": {
      "command": "python",
      "args": [
        "c:\\src\\leeloo\\mcp-servers\\google\\gmail_server.py"
      ]
    },
    "google-gcalendar": {
      "command": "python",
      "args": [
        "c:\\src\\leeloo\\mcp-servers\\google\\calendar_server.py"
      ]
    },
    "google-gdrive": {
      "command": "python",
      "args": [
        "c:\\src\\leeloo\\mcp-servers\\google\\drive_server.py"
      ]
    },
    "leeloo-outlook": {
      "command": "python",
      "args": [
        "c:\\src\\leeloo\\mcp-servers\\outlook\\outlook_server.py"
      ]
    },
    "leeloo-outlook-calendar": {
      "command": "python",
      "args": [
        "c:\\src\\leeloo\\mcp-servers\\outlook\\calendar_server.py"
      ]
    },
    "leeloo-outlook-todo": {
      "command": "python",
      "args": [
        "c:\\src\\leeloo\\mcp-servers\\outlook\\todo_server.py"
      ]
    }
  }
}
```

**📌 Important Notes:**

| Behavior | Meaning |
|----------|--------|
| Configuration is **project-local** | Each project directory can have different MCP setups |
| Does **NOT** modify server code | Files in `mcp-servers/` remain untouched |
| Does **NOT** affect global settings | Changes only apply to the current project |
| API key stored separately | See Step 3 for API key configuration |

### Step 5: Start Gemini CLI

```powershell
# Start interactive session
gemini chat

# Or start with MCP servers enabled
gemini chat --mcp
```

### Step 6: Test Your Setup

In the Gemini CLI session:
```
> list my email prompts
> show me my latest 10 emails
> load the batch cleanup prompt
> help me organize my inbox
```

### Gemini CLI Commands

**Basic Usage:**
```powershell
# Start chat with default model
gemini chat

# Use specific model
gemini chat --model gemini-2.0-flash-exp

# Enable MCP servers
gemini chat --mcp

# One-off prompt
gemini prompt "Summarize my latest emails"

# Use with specific MCP tools
gemini chat --mcp --tools outlook,gmail
```

**Configuration:**
```powershell
# Set API key
gemini config set apiKey YOUR_KEY

# Set default model
gemini config set model gemini-2.0-flash-exp

# List configuration
gemini config list

# Reset configuration
gemini config reset
```

**MCP Server Management:**
```powershell
# Navigate to project directory first
cd c:\src\leeloo

# Add an MCP server (project-local)
gemini mcp add <name> <command> <path>

# Examples:
gemini mcp add leeloo-skills python c:\src\leeloo\skills\skills_server.py
gemini mcp add google-gmail python c:\src\leeloo\mcp-servers\google\gmail_server.py
gemini mcp add google-calendar python c:\src\leeloo\mcp-servers\google\calendar_server.py
gemini mcp add leeloo-outlook python c:\src\leeloo\mcp-servers\outlook\server.py

# List all MCP servers in current project
gemini mcp list

# Start a specific server manually (usually auto-started)
gemini mcp start gmail

# Stop a server
gemini mcp stop gmail

# Remove an MCP server from project
gemini mcp remove <name>

# Example:
gemini mcp remove google-gmail

# Update server path (just re-run add command)
gemini mcp add google-gmail python D:\new\path\to\gmail_server.py
```

**Session Management:**
```powershell
# Save chat session
gemini chat --save-session my-email-cleanup

# Load previous session
gemini chat --load-session my-email-cleanup

# List saved sessions
gemini sessions list

# Delete a session
gemini sessions delete my-email-cleanup
```

---

## Approach 2: Using Gemini API Directly (Programmatic)

Leeloo has built-in Gemini integration that allows you to load prompts directly into Gemini and interact with your emails.

### Step 1: Get Your Gemini API Key

1. Go to [Google AI Studio](https://makersuite.google.com/app/apikey)
2. Sign in with your Google account
3. Click "Create API Key"
4. Copy your API key

### Step 2: Configure Environment

**Option A - Using .env file (Recommended):**

Create or edit `.env` file in your repository root:
```bash
GEMINI_API_KEY=your_api_key_here
```

**Option B - Set Windows Environment Variable:**
```powershell
[System.Environment]::SetEnvironmentVariable('GEMINI_API_KEY', 'your_api_key_here', 'User')
```

### Step 3: Use Gemini Integration via MCP Client

You can use any MCP-compatible client (like Claude Desktop) to access Leeloo's Gemini integration:

**In Claude Desktop or other MCP client:**

```
# List available prompts
list_prompts()

# Load a prompt into Gemini
load_prompt_to_gemini("prompt-batch")

# Send messages to Gemini
send_gemini_message("Show me my latest 10 emails and help me organize them")

# Check Gemini session
get_gemini_session_info()
```

### Step 4: Direct Python Usage

You can also use Gemini integration directly from Python:

```python
# Navigate to outlook or gmail server directory
cd c:\src\leeloo\mcp-servers\outlook

# Run Python
python

# In Python:
from gemini_client import GeminiClient
from prompt_manager import PromptManager

# Initialize
pm = PromptManager()
gc = GeminiClient()

# Load a prompt
prompt = pm.get_prompt("prompt-batch")
gc.load_prompt(prompt)

# Interact
response = gc.send_message("Help me clean up my inbox")
print(response['response'])
```

---

## Approach 3: Using MCP-Compatible Clients

Since Gemini doesn't have a native desktop application with MCP server support (as of December 2025), you can:

### Option A: Use Claude Desktop with Gemini Integration

Follow the Claude Desktop setup, then use Leeloo's Gemini integration tools:

1. Set up Claude Desktop (see `claude-desktop-setup.md`)
2. Configure `GEMINI_API_KEY` in your environment
3. Use Claude to access Leeloo's Gemini features:
   - `list_prompts`
   - `load_prompt_to_gemini`
   - `send_gemini_message`

### Option B: Use ChatGPT Desktop with Gemini Integration

Follow the ChatGPT Desktop setup, then use Leeloo's Gemini integration tools:

1. Set up ChatGPT Desktop (see `chatgpt-desktop-setup.md`)
2. Configure `GEMINI_API_KEY` in your environment
3. Use ChatGPT to access Leeloo's Gemini features

### Option C: Using Gemini CLI

See Approach 1 above for Gemini CLI setup with native MCP support.

### Option D: Direct API Integration

Build your own interface using Gemini API:

```python
import google.generativeai as genai

# Configure
genai.configure(api_key='your_api_key')

# Load Leeloo prompt
from prompt_manager import PromptManager
pm = PromptManager()
prompt_content = pm.get_prompt("prompt-batch")

# Create model with system instruction
model = genai.GenerativeModel(
    model_name='gemini-2.0-flash-exp',
    system_instruction=prompt_content
)

# Start chat
chat = model.start_chat(history=[])

# Send messages
response = chat.send_message("Show me my latest emails")
print(response.text)
```

---

## Configuration for Web-Based Usage

If you're using Gemini through web interfaces or APIs, you can still leverage Leeloo prompts:

### Step 1: Export Your Prompt

```powershell
# Navigate to repository
cd c:\src\leeloo

# Read a prompt
Get-Content "prompts\prompt-batch.md"
```

### Step 2: Copy to Gemini Web Interface

1. Go to [Gemini](https://gemini.google.com/)
2. Start a new chat
3. Paste the entire prompt content as your first message
4. Prefix it with: "Please act according to the following system instructions:"
5. Then interact normally

### Step 3: Use Gemini API in Scripts

Create a script to automate email management:

```python
# gemini_email_helper.py
import google.generativeai as genai
from pathlib import Path

# Load prompt
prompt_path = Path("prompts/prompt-batch.md")
prompt_content = prompt_path.read_text()

# Configure Gemini
genai.configure(api_key='your_api_key')
model = genai.GenerativeModel(
    model_name='gemini-2.0-flash-exp',
    system_instruction=prompt_content
)

# Start chat
chat = model.start_chat()

# Process emails
response = chat.send_message("List my latest 10 emails and suggest cleanup actions")
print(response.text)
```

---

## Environment Variables Setup

### Windows PowerShell (Permanent)

```powershell
# Set user environment variable
[System.Environment]::SetEnvironmentVariable('GEMINI_API_KEY', 'your_api_key_here', 'User')

# Verify
$env:GEMINI_API_KEY
```

### Windows PowerShell (Current Session)

```powershell
$env:GEMINI_API_KEY = "your_api_key_here"
```

### Using .env File

Create `.env` in your project root:
```bash
# Google Gemini API
GEMINI_API_KEY=your_api_key_here

# Alternative name (either will work)
GOOGLE_API_KEY=your_api_key_here

# Optional: Specify model
GEMINI_MODEL=gemini-2.0-flash-exp
```

Then use with python-dotenv:
```python
from dotenv import load_dotenv
load_dotenv()
```

---

## Available Gemini Models

As of December 2025:

- **gemini-2.0-flash-exp** (Recommended for speed)
- **gemini-pro** (Stable, general purpose)
- **gemini-pro-vision** (For image understanding)

To use a different model:
```python
load_prompt_to_gemini("prompt-batch", model_name="gemini-pro")
```

---

## Testing Your Setup

### Test Gemini CLI

```powershell
# Test basic Gemini CLI
gemini prompt "Hello, can you help me?"

# Test with MCP servers
gemini chat --mcp

# In the chat session, test MCP tools:
> list_prompts
> list_messages folder_id="inbox" max_results=5
```

### Test Gemini API Connection

```powershell
# Navigate to server directory
cd c:\src\leeloo\mcp-servers\outlook

# Test Python
python -c "from gemini_client import GeminiClient; gc = GeminiClient(); print('Gemini connected successfully!')"
```

### Test Prompt Loading

```powershell
python -c "from prompt_manager import PromptManager; pm = PromptManager(); print(pm.list_prompts())"
```

### Test Full Integration

```python
# test_gemini.py
from gemini_client import GeminiClient
from prompt_manager import PromptManager

# Initialize
pm = PromptManager()
gc = GeminiClient()

# Load prompt
prompt = pm.get_prompt("prompt-batch")
result = gc.load_prompt(prompt)
print(f"Prompt loaded: {result['success']}")

# Send test message
response = gc.send_message("Hello! Can you help me manage my emails?")
print(f"Response: {response['response']}")
```

---

## Troubleshooting

### Gemini CLI Specific Issues

#### Gemini CLI Not Found

```
'gemini' is not recognized as an internal or external command
```

**Solution:**
```powershell
# Check if Node.js is installed
node --version

# Reinstall Gemini CLI
npm install -g @google/generative-ai-cli

# Check npm global path
npm config get prefix

# Add to PATH if needed (replace path with your npm prefix)
$env:PATH += ";C:\Users\YourName\AppData\Roaming\npm"
```

#### MCP Servers Not Loading in Gemini CLI

**Solution:**
1. **Ensure you're in the correct project directory:**
   ```powershell
   cd c:\src\leeloo
   ```

2. **List configured servers:**
   ```powershell
   gemini mcp list
   ```
   Look for green checkmarks (`✓`) indicating "Connected" status.

3. **Verify Python paths are correct:**
   ```powershell
   python --version
   Test-Path "c:\src\leeloo\mcp-servers\google\gmail_server.py"
   Test-Path "c:\src\leeloo\skills\skills_server.py"
   ```

4. **Re-add server if needed:**
   ```powershell
   gemini mcp remove google-gmail
   gemini mcp add google-gmail python c:\src\leeloo\mcp-servers\google\gmail_server.py
   ```

5. **Check project-local config file:**
   ```powershell
   Test-Path ".gemini\mcp.json"
   Get-Content ".gemini\mcp.json"
   ```

# Start with MCP servers enabled:**
   ```powershell
   gemini chat --mcp
   ```

6. **Test specific servers:**
   ```powershell
   # Test with all servers
   gemini chat --mcp
   
   # Or test specific servers only
   gemini chat --mcp --tools leeloo-skills,google-gmail
   ```

#### Config File Location Issues

**Solution:**
```powershell
# Project-local configuration (recommended)
cd c:\src\leeloo

# Check if project config exists
Test-Path ".gemini\mcp.json"

# Create directory if needed
New-Item -ItemType Directory -Force -Path ".gemini"

# Edit project MCP config
notepad ".gemini\mcp.json"

# Global API key location (separate from MCP config)
$apiKeyConfig = "$env:USERPROFILE\.gemini\config.json"
Test-Path $apiKeyConfig
```

**Understanding Configuration Locations:**

| File | Purpose | Scope |
|------|---------|-------|
| `<project>/.gemini/mcp.json` | MCP server definitions | Project-local |
| `%USERPROFILE%\.gemini\config.json` | API key & global settings | User-global |

**Best Practice:** Use `gemini mcp add` commands instead of manual editing.

### API Key Not Found

```
Error: No API key provided
```

**Solution:**
- Check that `GEMINI_API_KEY` is set in your environment
- Verify with: `echo $env:GEMINI_API_KEY` (PowerShell)
- Or use `.env` file

### Module Not Found

```
ImportError: No module named 'google.generativeai'
```

**Solution:**
```powershell
pip install google-generativeai
```

### Authentication Error

```
Error: Invalid API key
```

**Solution:**
- Verify your API key at [Google AI Studio](https://makersuite.google.com/app/apikey)
- Generate a new key if needed
- Update your environment variable or `.env` file

### Rate Limiting

```
Error: Resource exhausted
```

**Solution:**
- Gemini has rate limits per minute/day
- Wait and retry
- Consider upgrading to paid tier for higher limits

---

## Complete Workflow Examples

### Using Gemini CLI for Email Management

**Start an interactive cleanup session:**
```powershell
# Start Gemini CLI with MCP servers
gemini chat --mcp

# In the session:
> load the batch cleanup prompt into our conversation
> show me my latest 10 emails from Outlook
> help me process these emails one by one

# Save the session for later
> save session as email-cleanup-dec7
```

**Batch operations:**
```powershell
gemini chat --mcp

> search for all emails from newsletter@example.com
> tag all those emails as "Newsletter"
> archive all emails tagged as Newsletter that are older than 30 days
```

**Switch between business contexts:**
```powershell
gemini chat --mcp --load-session sales-inbox

> load the sales team prompt
> process today's leads from my inbox
> tag high-priority leads

# Switch to support inbox
gemini chat --mcp --load-session support-inbox

> load the customer support prompt
> show me unread support tickets
> categorize by urgency
```

## What You Can Do with Gemini Integration

Once configured, you can:

✅ **Load Custom Prompts**
```python
load_prompt_to_gemini("prompt-batch")
load_prompt_to_gemini("prompt-sales-team")
```

✅ **Interactive Email Management**
```python
send_gemini_message("Show me my inbox and help organize it")
```

✅ **Batch Operations**
```python
send_gemini_message("Tag all emails from @example.com as 'Client X'")
```

✅ **Business-Specific Processing**
```python
load_prompt_to_gemini("prompt-customer-support")
send_gemini_message("Process today's support tickets")
```

✅ **Multi-Inbox Management**
```python
# Switch contexts by loading different prompts
load_prompt_to_gemini("prompt-business-a")
# ... work on business A emails
load_prompt_to_gemini("prompt-business-b")
# ... work on business B emails
```

---

## API Usage & Costs

### Free Tier
- 60 requests per minute
- 1,500 requests per day
- Suitable for personal use and testing

### Paid Tier
- Higher rate limits
- Production usage
- Check [Google AI Pricing](https://ai.google.dev/pricing) for details

---

## Best Practices

### For Gemini CLI

1. **Save sessions** - Save important email processing sessions
   ```powershell
   gemini chat --mcp --save-session session-name
   ```

2. **Use specific tools** - Load only needed MCP servers
   ```powershell
   # Load only email-related servers
   gemini chat --mcp --tools google-gmail,leeloo-outlook
   
   # Load skills and calendar servers
   gemini chat --mcp --tools leeloo-skills,google-calendar
   ```

3. **Name your sessions** - Use descriptive names
   - `email-cleanup-2025-12-07`
   - `sales-inbox-processing`
   - `support-tickets-urgent`

4. **Regular backups** - Backup your config and sessions
   ```powershell
   Copy-Item "$env:USERPROFILE\.gemini" "$env:USERPROFILE\.gemini-backup" -Recurse
   ```

### General Best Practices

1. **Use .env files** for API keys (don't commit to git)
2. **Rate limit awareness** - implement retry logic
3. **Prompt versioning** - track changes to your prompts
4. **Session management** - reset sessions between different tasks
5. **Error handling** - gracefully handle API errors

---

## Additional Resources

### Official Documentation
- **Gemini CLI GitHub:** https://github.com/google/generative-ai-cli
- **Gemini CLI Docs:** https://ai.google.dev/gemini-api/docs/cli
- **Google AI Studio:** https://makersuite.google.com/
- **Gemini API Docs:** https://ai.google.dev/docs
- **API Reference:** https://ai.google.dev/api/python/google/generativeai

### Leeloo Documentation
- **Gemini Integration:** See `/GEMINI_INTEGRATION.md`
- **Prompt Management:** See `/prompts/README.md`
- **Quick Start:** See `/QUICKSTART.md`
- **MCP Setup Overview:** See `/mcp-servers/docs/README.md`

---

## Platform Comparison

| Feature | Gemini CLI | API Direct | Via Claude/ChatGPT |
|---------|------------|------------|-------------------|
| MCP Support | ✅ Native | ❌ Manual | ✅ Via Host |
| Desktop UI | ✅ Terminal | ❌ Code Only | ✅ GUI |
| Session Save | ✅ Yes | ❌ No | ✅ Yes |
| Ease of Use | ⭐⭐⭐⭐ | ⭐⭐ | ⭐⭐⭐⭐⭐ |
| Customization | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ |
| Cost | Free tier | Free tier | Varies |

**Recommendation:**
- **For terminal users:** Gemini CLI
- **For GUI preference:** Claude Desktop (with Gemini integration)
- **For developers:** Direct API
- **For non-technical users:** Claude Desktop or ChatGPT Desktop

## Quick Reference Card

### Gemini CLI Cheat Sheet

```powershell
# Installation
npm install -g @google/generative-ai-cli

# Configuration
gemini config set apiKey YOUR_KEY
gemini config set model gemini-2.0-flash-exp

# MCP Server Management (run from project directory)
cd c:\src\leeloo
gemini mcp add gmail python c:\src\leeloo\mcp-servers\gmail\server.py
gemini mcp add outlook python c:\src\leeloo\mcp-servers\outlook\server.py
gemini mcp list                          # List project's MCP servers
gemini mcp start gmail                   # Manually start server
gemini mcp stop gmail                    # Stop server
gemini mcp remove gmail                  # Remove from project

# Start chat
gemini chat                              # Basic chat
gemini chat --mcp                        # With MCP servers
gemini chat --mcp --tools outlook,gmail  # Specific tools

# Session management
gemini chat --save-session NAME          # Save session
gemini chat --load-session NAME          # Load session
gemini sessions list                     # List sessions
gemini sessions delete NAME              # Delete session

# One-off commands
gemini prompt "Your prompt here"

# Help
gemini --help
gemini chat --help
gemini mcp --help
```

### Config File Locations

```
# MCP Server Configuration (project-local)
Windows: <project_root>\.gemini\mcp.json
Linux/Mac: <project_root>/.gemini/mcp.json

# API Key & Global Settings (user-global)
Windows: %USERPROFILE%\.gemini\config.json
Linux/Mac: ~/.gemini/config.json
```

### Quick Setup

```powershell
# 1. Install Gemini CLI
npm install -g @google/generative-ai-cli

# 2. Configure API key (global)
gemini config set apiKey YOUR_KEY

# 3. Navigate to your project
cd c:\src\leeloo

# 4. Add MCP servers (project-local)
gemini mcp add leeloo-skills python c:\src\leeloo\skills\skills_server.py
gemini mcp add google-gmail python c:\src\leeloo\mcp-servers\google\gmail_server.py
gemini mcp add google-calendar python c:\src\leeloo\mcp-servers\google\calendar_server.py
gemini mcp add google-drive python c:\src\leeloo\mcp-servers\google\drive_server.py
gemini mcp add leeloo-outlook python c:\src\leeloo\mcp-servers\outlook\server.py

# 5. Verify setup
gemini mcp list
# Expected output:
# ✓ leeloo-skills: python D:\...\skills_server.py (stdio) - Connected
# ✓ google-gmail: python D:\...\gmail_server.py (stdio) - Connected
# ✓ google-calendar: python D:\...\calendar_server.py (stdio) - Connected
# ✓ google-drive: python D:\...\drive_server.py (stdio) - Connected
# ✓ leeloo-outlook: python D:\...\server.py (stdio) - Connected

# 6. Start chat (from project directory)
gemini chat --mcp

# 7. Test in chat session
> list my email prompts
> show me my latest emails
```

**📌 Key Points:**
- API key is **user-global** (stored in `%USERPROFILE%\.gemini\config.json`)
- MCP servers are **project-local** (stored in `<project>/.gemini/mcp.json`)
- Always run `gemini` commands from your project directory
- Servers auto-start when you use `gemini chat --mcp`
