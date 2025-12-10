# Leeloo by LynxDI — The Privacy-First Email AI Assistant

**Leeloo** is born from real deployments. When [Lynx DI](https://www.lynxdi.com) deploys Forward Deployed Engineers on-site to discover hidden opportunities in business data, we saw the same problems everywhere:
- ❌ Privacy concerns block adoption
- ❌ Email automation breaks when patterns change
- ❌ AI tools forget what you teach them
- ❌ Vendor lock-in limits flexibility


**So we built Leeloo** — and open-sourced it from day one.
---
Powered by **MCP (Model Context Protocol)**, Leeloo is a fully open AI-assistant ecosystem that connects **Claude, ChatGPT, Gemini**, and any MCP-compatible model to your email, calendar, and productivity tools — **without sending a single byte of your private data to the cloud**.

It **learns from your corrections**, adapts to your workflow, and lives inside the systems you already use — with **complete data sovereignty** and **zero vendor lock-in**.

### 🧡 Lynx DI • Leeloo • You

> **Lynx DI** — Proivide data intelligence  
> **Leeloo** — Turn that discovery into personal, executable intelligence  
> **You** — Stay in control at every step

-  **Privacy-first** — Your infrastructure, your data, zero hidden logging  
-  **AI-agnostic** — Works with Claude, ChatGPT, Gemini, or any AI via MCP  
-  **Simple by design** — No new UI to learn, works through tools you already use.   
-  **Human intelligence as code** — Domain expertise captured, versioned, and executed  
-  **Personal skill tuning** — Customize skills to your workflow, share when ready  
-  **Self-hostable** — On your laptop, on-premises, private cloud, or airgap environment  
-  **Compliance-ready** — HIPAA, GDPR, SOC 2 architecture  
-  **Fully open-source** — No hidden binaries, auditable Python code (Apache 2.0)  
-  **Universal protocol** — One integration, any AI provider
> **Core principle: Codify expertise. Execute intelligence. Technology should be transparent.**

---

## 🌟 Why Leeloo?

**Email apps have filters. AI tools have chatbots. Why do we need Leeloo?**

Because **neither solves the real problem**: building automation that learns from you, respects your privacy, and works across all your tools.

| Traditional Solutions                                                       | Leeloo (Personal Intelligence)                                          |
| --------------------------------------------------------------------------- | ----------------------------------------------------------------------- |
| **Static Rules (Gmail/Outlook filters)**                                    |                                                                         |
| You create: "If from boss@company, mark urgent"                             | You teach: "No, that one wasn't urgent"                                 |
| Rule applies blindly to everything                                          | **Learns context**: Boss + meeting = urgent, boss + FYI = not urgent    |
| 50 rules later = unmanageable chaos                                         | **One skill** that keeps learning from corrections                      |
| Breaks when senders change jobs or patterns shift                           | **Adapts automatically** to new patterns                                |
| You're the IT admin maintaining rules forever                               | **It learns, you correct** — partnership, not maintenance               |
| **Modern AI Solutions (GPT wrappers)**                                      |                                                                         |
| "Good for brainstorming… but forgets everything I teach it." — MIT Research | Skills **remember & improve** from *your* corrections                   |
| Same behavior for every user                                                | **Instantly adapts** to your personal workflow                          |
| Vendor lock-in — you're stuck with one AI provider                          | **Switch providers anytime** — skills keep working                      |
| Cloud storage & telemetry — your data leaves your control                   | **Local learning** — your infra, your keys, zero telemetry              |
| Requires learning a new UI — disruptive & slow adoption                     | **No new UX** — works inside the tools you already use               |
| Full-stack rebuilds — slow & expensive for startups                         | **MCP-native** — leverage existing apps, focus only on skill logic      |
| Developers waste time on UI/tooling instead of real value                   | We move fast: **all energy goes to skill improvement** (where value is) |
| High operational cost for maintaining custom AI apps                        | **Lean, efficient** — no duplicated UI infrastructure or SaaS overhead  |

> **The difference:** Rule systems make you a programmer. AI chatbots forget you.  
> **Leeloo makes you a teacher** — and gives every user their own AI that learns from *them*.
---
## One Connection, Endless Possibilities

Leeloo connects **all your data sources** through a single protocol (MCP):

- **Email** — Gmail, Outlook, any IMAP
- **Calendar** — Google Calendar, Outlook Calendar
- **Contacts** — Google Contacts, Outlook Contacts  
- **Tasks** — Jira, Asana, Microsoft To Do
- **Chat** — Slack, Teams (coming soon)
- **Files** — Google Drive, OneDrive (coming soon)

> **Connect once. Use everywhere.**
---

## Personal Skills: AI That Learns *Your* Style

Instead of one generic prompt for everyone…

> Leeloo gives **each user their own skill library**.
> Every correction becomes a **new rule** in your personal version.

**Example — Inbox Cleanup Skill:**

| Base Skill Action      | Your Correction      | Your Skill Learns                |
| ---------------------- | -------------------- | -------------------------------- |
| Archive newsletter     | “No, keep this one”  | `weekly.com` = always important  |
| Mark “urgent” priority | “This isn’t urgent”  | Intern senders = normal priority |
| Delete vendor promo    | “Keep for reference” | Vendor + attachment = keep       |

**Result after Week 4:**
~95% accuracy on **your** inbox
— without writing a single rule.

---

## 🔄 Your Sharing Control

**You decide if/when/how to share your skill logic — never your data.**

| Level                | Who benefits | Typical uses                                     |
| -------------------- | ------------ | ------------------------------------------------ |
| Private (default)    | *Just you*   | Your preferences & workflow patterns             |
| Team                 | Small groups | Sales outreach, support macros, recruiting flows |
| Company              | Org-wide     | Compliance-approved workflows                    |
| Public               | Anyone       | Generic domain logic, never personal data        |

> Personal patterns stay encrypted, local, and **never leave your infrastructure**.

---

## Works With Any AI — No Vendor Lock-In

* Bring your own model: Claude, ChatGPT, Gemini, local LLMs…
* Personal skills **keep working even if you switch providers**
* One integration = all current & future AI options

**Your workflows belong to you — not the model vendor.**

---

## Security & Privacy

* **Runs locally** on your machine or private infra
* **Zero telemetry** — nothing sent back to us, ever
* **You** hold the encryption keys
* **PII never leaves** your environment
* **Compliance-ready** architecture (HIPAA/GDPR/SOC2)

> Perfect for healthcare, finance, legal, and air-gapped environments.

---

## Tech Highlights

* **Fully open-source** — 100% Python, no hidden binaries (Apache 2.0)
* **MCP-native** — One protocol, limitless tools & models
* **Invisible UX** — Works inside Gmail, Outlook, Calendar, Drive, Slack
* **Skill versioning** — Fork, customize, rollback like Git
* **Continuous learning** — Your corrections = your automation rules
* **Modular infrastructure** — Pick only the servers you need

---

## Quick Start (2 minutes)

```bash
git clone https://github.com/leeloo-ai/leeloo.git
cd leeloo/python
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Connect a data source (e.g. Gmail):

```bash
cd mcp-servers/gmail
python auth.py
```

Then in Claude / ChatGPT:

```text
"Show me my available Leeloo skills."
"Fork 'Inbox Cleanup' to my personal library."
"Clean my inbox."
```

Correct mistakes → **it learns your preferences** autonomously.

---

## Pricing

| Tier                    | Who it’s for                      |      Price |
| ----------------------- | --------------------------------- | ---------: |
| **Free (Open Source)**  | Developers & privacy enthusiasts  |     **$0** |
| **Pro (Expert Skills)** | Professionals & small teams       |  **$45/mo**<br>**$0 for contributors** |
| **Enterprise**          | Regulated industries & large orgs | **Contact us**</br> **$0 for contributors**|

**Free forever:**

* MCP servers
* Personal skill system
* Local learning

**Pro funds:**

* Expert base skill development (40–80 hours per skill)
* Validation with domain experts
* Continuous upgrades based on network learning

**Contributors get Pro free.**

---

## Why Contribute?

You’re not just getting features — you’re helping build the **largest open intelligence network** on Earth.

Contribute code, docs, skills, or feedback → **earn Pro**.

> Intelligence should be owned by the people who create it.


---

<div align="center">

**🟠 Personal Intelligence. Expert Foundation. Open Ecosystem.**  
*Your skills learn from you. Your team learns from each other. The industry learns from everyone.*

[GitHub](https://github.com/LynxDI/leeloo) · [Lynx Di](https://www.lynxdi.com)

</div>

