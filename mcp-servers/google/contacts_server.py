#!/usr/bin/env python3
"""
Google Contacts MCP Server - Windows Compatible

Provides MCP tools for managing Google Contacts using the People API.
"""

import sys
import os

# Fix Windows asyncio issues before importing asyncio
if sys.platform.startswith('win'):
    import asyncio
    # Set the event loop policy to selector for Windows compatibility
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

import asyncio
import logging
from typing import Any, Dict, List, Optional

# Import MCP components
from mcp.server.models import InitializationOptions
from mcp.server import NotificationOptions, Server
from mcp.types import Tool, TextContent
import mcp.types as types
from mcp.server.stdio import stdio_server

# Import Google Auth
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from auth import get_google_credentials

# Configure minimal logging to avoid console issues
logging.basicConfig(level=logging.CRITICAL)
logger = logging.getLogger("google-contacts-mcp")

class GoogleContactsMCP:
    """Google Contacts MCP Server - Windows Compatible."""
    
    def __init__(self):
        self.service = None
        self.server = Server("google-contacts-mcp")
        self._setup_handlers()
    
    def _setup_handlers(self):
        """Setup MCP handlers."""
        
        @self.server.list_tools()
        async def handle_list_tools() -> List[Tool]:
            """List available Google Contacts tools."""
            return [
                Tool(
                    name="list_contacts",
                    description="List Google Contacts with name, email, and phone information",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "page_size": {
                                "type": "integer",
                                "description": "Maximum number of contacts to return (default: 50, max: 1000)",
                                "default": 50
                            },
                            "page_token": {
                                "type": "string",
                                "description": "Token for pagination to get next page of results",
                                "default": ""
                            }
                        },
                        "required": []
                    }
                ),
                Tool(
                    name="search_contacts",
                    description="Search contacts by name or email (case-insensitive contains match)",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "query": {
                                "type": "string",
                                "description": "Name or email fragment to search for"
                            },
                            "page_size": {
                                "type": "integer",
                                "description": "Maximum number of results (default: 50)",
                                "default": 50
                            }
                        },
                        "required": ["query"]
                    }
                ),
                Tool(
                    name="get_contact",
                    description="Get detailed information for a specific contact by resource name",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "resource_name": {
                                "type": "string",
                                "description": "Contact resource name (e.g., 'people/c1234567890')"
                            }
                        },
                        "required": ["resource_name"]
                    }
                ),
                Tool(
                    name="create_contact",
                    description="Create a new contact with name, email, and phone",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "given_name": {
                                "type": "string",
                                "description": "First name"
                            },
                            "family_name": {
                                "type": "string",
                                "description": "Last name"
                            },
                            "email": {
                                "type": "string",
                                "description": "Email address"
                            },
                            "phone": {
                                "type": "string",
                                "description": "Phone number"
                            }
                        },
                        "required": []
                    }
                ),
                Tool(
                    name="update_contact",
                    description="Update an existing contact",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "resource_name": {
                                "type": "string",
                                "description": "Contact resource name to update"
                            },
                            "given_name": {
                                "type": "string",
                                "description": "Updated first name"
                            },
                            "family_name": {
                                "type": "string",
                                "description": "Updated last name"
                            },
                            "email": {
                                "type": "string",
                                "description": "Updated email address"
                            },
                            "phone": {
                                "type": "string",
                                "description": "Updated phone number"
                            }
                        },
                        "required": ["resource_name"]
                    }
                ),
                Tool(
                    name="delete_contact",
                    description="Delete a contact by resource name",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "resource_name": {
                                "type": "string",
                                "description": "Contact resource name to delete"
                            }
                        },
                        "required": ["resource_name"]
                    }
                )
            ]
        
        @self.server.call_tool()
        async def handle_call_tool(name: str, arguments: dict) -> List[types.TextContent]:
            """Handle tool calls."""
            try:
                # Initialize service if needed
                if not self.service:
                    creds = get_google_credentials()
                    # Add contacts scope if not already present
                    self.service = build('people', 'v1', credentials=creds)
                
                if name == "list_contacts":
                    return await self._list_contacts(arguments)
                elif name == "search_contacts":
                    return await self._search_contacts(arguments)
                elif name == "get_contact":
                    return await self._get_contact(arguments)
                elif name == "create_contact":
                    return await self._create_contact(arguments)
                elif name == "update_contact":
                    return await self._update_contact(arguments)
                elif name == "delete_contact":
                    return await self._delete_contact(arguments)
                else:
                    return [types.TextContent(
                        type="text",
                        text=f"Unknown tool: {name}"
                    )]
            except Exception as e:
                logger.error(f"Error in {name}: {str(e)}")
                return [types.TextContent(
                    type="text",
                    text=f"Error: {str(e)}"
                )]
    
    async def _list_contacts(self, args: dict) -> List[types.TextContent]:
        """List contacts."""
        page_size = args.get("page_size", 50)
        page_token = args.get("page_token", "")
        
        params = {
            "resourceName": "people/me",
            "pageSize": min(page_size, 1000),
            "personFields": "names,emailAddresses,phoneNumbers"
        }
        
        if page_token:
            params["pageToken"] = page_token
        
        results = self.service.people().connections().list(**params).execute()
        connections = results.get("connections", [])
        next_page_token = results.get("nextPageToken", "")
        
        if not connections:
            return [types.TextContent(
                type="text",
                text="No contacts found."
            )]
        
        lines = []
        for person in connections:
            name = self._get_name(person)
            emails = self._get_emails(person)
            phones = self._get_phones(person)
            resource_name = person.get("resourceName", "")
            
            lines.append(
                f"• {name}\n"
                f"   Resource: {resource_name}\n"
                f"   Email: {emails or '—'}\n"
                f"   Phone: {phones or '—'}"
            )
        
        result_text = f"Contacts (showing {len(connections)}):\n\n" + "\n\n".join(lines)
        
        if next_page_token:
            result_text += f"\n\n💡 More results available. Use page_token: {next_page_token}"
        
        return [types.TextContent(type="text", text=result_text)]
    
    async def _search_contacts(self, args: dict) -> List[types.TextContent]:
        """Search contacts by name or email."""
        query = args.get("query", "").lower()
        page_size = args.get("page_size", 50)
        
        # List all contacts and filter
        results = self.service.people().connections().list(
            resourceName="people/me",
            pageSize=min(page_size * 2, 1000),  # Fetch more to account for filtering
            personFields="names,emailAddresses,phoneNumbers"
        ).execute()
        
        connections = results.get("connections", [])
        
        # Filter by query
        matched = []
        for person in connections:
            name = self._get_name(person).lower()
            emails = self._get_emails(person).lower()
            
            if query in name or query in emails:
                matched.append(person)
                if len(matched) >= page_size:
                    break
        
        if not matched:
            return [types.TextContent(
                type="text",
                text=f"No contacts matched query: '{args.get('query')}'"
            )]
        
        lines = []
        for person in matched:
            name = self._get_name(person)
            emails = self._get_emails(person)
            phones = self._get_phones(person)
            resource_name = person.get("resourceName", "")
            
            lines.append(
                f"• {name}\n"
                f"   Resource: {resource_name}\n"
                f"   Email: {emails or '—'}\n"
                f"   Phone: {phones or '—'}"
            )
        
        result_text = f"Contacts search for '{args.get('query')}' ({len(matched)} found):\n\n" + "\n\n".join(lines)
        return [types.TextContent(type="text", text=result_text)]
    
    async def _get_contact(self, args: dict) -> List[types.TextContent]:
        """Get detailed contact information."""
        resource_name = args.get("resource_name")
        
        person = self.service.people().get(
            resourceName=resource_name,
            personFields="names,emailAddresses,phoneNumbers,addresses,organizations,birthdays"
        ).execute()
        
        name = self._get_name(person)
        emails = self._get_emails(person)
        phones = self._get_phones(person)
        
        # Get additional details
        addresses = []
        for addr in person.get("addresses", []):
            addr_str = addr.get("formattedValue", "")
            if addr_str:
                addresses.append(addr_str)
        
        organizations = []
        for org in person.get("organizations", []):
            org_name = org.get("name", "")
            title = org.get("title", "")
            org_str = f"{org_name}" + (f" ({title})" if title else "")
            if org_str:
                organizations.append(org_str)
        
        birthdays = []
        for bday in person.get("birthdays", []):
            date = bday.get("date", {})
            if date:
                month = date.get("month", "")
                day = date.get("day", "")
                year = date.get("year", "")
                bday_str = f"{month}/{day}" + (f"/{year}" if year else "")
                birthdays.append(bday_str)
        
        result = f"Contact Details:\n\n"
        result += f"Name: {name}\n"
        result += f"Resource: {resource_name}\n"
        result += f"Email: {emails or '—'}\n"
        result += f"Phone: {phones or '—'}\n"
        
        if addresses:
            result += f"Address: {', '.join(addresses)}\n"
        if organizations:
            result += f"Organization: {', '.join(organizations)}\n"
        if birthdays:
            result += f"Birthday: {', '.join(birthdays)}\n"
        
        return [types.TextContent(type="text", text=result)]
    
    async def _create_contact(self, args: dict) -> List[types.TextContent]:
        """Create a new contact."""
        contact_body = {}
        
        # Add name
        if args.get("given_name") or args.get("family_name"):
            contact_body["names"] = [{
                "givenName": args.get("given_name", ""),
                "familyName": args.get("family_name", "")
            }]
        
        # Add email
        if args.get("email"):
            contact_body["emailAddresses"] = [{
                "value": args.get("email")
            }]
        
        # Add phone
        if args.get("phone"):
            contact_body["phoneNumbers"] = [{
                "value": args.get("phone")
            }]
        
        if not contact_body:
            return [types.TextContent(
                type="text",
                text="Error: At least one field (name, email, or phone) is required to create a contact."
            )]
        
        result = self.service.people().createContact(body=contact_body).execute()
        resource_name = result.get("resourceName", "")
        
        name = self._get_name(result)
        return [types.TextContent(
            type="text",
            text=f"✅ Contact created successfully!\n\nName: {name}\nResource: {resource_name}"
        )]
    
    async def _update_contact(self, args: dict) -> List[types.TextContent]:
        """Update an existing contact."""
        resource_name = args.get("resource_name")
        
        # First, get the current contact
        person = self.service.people().get(
            resourceName=resource_name,
            personFields="names,emailAddresses,phoneNumbers"
        ).execute()
        
        etag = person.get("etag")
        update_body = {"etag": etag}
        update_fields = []
        
        # Update name
        if args.get("given_name") or args.get("family_name"):
            update_body["names"] = [{
                "givenName": args.get("given_name", ""),
                "familyName": args.get("family_name", "")
            }]
            update_fields.append("names")
        
        # Update email
        if args.get("email"):
            update_body["emailAddresses"] = [{
                "value": args.get("email")
            }]
            update_fields.append("emailAddresses")
        
        # Update phone
        if args.get("phone"):
            update_body["phoneNumbers"] = [{
                "value": args.get("phone")
            }]
            update_fields.append("phoneNumbers")
        
        if not update_fields:
            return [types.TextContent(
                type="text",
                text="Error: At least one field to update (name, email, or phone) is required."
            )]
        
        result = self.service.people().updateContact(
            resourceName=resource_name,
            updatePersonFields=",".join(update_fields),
            body=update_body
        ).execute()
        
        name = self._get_name(result)
        return [types.TextContent(
            type="text",
            text=f"✅ Contact updated successfully!\n\nName: {name}\nResource: {resource_name}"
        )]
    
    async def _delete_contact(self, args: dict) -> List[types.TextContent]:
        """Delete a contact."""
        resource_name = args.get("resource_name")
        
        self.service.people().deleteContact(resourceName=resource_name).execute()
        
        return [types.TextContent(
            type="text",
            text=f"✅ Contact deleted successfully!\n\nResource: {resource_name}"
        )]
    
    def _get_name(self, person: dict) -> str:
        """Extract name from person resource."""
        names = person.get("names", [])
        if names:
            name = names[0]
            display_name = name.get("displayName", "")
            if display_name:
                return display_name
            given = name.get("givenName", "")
            family = name.get("familyName", "")
            return f"{given} {family}".strip() or "(no name)"
        return "(no name)"
    
    def _get_emails(self, person: dict) -> str:
        """Extract emails from person resource."""
        emails = person.get("emailAddresses", [])
        email_list = [e.get("value", "") for e in emails if e.get("value")]
        return ", ".join(email_list)
    
    def _get_phones(self, person: dict) -> str:
        """Extract phone numbers from person resource."""
        phones = person.get("phoneNumbers", [])
        phone_list = [p.get("value", "") for p in phones if p.get("value")]
        return ", ".join(phone_list)
    
    async def run(self):
        """Run the MCP server using stdio transport."""
        async with stdio_server() as (read_stream, write_stream):
            await self.server.run(
                read_stream,
                write_stream,
                InitializationOptions(
                    server_name="google-contacts-mcp",
                    server_version="1.0.0",
                    capabilities=self.server.get_capabilities(
                        notification_options=NotificationOptions(),
                        experimental_capabilities={},
                    )
                )
            )

async def main():
    """Main entry point."""
    mcp = GoogleContactsMCP()
    await mcp.run()

if __name__ == "__main__":
    asyncio.run(main())
