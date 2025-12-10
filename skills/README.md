# 🧩 Skill MCP System

## Overview

The Skill MCP System follows a clean 3-layer architecture that separates provider APIs, skill definitions, and orchestration logic. This design enables:

- **Dynamic skill loading** - Add new skills without code changes
- **Free/paid tier management** - Control access based on user plans
- **Provider-agnostic prompts** - Same skills work with Gmail, Outlook, etc.
- **AI-agnostic design** - Skills work with Claude, Gemini, ChatGPT, etc.

## Architecture

### 1️⃣ Provider MCPs (Low-level API access)
- **Gmail MCP** (`mcp-servers/gmail/server.py`) - Gmail API operations
- **Outlook MCP** (`mcp-servers/outlook/server.py`) - Outlook/Graph API operations
- These provide raw email operations: list, get, send, delete, archive, label, etc.
- **No prompts or AI logic** - just data access

### 2️⃣ Skill Files (YAML-based prompts)
- Located in `skills/` directory
- Each skill = one YAML file with:
  - ID, name, domain, tier (free/paid)
  - Input schema (parameters)
  - Prompt template
- Examples:
  - `skills/mail/inbox_cleanup_basic.yaml` (free)
  - `skills/mail/inbox_cleanup_pro.yaml` (paid)

### 3️⃣ Skill MCP Server (Orchestrator)
- **`skills_server.py`** - Main orchestrator
- Loads all skills dynamically at startup
- Exposes each skill as a separate MCP tool
- Enforces free/paid access control
- Returns prompts to Claude/AI agents

## How It Works

### User Flow Example

1. **User says**: "Clean my Gmail inbox"

2. **Claude calls Skill MCP**: `mail_inbox_cleanup_basic(provider="gmail")`

3. **Skill MCP responds** with the prompt:
   ```json
   {
     "success": true,
     "skill_id": "mail.inbox_cleanup.basic",
     "prompt": "You are an Inbox Cleanup Assistant...",
     "instructions": "Use Gmail MCP tools to execute..."
   }
   ```

4. **Claude reads the prompt** and understands its role

5. **Claude calls Gmail MCP tools** to execute actions:
   - `list_messages()`
   - `get_message(id)`
   - `archive_message(id)`
   - `modify_message_labels(id, add_labels=["To-Read"])`

6. **Claude reports results** to user

### Available Skills

#### Mail Skills

**Free Tier** (`mail.inbox_cleanup.basic`):
- One-by-one email processing
- Manual review and confirmation
- Basic actions (archive, delete, label, reply)
- Up to 10 emails per batch

**Pro Tier** (`mail.inbox_cleanup.pro`):
- Everything in Free
- Batch processing and bulk operations
- Smart rules and pattern matching
- Multi-sender filters
- Advanced automation
- Unlimited batch size

**Free Tier - Cross-Domain** (`mail.inbox_cleanup_with_calendar`):
- Combines inbox cleanup with calendar management
- Create appointments from important emails
- Detect meeting requests, deadlines, and action items
- Link emails to calendar events
- One-by-one processing with calendar integration
- Requires both email provider (Gmail/Outlook) and calendar provider (Google Calendar)

#### Calendar Skills

**Free Tier** (`calendar.schedule_assistant.basic`):
- View schedule and upcoming events
- Create individual calendar events
- Update or delete events
- Check availability and suggest meeting times
- Basic reminder management
- Up to 10 events per query

**Pro Tier** (`calendar.schedule_assistant.pro`):
- Everything in Free
- Batch create/update/delete multiple events
- Smart scheduling with conflict detection
- Automated recurring event management
- Calendar analytics and time insights
- Multi-calendar coordination
- Unlimited event operations

### Access Control

Controlled via `config/entitlements.yaml`:

```yaml
plans:
  free:
    allowed_tiers: ["free"]
  pro:
    allowed_tiers: ["free", "paid"]
```

Set user plan via environment variable:
```powershell
# Windows PowerShell - Temporary (current session)
$env:LEELOO_USER_PLAN = "pro"

# Or set permanently (all sessions)
[System.Environment]::SetEnvironmentVariable('LEELOO_USER_PLAN', 'pro', 'User')

# For free plan
$env:LEELOO_USER_PLAN = "free"
```

## Setup

### 1. Install Dependencies

```powershell
cd skills
pip install -r requirements.txt
```

### 2. Configure MCP Client
See [Claude Desktop Setup Guide](../docs/claude-desktop-setup.md) for configuration details.

### 3. Restart Your AI Client

Restart Claude Desktop, Gemini CLI, or your AI client to load the new MCPs.

## Usage Examples

### List Available Skills

```
"Show me what email skills are available"
```

Or use the dedicated tool to see all skills organized by tier and priority:

```
Use the "list_all_available_skills" MCP tool to show my skills organized by tier and priority
```

Claude will call `mail_inbox_cleanup_basic` or `mail_inbox_cleanup_pro` to see available skills.

### Use a Skill

**Mail Skills:**
```
"Clean up my Gmail inbox using the basic cleanup"
```

