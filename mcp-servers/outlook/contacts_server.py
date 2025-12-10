#!/usr/bin/env python3
import os
import sys
import asyncio
import logging
import requests

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mcp.server import Server
from mcp.types import Tool, TextContent
import mcp.server.stdio

from auth import get_auth_headers

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stderr)]
)
logger = logging.getLogger('outlook-contacts-mcp')

GRAPH = "https://graph.microsoft.com/v1.0"

app = Server("outlook-contacts-mcp")

@app.list_tools()
async def list_tools() -> list[Tool]:
    return [
        Tool(
            name="list_contacts",
            description="List Outlook contacts (name, email, phone)",
            inputSchema={
                "type": "object",
                "properties": {
                    "top": {"type": "integer", "description": "Max results", "default": 50}
                },
                "required": []
            }
        ),
        Tool(
            name="search_contacts",
            description="Search contacts by display name or email (contains match)",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Name or email fragment to search"},
                    "top": {"type": "integer", "description": "Max results", "default": 50}
                },
                "required": ["query"]
            }
        )
    ]

@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
    try:
        if name == "list_contacts":
            headers = get_auth_headers()
            params = {"$top": arguments.get("top", 50)}
            url = f"{GRAPH}/me/contacts"
            resp = requests.get(url, headers=headers, params=params)
            if resp.status_code >= 400:
                return [TextContent(type="text", text=f"Error {resp.status_code}: {resp.text}")]
            data = resp.json().get("value", [])
            lines = []
            for c in data:
                name = c.get("displayName") or c.get("givenName") or "(no name)"
                emails = ", ".join([e.get("address") for e in c.get("emailAddresses", []) if e.get("address")])
                phones = ", ".join([p for p in c.get("businessPhones", []) if p])
                mobile = c.get("mobilePhone") or ""
                if mobile:
                    phones = (phones + (", " if phones else "") + mobile)
                lines.append(f"• {name}\n   Email: {emails or '—'}\n   Phone: {phones or '—'}")
            text = f"Contacts (max {params['$top']}):\n\n" + "\n\n".join(lines)
            return [TextContent(type="text", text=text)]
        elif name == "search_contacts":
            headers = get_auth_headers()
            # Use $search if available for richer search; fallback to filtering contains on displayName
            top = arguments.get("top", 50)
            query = arguments.get("query", "")
            params = {"$top": top}
            url = f"{GRAPH}/me/contacts"
            # Attempt to use OData contains on displayName and emailAddresses/address via $filter
            # Note: contains on complex types may be limited; we provide simple displayName match and post-filter emails.
            params["$filter"] = f"contains(displayName,'{query}')"
            resp = requests.get(url, headers=headers, params=params)
            if resp.status_code >= 400:
                return [TextContent(type="text", text=f"Error {resp.status_code}: {resp.text}")]
            data = resp.json().get("value", [])
            # Post-filter by email match if provided
            results = []
            qlower = query.lower()
            for c in data:
                name = c.get("displayName") or c.get("givenName") or "(no name)"
                emails_list = [e.get("address") for e in c.get("emailAddresses", []) if e.get("address")]
                emails = ", ".join(emails_list)
                phones = ", ".join([p for p in c.get("businessPhones", []) if p])
                mobile = c.get("mobilePhone") or ""
                if mobile:
                    phones = (phones + (", " if phones else "") + mobile)
                if qlower in (name or "").lower() or any(qlower in (em or "").lower() for em in emails_list):
                    results.append(f"• {name}\n   Email: {emails or '—'}\n   Phone: {phones or '—'}")
            text = f"Contacts search for '{query}' (max {top}):\n\n" + ("\n\n".join(results) if results else "No contacts matched.")
            return [TextContent(type="text", text=text)]
        else:
            return [TextContent(type="text", text=f"Unknown tool: {name}")]
    except Exception as e:
        logger.error(f"Error executing tool {name}: {e}")
        return [TextContent(type="text", text=f"Error: {e}")]

async def main():
    async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
        await app.run(
            read_stream,
            write_stream,
            app.create_initialization_options()
        )

if __name__ == "__main__":
    asyncio.run(main())
