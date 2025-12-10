#!/usr/bin/env python3
"""
Gmail MCP Server - Windows Fixed Version

Fixed Windows asyncio compatibility issues and uses standard MCP SDK.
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
import base64
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from bs4 import BeautifulSoup
from typing import Any, Dict, List, Optional

# Import MCP components
from mcp.server.models import InitializationOptions
from mcp.server import NotificationOptions, Server
from mcp.types import Resource, Tool, TextContent
import mcp.types as types
from mcp.server.stdio import stdio_server

# Import Gmail Auth
from auth import get_gmail_service

# Configure minimal logging to avoid console issues
logging.basicConfig(level=logging.CRITICAL)
logger = logging.getLogger("gmail-mcp")

class GmailMCP:
    """Gmail MCP Server - Windows Compatible."""
    
    def __init__(self):
        self.service = None
        self.server = Server("gmail-mcp")
        self._setup_handlers()
    
    def _setup_handlers(self):
        """Setup MCP handlers."""
        
        @self.server.list_tools()
        async def handle_list_tools() -> list[Tool]:
            tools = [
                Tool(
                    name="list_messages",
                    description="Get a list of message IDs (paged, sorted by date).",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "label_ids": {"type": "array", "items": {"type": "string"}, "description": "List of label IDs to filter by (e.g., ['INBOX', 'UNREAD'])."},
                            "max_results": {"type": "integer", "default": 10, "description": "Maximum number of messages to return."},
                            "page_token": {"type": "string", "description": "Token for the next page of results."}
                        }
                    }
                ),
                Tool(
                    name="get_message",
                    description="Retrieve full details of one email.",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "message_id": {"type": "string", "description": "The ID of the email to retrieve."}
                        },
                        "required": ["message_id"]
                    }
                ),
                Tool(
                    name="modify_message_labels",
                    description="Apply or remove labels from a message.",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "message_id": {"type": "string", "description": "The ID of the message to modify."},
                            "add_labels": {"type": "array", "items": {"type": "string"}, "description": "List of label IDs or names to add."},
                            "remove_labels": {"type": "array", "items": {"type": "string"}, "description": "List of label IDs or names to remove."}
                        },
                        "required": ["message_id"]
                    }
                ),
                Tool(
                    name="reply_to_message",
                    description="Send a reply to the given email. By default, creates a draft.",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "message_id": {"type": "string", "description": "The ID of the email to reply to."},
                            "reply_body": {"type": "string", "description": "The content of the reply."},
                            "send": {"type": "boolean", "default": False, "description": "If True, sends the email immediately. If False (default), creates a draft."}
                        },
                        "required": ["message_id", "reply_body"]
                    }
                ),
                Tool(
                    name="forward_message",
                    description="Forward message to another recipient. By default, creates a draft.",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "message_id": {"type": "string", "description": "The ID of the email to forward."},
                            "to": {"type": "string", "description": "The email address to forward to."},
                            "body": {"type": "string", "default": "", "description": "Optional additional text to add to the forwarded message."},
                            "send": {"type": "boolean", "default": False, "description": "If True, sends the email immediately. If False (default), creates a draft."}
                        },
                        "required": ["message_id", "to"]
                    }
                ),
                Tool(
                    name="trash_message",
                    description="Move email to trash.",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "message_id": {"type": "string", "description": "The ID of the message to trash."}
                        },
                        "required": ["message_id"]
                    }
                ),
                Tool(
                    name="archive_message",
                    description="Remove INBOX label (archive).",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "message_id": {"type": "string", "description": "The ID of the message to archive."}
                        },
                        "required": ["message_id"]
                    }
                ),
                Tool(
                    name="send_message",
                    description="Write a new message (not a reply). By default, creates a draft.",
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
                    name="search_messages",
                    description="Advanced searching (e.g., by sender or query).",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "query": {"type": "string", "description": "Gmail search query (e.g., 'from:boss@example.com', 'subject:meeting')."},
                            "max_results": {"type": "integer", "default": 10, "description": "Maximum number of results."},
                            "page_token": {"type": "string", "description": "Token for the next page of results."}
                        },
                        "required": ["query"]
                    }
                ),
                Tool(
                    name="batch_modify_labels",
                    description="Label multiple emails at once.",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "message_ids": {"type": "array", "items": {"type": "string"}, "description": "List of message IDs to modify."},
                            "add_labels": {"type": "array", "items": {"type": "string"}, "description": "List of label IDs or names to add."},
                            "remove_labels": {"type": "array", "items": {"type": "string"}, "description": "List of label IDs or names to remove."}
                        },
                        "required": ["message_ids"]
                    }
                ),
                Tool(
                    name="mark_read",
                    description="Mark a message as read (remove UNREAD label).",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "message_id": {"type": "string", "description": "The ID of the message to mark as read."}
                        },
                        "required": ["message_id"]
                    }
                ),
                Tool(
                    name="mark_unread",
                    description="Mark a message as unread (add UNREAD label).",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "message_id": {"type": "string", "description": "The ID of the message to mark as unread."}
                        },
                        "required": ["message_id"]
                    }
                ),
                Tool(
                    name="download_attachment",
                    description="Save file attachments.",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "message_id": {"type": "string", "description": "The ID of the message containing the attachment."},
                            "attachment_id": {"type": "string", "description": "The ID of the attachment to download."},
                            "output_path": {"type": "string", "description": "Optional path to save the file."}
                        },
                        "required": ["message_id", "attachment_id"]
                    }
                ),
                Tool(
                    name="list_labels",
                    description="Show existing labels.",
                    inputSchema={
                        "type": "object",
                        "properties": {}
                    }
                )
            ]
            
            return tools
        
        @self.server.call_tool()
        async def handle_call_tool(name: str, arguments: dict) -> list[types.TextContent]:
            try:
                self._ensure_authenticated()
                
                if name == "list_messages":
                    result = self._list_messages(arguments.get("label_ids"), arguments.get("max_results", 10), arguments.get("page_token"))
                elif name == "get_message":
                    result = self._get_message(arguments["message_id"])
                elif name == "modify_message_labels":
                    result = self._modify_message_labels(arguments["message_id"], arguments.get("add_labels"), arguments.get("remove_labels"))
                elif name == "reply_to_message":
                    result = self._reply_to_message(arguments["message_id"], arguments["reply_body"], arguments.get("send", False))
                elif name == "forward_message":
                    result = self._forward_message(arguments["message_id"], arguments["to"], arguments.get("body", ""), arguments.get("send", False))
                elif name == "trash_message":
                    result = self._trash_message(arguments["message_id"])
                elif name == "archive_message":
                    result = self._archive_message(arguments["message_id"])
                elif name == "send_message":
                    result = self._send_message(arguments["to"], arguments["subject"], arguments["body"], arguments.get("send", False))
                elif name == "search_messages":
                    result = self._search_messages(arguments["query"], arguments.get("max_results", 10), arguments.get("page_token"))
                elif name == "batch_modify_labels":
                    result = self._batch_modify_labels(arguments["message_ids"], arguments.get("add_labels"), arguments.get("remove_labels"))
                elif name == "mark_read":
                    result = self._mark_read(arguments["message_id"])
                elif name == "mark_unread":
                    result = self._mark_unread(arguments["message_id"])
                elif name == "download_attachment":
                    result = self._download_attachment(arguments["message_id"], arguments["attachment_id"], arguments.get("output_path"))
                elif name == "list_labels":
                    result = self._list_labels()
                else:
                    result = f"Unknown tool: {name}"
                
                return [types.TextContent(type="text", text=result)]
            
            except Exception as e:
                error_msg = f"Error in {name}: {str(e)}"
                return [types.TextContent(type="text", text=error_msg)]

    def _ensure_authenticated(self):
        if not self.service:
            self.service = get_gmail_service()

    # Helper methods
    def _clean_text(self, text):
        if not text:
            return ""
        return BeautifulSoup(text, "html.parser").get_text(separator="\n").strip()

    def _parse_email_part(self, part):
        mime_type = part.get("mimeType")
        body = part.get("body", {})
        data = body.get("data")
        
        if data:
            text = base64.urlsafe_b64decode(data).decode("utf-8")
            if mime_type == "text/html":
                return self._clean_text(text)
            return text
        return ""

    def _get_email_body(self, payload):
        body_text = ""
        if "parts" in payload:
            for part in payload["parts"]:
                if part.get("mimeType") == "text/plain":
                    body_text += self._parse_email_part(part)
                elif part.get("mimeType") == "text/html":
                    if not body_text:
                        body_text += self._parse_email_part(part)
        else:
            body_text = self._parse_email_part(payload)
        return body_text

    def _get_attachments(self, payload):
        attachments = []
        if "parts" in payload:
            for part in payload["parts"]:
                if part.get("filename") and part.get("body", {}).get("attachmentId"):
                    attachments.append({
                        "filename": part["filename"],
                        "mimeType": part["mimeType"],
                        "attachmentId": part["body"]["attachmentId"]
                    })
        return attachments

    def _get_label_ids(self, names, create=False):
        if not names:
            return []
        
        results = self.service.users().labels().list(userId='me').execute()
        labels = results.get('labels', [])
        name_to_id = {l['name']: l['id'] for l in labels}
        id_set = {l['id'] for l in labels}
        
        resolved_ids = []
        for name in names:
            if name in name_to_id:
                resolved_ids.append(name_to_id[name])
            elif name in id_set:
                resolved_ids.append(name)
            elif create:
                try:
                    label = self.service.users().labels().create(userId='me', body={'name': name}).execute()
                    resolved_ids.append(label['id'])
                except Exception:
                    resolved_ids.append(name) 
            else:
                resolved_ids.append(name)
                
        return resolved_ids

    # Tool implementations
    def _list_messages(self, label_ids=None, max_results=10, page_token=None):
        kwargs = {'userId': 'me', 'maxResults': max_results}
        if label_ids:
            kwargs['labelIds'] = label_ids
        if page_token:
            kwargs['pageToken'] = page_token
            
        results = self.service.users().messages().list(**kwargs).execute()
        messages = results.get('messages', [])
        next_page_token = results.get('nextPageToken')
        
        output = []
        for msg in messages:
            msg_detail = self.service.users().messages().get(userId='me', id=msg['id'], format='metadata').execute()
            headers = msg_detail['payload']['headers']
            subject = next((h['value'] for h in headers if h['name'] == 'Subject'), '(No Subject)')
            sender = next((h['value'] for h in headers if h['name'] == 'From'), '(Unknown)')
            date = next((h['value'] for h in headers if h['name'] == 'Date'), '(Unknown)')
            snippet = msg_detail.get('snippet', '')
            output.append({
                "id": msg['id'],
                "threadId": msg['threadId'],
                "from": sender,
                "subject": subject,
                "date": date,
                "snippet": snippet
            })
        
        return json.dumps({"messages": output, "next_page_token": next_page_token}, indent=2)

    def _get_message(self, message_id):
        msg = self.service.users().messages().get(userId='me', id=message_id, format='full').execute()
        
        headers = msg['payload']['headers']
        subject = next((h['value'] for h in headers if h['name'] == 'Subject'), '(No Subject)')
        sender = next((h['value'] for h in headers if h['name'] == 'From'), '(Unknown)')
        date = next((h['value'] for h in headers if h['name'] == 'Date'), '(Unknown)')
        to = next((h['value'] for h in headers if h['name'] == 'To'), '(Unknown)')
        cc = next((h['value'] for h in headers if h['name'] == 'Cc'), None)
        
        body = self._get_email_body(msg['payload'])
        attachments = self._get_attachments(msg['payload'])
        
        result = {
            "id": msg['id'],
            "threadId": msg['threadId'],
            "labelIds": msg.get('labelIds', []),
            "snippet": msg.get('snippet', ''),
            "headers": {
                "From": sender,
                "To": to,
                "Cc": cc,
                "Subject": subject,
                "Date": date
            },
            "body": body,
            "attachments": attachments
        }
        return json.dumps(result, indent=2)

    def _modify_message_labels(self, message_id, add_labels=None, remove_labels=None):
        body = {}
        if add_labels:
            body['addLabelIds'] = self._get_label_ids(add_labels, create=True)
        if remove_labels:
            body['removeLabelIds'] = self._get_label_ids(remove_labels, create=False)
            
        if not body:
            return "No changes specified."
            
        updated_msg = self.service.users().messages().modify(userId='me', id=message_id, body=body).execute()
        return f"Updated labels for message {message_id}. Current labels: {updated_msg.get('labelIds', [])}"

    def _reply_to_message(self, message_id, reply_body, send=False):
        original_msg = self.service.users().messages().get(userId='me', id=message_id, format='metadata').execute()
        headers = original_msg['payload']['headers']
        
        subject = next((h['value'] for h in headers if h['name'] == 'Subject'), '')
        if not subject.lower().startswith('re:'):
            subject = 'Re: ' + subject
            
        reply_to = next((h['value'] for h in headers if h['name'] == 'Reply-To'), None)
        sender = next((h['value'] for h in headers if h['name'] == 'From'), None)
        to_address = reply_to if reply_to else sender
        
        msg_id_header = next((h['value'] for h in headers if h['name'] == 'Message-ID'), None)
        
        if not to_address:
            return "Could not determine recipient."

        message = MIMEText(reply_body)
        message['to'] = to_address
        message['subject'] = subject
        
        if msg_id_header:
            message['In-Reply-To'] = msg_id_header
            message['References'] = msg_id_header
        
        raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode('utf-8')
        
        if send:
            sent_msg = self.service.users().messages().send(userId='me', body={'raw': raw_message, 'threadId': original_msg['threadId']}).execute()
            return f"Reply sent. ID: {sent_msg['id']}"
        else:
            draft = self.service.users().drafts().create(userId='me', body={'message': {'raw': raw_message, 'threadId': original_msg['threadId']}}).execute()
            return f"Reply draft created. ID: {draft['id']}"

    def _forward_message(self, message_id, to, body="", send=False):
        original_msg = self.service.users().messages().get(userId='me', id=message_id, format='full').execute()
        headers = original_msg['payload']['headers']
        original_subject = next((h['value'] for h in headers if h['name'] == 'Subject'), '(No Subject)')
        
        subject = f"Fwd: {original_subject}"
        original_body = self._get_email_body(original_msg['payload'])
        full_body = f"{body}\n\n---------- Forwarded message ---------\n{original_body}"
        
        message = MIMEText(full_body)
        message['to'] = to
        message['subject'] = subject
        
        raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode('utf-8')
        
        if send:
            sent_msg = self.service.users().messages().send(userId='me', body={'raw': raw_message}).execute()
            return f"Forwarded email sent to {to}. ID: {sent_msg['id']}"
        else:
            draft = self.service.users().drafts().create(userId='me', body={'message': {'raw': raw_message}}).execute()
            return f"Forward draft created. ID: {draft['id']}"

    def _trash_message(self, message_id):
        self.service.users().messages().trash(userId='me', id=message_id).execute()
        return f"Message {message_id} moved to trash."

    def _archive_message(self, message_id):
        return self._modify_message_labels(message_id, remove_labels=['INBOX'])

    def _send_message(self, to, subject, body, send=False):
        message = MIMEText(body)
        message['to'] = to
        message['subject'] = subject
        
        raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode('utf-8')
        
        if send:
            sent_msg = self.service.users().messages().send(userId='me', body={'raw': raw_message}).execute()
            return f"Message sent to {to}. ID: {sent_msg['id']}"
        else:
            draft = self.service.users().drafts().create(userId='me', body={'message': {'raw': raw_message}}).execute()
            return f"Draft created. ID: {draft['id']}"

    def _search_messages(self, query, max_results=10, page_token=None):
        results = self.service.users().messages().list(userId='me', q=query, maxResults=max_results, pageToken=page_token).execute()
        messages = results.get('messages', [])
        next_page_token = results.get('nextPageToken')
        
        output = []
        for msg in messages:
            msg_detail = self.service.users().messages().get(userId='me', id=msg['id'], format='metadata').execute()
            headers = msg_detail['payload']['headers']
            subject = next((h['value'] for h in headers if h['name'] == 'Subject'), '(No Subject)')
            sender = next((h['value'] for h in headers if h['name'] == 'From'), '(Unknown)')
            output.append(f"ID: {msg['id']} | From: {sender} | Subject: {subject}")
        
        return json.dumps({"messages": output, "next_page_token": next_page_token}, indent=2)

    def _batch_modify_labels(self, message_ids, add_labels=None, remove_labels=None):
        resolved_add = self._get_label_ids(add_labels, create=True) if add_labels else []
        resolved_remove = self._get_label_ids(remove_labels, create=False) if remove_labels else []
        
        body = {
            'ids': message_ids,
            'addLabelIds': resolved_add,
            'removeLabelIds': resolved_remove
        }
        self.service.users().messages().batchModify(userId='me', body=body).execute()
        return f"Batch modified labels for {len(message_ids)} messages."

    def _mark_read(self, message_id):
        return self._modify_message_labels(message_id, remove_labels=['UNREAD'])

    def _mark_unread(self, message_id):
        return self._modify_message_labels(message_id, add_labels=['UNREAD'])

    def _download_attachment(self, message_id, attachment_id, output_path=None):
        attachment = self.service.users().messages().attachments().get(userId='me', messageId=message_id, id=attachment_id).execute()
        data = base64.urlsafe_b64decode(attachment['data'])
        
        if not output_path:
            output_path = f"attachment_{attachment_id}.dat"
            
        with open(output_path, 'wb') as f:
            f.write(data)
            
        return f"Attachment saved to {output_path}"

    def _list_labels(self):
        results = self.service.users().labels().list(userId='me').execute()
        labels = results.get('labels', [])
        output = [{"id": l['id'], "name": l['name'], "type": l['type']} for l in labels]
        return json.dumps(output, indent=2)

    async def run(self):
        """Run the MCP server."""
        async with stdio_server() as (read_stream, write_stream):
            await self.server.run(
                read_stream,
                write_stream,
                InitializationOptions(
                    server_name="gmail-mcp",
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
        server = GmailMCP()
        await server.run()
    except KeyboardInterrupt:
        pass
    except Exception as e:
        # Write error to file for debugging
        with open("mcp_startup_error.log", "w") as f:
            f.write(f"Startup Error: {e}\n")
        raise

if __name__ == "__main__":
    asyncio.run(main())