Claude will:
1. Call Skill MCP: `mail_inbox_cleanup_basic(provider="gmail")`
2. Receive the prompt
3. Use Gmail MCP tools to execute the cleanup

**Calendar Skills:**
```
"Show me my schedule for tomorrow"
"Create a meeting for 3pm today"
```

Claude will:
1. Call Skill MCP: `calendar_schedule_assistant_basic()`
2. Receive the prompt
3. Use Google Calendar MCP tools to manage events

**Cross-Domain Skills (Mail + Calendar):**
```
"Clean up my inbox and create appointments for important emails"
"Process my Gmail and schedule follow-ups on my calendar"
```

Claude will:
1. Call Skill MCP: `mail_inbox_cleanup_with_calendar(email_provider="gmail", calendar_provider="gcalendar")`
2. Receive the prompt with both email and calendar capabilities
3. Use Gmail MCP tools to process emails and Google Calendar MCP tools to create appointments

### Try Pro Features (Paid Plan Only)

**Mail Pro:**
```
"Batch archive all emails from newsletters@company.com"
```

**Calendar Pro:**
```
"Block 2 hours every morning next week for focus time"
"Find best time for a 1-hour meeting with John, Sarah, and Mike"
```

If you're on the free plan, you'll see:
```
🔒 'Inbox cleanup (pro)' requires a Pro plan. 
Please upgrade to access advanced features with batch processing and automation.
```

## Creating New Skills

### 1. Create YAML File

Create `skills/mail/my_new_skill.yaml`:

```yaml
id: mail.my_new_skill
name: "My New Skill"
domain: "mail"
tier: "free"
description: "Description of what this skill does"
input_schema:
  type: object
  properties:
    provider:
      type: string
      enum: ["gmail", "outlook"]
  required: ["provider"]
prompt_template: |
  You are a helpful assistant that...
  
  Use {provider} MCP tools to:
  - list_messages()
  - get_message(id)
  - etc.
```

### 2. Restart Skill MCP Server

The skill will be automatically loaded and exposed as a tool.

No code changes needed!

## Benefits

✅ **No code changes** to add new skills - just add YAML files
✅ **Clean separation** - providers don't know about prompts
✅ **Flexible monetization** - easy free/paid tier control
✅ **AI-agnostic** - works with any AI agent (Claude, Gemini, ChatGPT)
✅ **Provider-agnostic** - same skill works with Gmail, Outlook, etc.
✅ **Easy testing** - each layer can be tested independently
✅ **Scalable** - add new domains (calendar, teams) without modifying existing code

## Migration Notes

### What Changed

**Before**:
- Prompt management code was embedded in Gmail/Outlook servers
- Gemini client was tightly coupled to provider MCPs
- Prompts were markdown files loaded at runtime
- Adding new prompts required code changes

**After**:
- Provider MCPs are clean (Gmail, Outlook) - only API operations
- Skills are separate YAML files with prompts
- Skill MCP orchestrates everything
- Adding new skills = adding YAML files (no code)

### Files Removed

- `mcp-servers/gmail/prompt_manager.py` (logic moved to skills_server.py)
- `mcp-servers/gmail/gemini_client.py` (removed - AI-agnostic now)
- `mcp-servers/outlook/prompt_manager.py` (logic moved to skills_server.py)
- `mcp-servers/outlook/gemini_client.py` (removed - AI-agnostic now)
- Old authentication files renamed to `auth.py` for consistency

### Authentication

All provider MCPs use consistent `auth.py` files:
- **Google Services (Gmail/Calendar/Drive)**: Shared OAuth 2.0 authentication in `mcp-servers/google/`
  - Single `credentials.json` and `token.json` for all Google services
  - Run `python mcp-servers/google/auth.py` once to authenticate all Google services
- **Outlook**: Microsoft Device Code Flow with cached tokens in `mcp-servers/outlook/`
  - Run `python mcp-servers/outlook/auth.py` to authenticate

## Troubleshooting

### Skills not showing up

1. Check that `skills_server.py` is running:
   ```powershell
   python skills_server.py
   ```

2. Check logs in `skills_mcp_error.log`

3. Verify YAML files are valid:
   ```powershell
   python -c "import yaml; yaml.safe_load(open('skills/mail/inbox_cleanup_basic.yaml'))"
   ```

### Clear premium skills cache

If premium skills are not updating or you need to force a fresh download:

```powershell
Remove-Item "$env:USERPROFILE\.leeloo\premium_skills\*.enc" -Force
```

Then restart your MCP server (Claude Desktop or Gemini Desktop).

### Access denied errors

Check ````powershell
echo $env:```

### Provider MCP errors

Provider MCPs (Gmail, Outlook) are independent. Check their logs separately.

## Future Enhancements

- [ ] Add calendar skills
- [ ] Add teams/slack skills  
- [ ] Support for custom entitlement logic
- [ ] Skill versioning
- [ ] Skill marketplace
- [ ] Usage analytics per skill
- [ ] A/B testing for prompts
