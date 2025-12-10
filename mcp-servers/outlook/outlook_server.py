#!/usr/bin/env python3
"""
Outlook MCP Server

Based on the Gmail MCP Server template.
Uses Microsoft Graph API via standard HTTP requests.
"""

import sys
import os

# Fix Windows asyncio issues before importing asyncio
if sys.platform.startswith('win'):
    import asyncio
    # Set the event loop policy to selector for Windows compatibility
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

import asyncio
import json
import logging
import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv

# Import MCP components
from mcp.server.models import InitializationOptions
from mcp.server import NotificationOptions, Server
from mcp.types import Resource, Tool, TextContent
import mcp.types as types
from mcp.server.stdio import stdio_server

# Import Outlook Auth
from auth import get_auth_headers

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    stream=sys.stderr
)
logger = logging.getLogger("outlook-mcp")

GRAPH_API_URL = "https://graph.microsoft.com/v1.0"

class OutlookMCP:
    """Outlook MCP Server."""
    
    def __init__(self):
        self.headers = None
        self.server = Server("outlook-mcp")
        self._setup_handlers()
    
    def _setup_handlers(self):
        """Setup MCP handlers."""
        
        @self.server.list_tools()
        async def handle_list_tools() -> list[Tool]:
            return [
                Tool(
                    name="list_messages",
                    description="Get a list of messages from Outlook (paged, sorted by date). Returns up to max_results messages with pagination support.",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "folder_id": {"type": "string", "description": "Folder ID or name (inbox, archive, deleteditems, drafts, sentitems). Default: inbox."},
                            "max_results": {"type": "integer", "default": 10, "description": "Maximum number of messages to return (1-50)."},
                            "search_query": {"type": "string", "description": "OData filter query (e.g., \"from/emailAddress/address eq 'boss@company.com'\")."},
                            "skip_token": {"type": "string", "description": "Pagination token from previous response to get next page."}
                        }
                    }
                ),
                Tool(
                    name="get_message",
                    description="Retrieve full details of one email including body, categories, importance, and conversation ID.",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "message_id": {"type": "string", "description": "The ID of the email to retrieve."}
                        },
                        "required": ["message_id"]
                    }
                ),
                Tool(
                    name="delete_message",
                    description="Delete a message (move to trash/deleted items folder).",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "message_id": {"type": "string", "description": "The ID of the message to delete."}
                        },
                        "required": ["message_id"]
                    }
                ),
                Tool(
                    name="archive_message",
                    description="Archive a message (move to archive folder).",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "message_id": {"type": "string", "description": "The ID of the message to archive."}
                        },
                        "required": ["message_id"]
                    }
                ),
                Tool(
                    name="mark_as_read",
                    description="Mark one or more messages as read.",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "message_ids": {"type": "array", "items": {"type": "string"}, "description": "List of message IDs to mark as read."}
                        },
                        "required": ["message_ids"]
                    }
                ),
                Tool(
                    name="mark_as_unread",
                    description="Mark one or more messages as unread.",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "message_ids": {"type": "array", "items": {"type": "string"}, "description": "List of message IDs to mark as unread."}
                        },
                        "required": ["message_ids"]
                    }
                ),
                Tool(
                    name="add_categories",
                    description="Add categories/labels to a message. Categories are like Gmail labels.",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "message_id": {"type": "string", "description": "The ID of the message."},
                            "categories": {"type": "array", "items": {"type": "string"}, "description": "List of category names to add (e.g., ['To-Read', 'Important'])."}
                        },
                        "required": ["message_id", "categories"]
                    }
                ),
                Tool(
                    name="set_importance",
                    description="Set the importance level of a message.",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "message_id": {"type": "string", "description": "The ID of the message."},
                            "importance": {"type": "string", "enum": ["low", "normal", "high"], "description": "Importance level."}
                        },
                        "required": ["message_id", "importance"]
                    }
                ),
                Tool(
                    name="move_message",
                    description="Move a message to a different folder.",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "message_id": {"type": "string", "description": "The ID of the message to move."},
                            "destination_folder_id": {"type": "string", "description": "Folder ID or name (inbox, archive, deleteditems, drafts, sentitems)."}
                        },
                        "required": ["message_id", "destination_folder_id"]
                    }
                ),
                Tool(
                    name="forward_message",
                    description="Forward an email to one or more recipients.",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "message_id": {"type": "string", "description": "The ID of the email to forward."},
                            "to_recipients": {"type": "array", "items": {"type": "string"}, "description": "List of recipient email addresses."},
                            "comment": {"type": "string", "description": "Optional comment to add before the forwarded content."},
                            "send": {"type": "boolean", "default": False, "description": "If True, sends immediately. If False, creates a draft."}
                        },
                        "required": ["message_id", "to_recipients"]
                    }
                ),
                Tool(
                    name="reply_to_message",
                    description="Reply to an email. By default, creates a draft.",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "message_id": {"type": "string", "description": "The ID of the email to reply to."},
                            "reply_body": {"type": "string", "description": "The content of the reply."},
                            "reply_all": {"type": "boolean", "default": False, "description": "If True, replies to all recipients."},
                            "send": {"type": "boolean", "default": False, "description": "If True, sends the email immediately. If False (default), creates a draft."}
                        },
                        "required": ["message_id", "reply_body"]
                    }
                ),
                Tool(
                    name="send_message",
                    description="Send a new email. By default, creates a draft.",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "to": {"type": "string", "description": "Recipient email address."},
                            "subject": {"type": "string", "description": "Email subject."},
                            "body": {"type": "string", "description": "Email body content."},
                            "send": {"type": "boolean", "default": False, "description": "If True, sends the email immediately. If False (default), creates a draft."}
                        },
                        "required": ["to", "subject", "body"]
                    }
                ),
                Tool(
                    name="list_folders",
                    description="List available mail folders with item counts.",
                    inputSchema={
                        "type": "object",
                        "properties": {}
                    }
                ),
                Tool(
                    name="list_drafts",
                    description="List draft emails with subject, id, recipients, and lastModifiedDateTime.",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "top": {"type": "integer", "default": 25, "description": "Maximum drafts to return (1-50)."}
                        }
                    }
                ),
                Tool(
                    name="list_flagged_messages",
                    description="List flagged/starred emails (optionally limit count).",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "max_results": {"type": "integer", "default": 10, "description": "Maximum number of results."}
                        }
                    }
                ),
                Tool(
                    name="set_flag",
                    description="Flag/star a message.",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "message_id": {"type": "string", "description": "Message ID to flag."}
                        },
                        "required": ["message_id"]
                    }
                ),
                Tool(
                    name="clear_flag",
                    description="Clear flag/star from a message.",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "message_id": {"type": "string", "description": "Message ID to clear flag."}
                        },
                        "required": ["message_id"]
                    }
                ),
                Tool(
                    name="frequent_contacts",
                    description="List most frequent senders from recent mail (by count).",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "lookback": {"type": "integer", "default": 200, "description": "Number of recent messages to analyze (max 1000)."},
                            "top": {"type": "integer", "default": 10, "description": "Top N contacts to return."}
                        }
                    }
                ),
                Tool(
                    name="total_email_count",
                    description="Return total count of messages in mailbox (approx, eventual consistency).",
                    inputSchema={
                        "type": "object",
                        "properties": {}
                    }
                ),
                Tool(
                    name="average_daily_mail_count",
                    description="Estimate average mails per day over a period.",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "days": {"type": "integer", "default": 30, "description": "Days to analyze (1-180)."}
                        }
                    }
                ),
                Tool(
                    name="send_draft",
                    description="Send an existing draft message by its id.",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "message_id": {"type": "string", "description": "The draft message ID to send."}
                        },
                        "required": ["message_id"]
                    }
                ),
                Tool(
                    name="search_messages",
                    description="Search messages with flexible criteria (from, to, subject, has attachments, date range, etc.).",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "query": {"type": "string", "description": "Search query text (searches subject and body)."},
                            "from_address": {"type": "string", "description": "Filter by sender email address."},
                            "has_attachments": {"type": "boolean", "description": "Filter messages with/without attachments."},
                            "is_unread": {"type": "boolean", "description": "Filter by read/unread status."},
                            "max_results": {"type": "integer", "default": 10, "description": "Maximum number of results."}
                        }
                    }
                )
            ]
        
        @self.server.call_tool()
        async def handle_call_tool(name: str, arguments: dict) -> list[types.TextContent]:
            try:
                self._ensure_authenticated()
                
                if name == "list_messages":
                    result = self._list_messages(
                        arguments.get("folder_id"), 
                        arguments.get("max_results", 10), 
                        arguments.get("search_query"),
                        arguments.get("skip_token")
                    )
                elif name == "get_message":
                    result = self._get_message(arguments["message_id"])
                elif name == "delete_message":
                    result = self._delete_message(arguments["message_id"])
                elif name == "archive_message":
                    result = self._archive_message(arguments["message_id"])
                elif name == "mark_as_read":
                    result = self._mark_as_read(arguments["message_ids"])
                elif name == "mark_as_unread":
                    result = self._mark_as_unread(arguments["message_ids"])
                elif name == "add_categories":
                    result = self._add_categories(arguments["message_id"], arguments["categories"])
                elif name == "set_importance":
                    result = self._set_importance(arguments["message_id"], arguments["importance"])
                elif name == "move_message":
                    result = self._move_message(arguments["message_id"], arguments["destination_folder_id"])
                elif name == "forward_message":
                    result = self._forward_message(
                        arguments["message_id"], 
                        arguments["to_recipients"], 
                        arguments.get("comment", ""),
                        arguments.get("send", False)
                    )
                elif name == "reply_to_message":
                    result = self._reply_to_message(
                        arguments["message_id"], 
                        arguments["reply_body"], 
                        arguments.get("reply_all", False),
                        arguments.get("send", False)
                    )
                elif name == "send_message":
                    result = self._send_message(arguments["to"], arguments["subject"], arguments["body"], arguments.get("send", False))
                elif name == "list_folders":
                    result = self._list_folders()
                elif name == "list_drafts":
                    result = self._list_drafts(arguments.get("top", 25))
                elif name == "search_messages":
                    result = self._search_messages(
                        arguments.get("query"),
                        arguments.get("from_address"),
                        arguments.get("has_attachments"),
                        arguments.get("is_unread"),
                        arguments.get("max_results", 10)
                    )
                elif name == "list_flagged_messages":
                    result = self._list_flagged_messages(arguments.get("max_results", 10))
                elif name == "set_flag":
                    result = self._set_flag(arguments["message_id"], True)
                elif name == "clear_flag":
                    result = self._set_flag(arguments["message_id"], False)
                elif name == "frequent_contacts":
                    result = self._frequent_contacts(arguments.get("lookback", 200), arguments.get("top", 10))
                elif name == "total_email_count":
                    result = self._total_email_count()
                elif name == "average_daily_mail_count":
                    result = self._average_daily_mail_count(arguments.get("days", 30))
                elif name == "send_draft":
                    result = self._send_draft(arguments["message_id"])
                else:
                    result = f"Unknown tool: {name}"
                
                return [types.TextContent(type="text", text=result)]
            
            except Exception as e:
                error_msg = f"Error in {name}: {str(e)}"
                return [types.TextContent(type="text", text=error_msg)]

    def _ensure_authenticated(self):
        """Ensure authentication headers are available."""
        if not self.headers:
            logger.info("Authenticating with Microsoft Graph API using Device Code Flow...")
            self.headers = get_auth_headers()
            logger.info("Authentication successful!")

    # Helper methods
    def _clean_text(self, html_content):
        if not html_content:
            return ""
        return BeautifulSoup(html_content, "html.parser").get_text(separator="\n").strip()
    
    def _resolve_folder_id(self, folder_name_or_id):
        """Convert well-known folder names to IDs, or return the ID as-is."""
        if not folder_name_or_id:
            return "inbox"
        
        # Well-known folder names in Outlook/Graph API
        well_known = {
            "inbox": "inbox",
            "archive": "archive",
            "deleteditems": "deleteditems",
            "drafts": "drafts",
            "sentitems": "sentitems",
            "junkemail": "junkemail"
        }
        
        folder_lower = folder_name_or_id.lower()
        return well_known.get(folder_lower, folder_name_or_id)

    # Tool implementations
    def _list_messages(self, folder_id=None, max_results=10, search_query=None, skip_token=None):
        """List messages with pagination support."""
        folder_id = self._resolve_folder_id(folder_id)
        endpoint = f"{GRAPH_API_URL}/me/mailFolders/{folder_id}/messages" if folder_id else f"{GRAPH_API_URL}/me/messages"
        
        # Limit max_results to reasonable range
        max_results = min(max(1, max_results), 50)
        
        params = {
            "$top": max_results,
            "$select": "id,subject,from,receivedDateTime,bodyPreview,isRead,categories,importance,conversationId,hasAttachments",
            "$orderby": "receivedDateTime desc"
        }
        
        if search_query:
            params["$filter"] = search_query
        
        if skip_token:
            params["$skiptoken"] = skip_token

        response = requests.get(endpoint, headers=self.headers, params=params)
        response.raise_for_status()
        data = response.json()
        
        output = {
            "messages": [],
            "nextPageToken": data.get("@odata.nextLink", "").split("$skiptoken=")[-1] if "@odata.nextLink" in data else None,
            "totalReturned": len(data.get('value', []))
        }
        
        for msg in data.get('value', []):
            sender = msg.get('from', {}).get('emailAddress', {}).get('name', 'Unknown')
            sender_email = msg.get('from', {}).get('emailAddress', {}).get('address', '')
            output["messages"].append({
                "id": msg['id'],
                "from": f"{sender} <{sender_email}>",
                "subject": msg.get('subject', '(No Subject)'),
                "date": msg.get('receivedDateTime'),
                "preview": msg.get('bodyPreview'),
                "isRead": msg.get('isRead'),
                "hasAttachments": msg.get('hasAttachments', False),
                "categories": msg.get('categories', []),
                "importance": msg.get('importance', 'normal'),
                "conversationId": msg.get('conversationId')
            })
        
        return json.dumps(output, indent=2)

    def _get_message(self, message_id):
        """Get full message details."""
        endpoint = f"{GRAPH_API_URL}/me/messages/{message_id}"
        response = requests.get(endpoint, headers=self.headers)
        response.raise_for_status()
        msg = response.json()
        
        body_content = msg.get('body', {}).get('content', '')
        clean_body = self._clean_text(body_content)
        
        result = {
            "id": msg['id'],
            "subject": msg.get('subject'),
            "from": msg.get('from', {}).get('emailAddress', {}),
            "to": [r.get('emailAddress') for r in msg.get('toRecipients', [])],
            "cc": [r.get('emailAddress') for r in msg.get('ccRecipients', [])],
            "date": msg.get('receivedDateTime'),
            "body_preview": msg.get('bodyPreview'),
            "body_text": clean_body,
            "hasAttachments": msg.get('hasAttachments'),
            "categories": msg.get('categories', []),
            "importance": msg.get('importance', 'normal'),
            "isRead": msg.get('isRead'),
            "conversationId": msg.get('conversationId')
        }
        return json.dumps(result, indent=2)

    def _delete_message(self, message_id):
        """Delete a message (move to trash)."""
        return self._move_message(message_id, "deleteditems")
    
    def _archive_message(self, message_id):
        """Archive a message."""
        return self._move_message(message_id, "archive")
    
    def _mark_as_read(self, message_ids):
        """Mark one or more messages as read."""
        results = []
        for msg_id in message_ids:
            endpoint = f"{GRAPH_API_URL}/me/messages/{msg_id}"
            payload = {"isRead": True}
            response = requests.patch(endpoint, headers=self.headers, json=payload)
            response.raise_for_status()
            results.append(f"Marked {msg_id} as read")
        return json.dumps({"success": True, "results": results}, indent=2)
    
    def _mark_as_unread(self, message_ids):
        """Mark one or more messages as unread."""
        results = []
        for msg_id in message_ids:
            endpoint = f"{GRAPH_API_URL}/me/messages/{msg_id}"
            payload = {"isRead": False}
            response = requests.patch(endpoint, headers=self.headers, json=payload)
            response.raise_for_status()
            results.append(f"Marked {msg_id} as unread")
        return json.dumps({"success": True, "results": results}, indent=2)
    
    def _add_categories(self, message_id, categories):
        """Add categories/labels to a message."""
        # First get existing categories
        endpoint = f"{GRAPH_API_URL}/me/messages/{message_id}"
        response = requests.get(endpoint, headers=self.headers, params={"$select": "categories"})
        response.raise_for_status()
        existing = response.json().get('categories', [])
        
        # Merge with new categories (avoid duplicates)
        all_categories = list(set(existing + categories))
        
        # Update message
        payload = {"categories": all_categories}
        response = requests.patch(endpoint, headers=self.headers, json=payload)
        response.raise_for_status()
        
        return json.dumps({
            "success": True, 
            "message": f"Added categories to message",
            "categories": all_categories
        }, indent=2)
    
    def _set_importance(self, message_id, importance):
        """Set message importance level."""
        endpoint = f"{GRAPH_API_URL}/me/messages/{message_id}"
        payload = {"importance": importance}
        response = requests.patch(endpoint, headers=self.headers, json=payload)
        response.raise_for_status()
        return json.dumps({"success": True, "message": f"Set importance to {importance}"}, indent=2)
    
    def _move_message(self, message_id, destination_folder_id):
        """Move a message to a different folder."""
        destination_folder_id = self._resolve_folder_id(destination_folder_id)
        endpoint = f"{GRAPH_API_URL}/me/messages/{message_id}/move"
        payload = {"destinationId": destination_folder_id}
        
        response = requests.post(endpoint, headers=self.headers, json=payload)
        response.raise_for_status()
        
        new_msg = response.json()
        return json.dumps({
            "success": True,
            "message": f"Message moved to {destination_folder_id}",
            "newId": new_msg['id']
        }, indent=2)

    def _forward_message(self, message_id, to_recipients, comment="", send=False):
        """Forward a message to recipients."""
        # Step 1: Create a forward draft
        endpoint = f"{GRAPH_API_URL}/me/messages/{message_id}/createForward"
        response = requests.post(endpoint, headers=self.headers)
        response.raise_for_status()
        draft = response.json()
        draft_id = draft['id']
        
        # Step 2: Update the draft with recipients and comment
        update_endpoint = f"{GRAPH_API_URL}/me/messages/{draft_id}"
        update_payload = {
            "toRecipients": [{"emailAddress": {"address": addr}} for addr in to_recipients]
        }
        if comment:
            update_payload["body"] = {
                "contentType": "Text",
                "content": comment
            }
        requests.patch(update_endpoint, headers=self.headers, json=update_payload).raise_for_status()
        
        if send:
            send_endpoint = f"{GRAPH_API_URL}/me/messages/{draft_id}/send"
            requests.post(send_endpoint, headers=self.headers).raise_for_status()
            return json.dumps({"success": True, "message": "Message forwarded successfully"}, indent=2)
        else:
            return json.dumps({"success": True, "message": "Forward draft created", "draftId": draft_id}, indent=2)
    
    def _reply_to_message(self, message_id, reply_body, reply_all=False, send=False):
        """Reply to a message."""
        # Step 1: Create a reply draft (reply or replyAll)
        action = "createReplyAll" if reply_all else "createReply"
        endpoint = f"{GRAPH_API_URL}/me/messages/{message_id}/{action}"
        response = requests.post(endpoint, headers=self.headers)
        response.raise_for_status()
        draft = response.json()
        draft_id = draft['id']
        
        # Step 2: Update the draft with the body
        update_endpoint = f"{GRAPH_API_URL}/me/messages/{draft_id}"
        update_payload = {
            "body": {
                "contentType": "Text",
                "content": reply_body
            }
        }
        requests.patch(update_endpoint, headers=self.headers, json=update_payload).raise_for_status()
        
        if send:
            send_endpoint = f"{GRAPH_API_URL}/me/messages/{draft_id}/send"
            requests.post(send_endpoint, headers=self.headers).raise_for_status()
            return json.dumps({"success": True, "message": "Reply sent successfully"}, indent=2)
        else:
            return json.dumps({"success": True, "message": "Reply draft created", "draftId": draft_id}, indent=2)

    def _send_message(self, to, subject, body, send=False):
        """Send or draft a new message."""
        message_payload = {
            "subject": subject,
            "body": {
                "contentType": "Text",
                "content": body
            },
            "toRecipients": [
                {"emailAddress": {"address": to}}
            ]
        }

        if send:
            endpoint = f"{GRAPH_API_URL}/me/sendMail"
            payload = {"message": message_payload, "saveToSentItems": "true"}
            requests.post(endpoint, headers=self.headers, json=payload).raise_for_status()
            return json.dumps({"success": True, "message": "Message sent successfully"}, indent=2)
        else:
            endpoint = f"{GRAPH_API_URL}/me/messages"
            response = requests.post(endpoint, headers=self.headers, json=message_payload)
            response.raise_for_status()
            draft = response.json()
            return json.dumps({"success": True, "message": "Draft created successfully", "draftId": draft['id']}, indent=2)

    def _send_draft(self, message_id: str):
        """Send an existing draft by message ID."""
        if not message_id:
            raise ValueError("message_id is required")
        endpoint = f"{GRAPH_API_URL}/me/messages/{message_id}/send"
        resp = requests.post(endpoint, headers=self.headers)
        # Graph may return 202 Accepted or 204 No Content
        if resp.status_code not in (202, 204):
            resp.raise_for_status()
        return json.dumps({"success": True, "message": "Draft sent"}, indent=2)

    def _list_folders(self):
        """List all mail folders."""
        endpoint = f"{GRAPH_API_URL}/me/mailFolders"
        response = requests.get(endpoint, headers=self.headers)
        response.raise_for_status()
        data = response.json()
        
        output = []
        for folder in data.get('value', []):
            output.append({
                "id": folder['id'],
                "displayName": folder['displayName'],
                "totalItemCount": folder.get('totalItemCount', 0),
                "unreadItemCount": folder.get('unreadItemCount', 0)
            })
        return json.dumps(output, indent=2)

    def _list_drafts(self, top=25):
        """List draft emails in the user's mailbox."""
        top = min(max(1, top), 50)
        params = {
            "$top": top,
            "$filter": "isDraft eq true",
            "$orderby": "lastModifiedDateTime desc",
            "$select": "id,subject,lastModifiedDateTime,toRecipients"
        }
        endpoint = f"{GRAPH_API_URL}/me/messages"
        resp = requests.get(endpoint, headers=self.headers, params=params)
        resp.raise_for_status()
        items = []
        for m in resp.json().get("value", []):
            items.append({
                "id": m.get("id"),
                "subject": m.get("subject"),
                "lastModifiedDateTime": m.get("lastModifiedDateTime"),
                "toRecipients": [r.get("emailAddress", {}).get("address") for r in (m.get("toRecipients") or [])]
            })
        return json.dumps({"results": items, "count": len(items)}, indent=2)
    
    def _search_messages(self, query=None, from_address=None, has_attachments=None, is_unread=None, max_results=10):
        """Search messages with flexible criteria."""
        endpoint = f"{GRAPH_API_URL}/me/messages"
        
        # Build OData filter
        filters = []
        if from_address:
            filters.append(f"from/emailAddress/address eq '{from_address}'")
        if has_attachments is not None:
            filters.append(f"hasAttachments eq {str(has_attachments).lower()}")
        if is_unread is not None:
            filters.append(f"isRead eq {str(not is_unread).lower()}")
        
        params = {
            "$top": min(max(1, max_results), 50),
            "$select": "id,subject,from,receivedDateTime,bodyPreview,isRead,categories,importance,hasAttachments",
            "$orderby": "receivedDateTime desc"
        }
        
        if filters:
            params["$filter"] = " and ".join(filters)
        
        if query:
            params["$search"] = f'"{query}"'
        
        response = requests.get(endpoint, headers=self.headers, params=params)
        response.raise_for_status()
        data = response.json()
        
        output = []
        for msg in data.get('value', []):
            sender = msg.get('from', {}).get('emailAddress', {}).get('name', 'Unknown')
            sender_email = msg.get('from', {}).get('emailAddress', {}).get('address', '')
            output.append({
                "id": msg['id'],
                "from": f"{sender} <{sender_email}>",
                "subject": msg.get('subject', '(No Subject)'),
                "date": msg.get('receivedDateTime'),
                "preview": msg.get('bodyPreview'),
                "isRead": msg.get('isRead'),
                "hasAttachments": msg.get('hasAttachments', False),
                "categories": msg.get('categories', []),
                "importance": msg.get('importance', 'normal')
            })
        
        return json.dumps({"results": output, "count": len(output)}, indent=2)

    def _list_flagged_messages(self, max_results=10):
        """List flagged/starred messages."""
        endpoint = f"{GRAPH_API_URL}/me/messages"
        params = {
            "$top": min(max(1, max_results), 50),
            "$filter": "flag/flagStatus eq 'flagged'",
            "$select": "id,subject,from,receivedDateTime,bodyPreview,flag"
        }
        response = requests.get(endpoint, headers=self.headers, params=params)
        response.raise_for_status()
        data = response.json()
        results = []
        for msg in data.get("value", []):
            sender = msg.get('from', {}).get('emailAddress', {}).get('name', 'Unknown')
            sender_email = msg.get('from', {}).get('emailAddress', {}).get('address', '')
            results.append({
                "id": msg['id'],
                "from": f"{sender} <{sender_email}>",
                "subject": msg.get('subject', '(No Subject)'),
                "date": msg.get('receivedDateTime'),
                "preview": msg.get('bodyPreview'),
                "flagStatus": (msg.get('flag', {}) or {}).get('flagStatus')
            })
        return json.dumps({"results": results, "count": len(results)}, indent=2)

    def _set_flag(self, message_id: str, flagged: bool):
        """Set or clear the flag on a message."""
        endpoint = f"{GRAPH_API_URL}/me/messages/{message_id}"
        payload = {"flag": {"flagStatus": "flagged" if flagged else "notFlagged"}}
        response = requests.patch(endpoint, headers=self.headers, json=payload)
        response.raise_for_status()
        return json.dumps({"success": True, "message": ("Flag set" if flagged else "Flag cleared")}, indent=2)

    def _frequent_contacts(self, lookback=200, top=10):
        """Compute frequent senders from recent messages."""
        lookback = min(max(10, lookback), 1000)
        params = {
            "$top": lookback,
            "$orderby": "receivedDateTime desc",
            "$select": "id,from,subject"
        }
        endpoint = f"{GRAPH_API_URL}/me/messages"
        resp = requests.get(endpoint, headers=self.headers, params=params)
        resp.raise_for_status()
        data = resp.json().get("value", [])
        counts = {}
        for msg in data:
            email = (msg.get('from', {}) or {}).get('emailAddress', {}).get('address')
            name = (msg.get('from', {}) or {}).get('emailAddress', {}).get('name')
            key = email or name or "Unknown"
            counts[key] = counts.get(key, 0) + 1
        ranked = sorted(counts.items(), key=lambda x: x[1], reverse=True)[:top]
        return json.dumps({"top": [{"sender": k, "count": v} for k, v in ranked], "sampleSize": len(data)}, indent=2)

    def _total_email_count(self):
        """Return an approximate total count using $count with eventual consistency."""
        endpoint = f"{GRAPH_API_URL}/me/messages"
        headers = dict(self.headers)
        headers["ConsistencyLevel"] = "eventual"
        params = {"$count": "true", "$top": 1}
        resp = requests.get(endpoint, headers=headers, params=params)
        resp.raise_for_status()
        count = resp.json().get("@odata.count")
        return json.dumps({"totalCount": count}, indent=2)

    def _average_daily_mail_count(self, days=30):
        """Estimate average mails per day over past N days using receivedDateTime filter and count."""
        from datetime import datetime, timedelta, timezone
        days = min(max(1, days), 180)
        since = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
        headers = dict(self.headers)
        headers["ConsistencyLevel"] = "eventual"
        params = {"$count": "true", "$filter": f"receivedDateTime ge {since}", "$top": 1}
        endpoint = f"{GRAPH_API_URL}/me/messages"
        resp = requests.get(endpoint, headers=headers, params=params)
        resp.raise_for_status()
        count = resp.json().get("@odata.count", 0)
        avg = round(count / days, 2) if days else 0
        return json.dumps({"windowDays": days, "count": count, "averagePerDay": avg}, indent=2)

    async def run(self):
        """Run the MCP server."""
        async with stdio_server() as (read_stream, write_stream):
            await self.server.run(
                read_stream,
                write_stream,
                InitializationOptions(
                    server_name="outlook-mcp",
                    server_version="1.0.0",
                    capabilities=self.server.get_capabilities(
                        notification_options=NotificationOptions(),
                        experimental_capabilities={}
                    )
                )
            )

async def main():
    """Main entry point."""
    try:
        server = OutlookMCP()
        await server.run()
    except KeyboardInterrupt:
        pass
    except Exception as e:
        with open("mcp_startup_error.log", "w") as f:
            f.write(f"Startup Error: {e}\n")
        raise

if __name__ == "__main__":
    asyncio.run(main())
