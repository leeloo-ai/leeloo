#!/usr/bin/env python3
"""
Outlook Calendar MCP Server

This MCP server provides tools to manage Outlook calendar events through Microsoft Graph API.
Supports creating, reading, updating, and deleting calendar events.
"""

import os
import sys
import asyncio
import logging
from datetime import datetime, timezone
from typing import Optional
import json

# Add the outlook directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import requests
from mcp.server import Server
from mcp.types import Tool, TextContent
import mcp.server.stdio

# Import authentication from our auth module
from auth import get_auth_headers
import auth as auth_module

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stderr)]
)
logger = logging.getLogger('outlook-calendar-mcp')

# Microsoft Graph API endpoints
GRAPH_API_BASE = "https://graph.microsoft.com/v1.0"

def make_graph_request(method: str, endpoint: str, data: dict = None, params: dict = None) -> dict:
    """Make a request to Microsoft Graph API"""
    try:
        headers = get_auth_headers()
        url = f"{GRAPH_API_BASE}{endpoint}"
        
        if method == "GET":
            response = requests.get(url, headers=headers, params=params)
        elif method == "POST":
            response = requests.post(url, headers=headers, json=data)
        elif method == "PATCH":
            response = requests.patch(url, headers=headers, json=data)
        elif method == "DELETE":
            response = requests.delete(url, headers=headers)
        else:
            return {"error": f"Unsupported HTTP method: {method}"}
        
        if response.status_code == 204:  # No content (successful delete)
            return {"success": True}
        
        if response.status_code >= 400:
            return {
                "error": f"API request failed with status {response.status_code}",
                "details": response.text
            }
        
        return response.json()
    except Exception as e:
        logger.error(f"Graph API request failed: {e}")
        return {"error": str(e)}

# Create MCP server instance
app = Server("outlook-calendar-mcp")

# Determine if we have write permission
HAS_CAL_WRITE = any(s.endswith("Calendars.ReadWrite") for s in getattr(auth_module, "SCOPES", []))

@app.list_tools()
async def list_tools() -> list[Tool]:
    """List available calendar management tools"""
    tools = [
        Tool(
            name="list_calendars",
            description="List all available calendars in the user's Outlook account",
            inputSchema={
                "type": "object",
                "properties": {},
                "required": []
            }
        ),
        Tool(
            name="list_events",
            description="List calendar events within a date range",
            inputSchema={
                "type": "object",
                "properties": {
                    "calendar_id": {
                        "type": "string",
                        "description": "Calendar ID (use 'calendar' for primary calendar or specific calendar ID)"
                    },
                    "start_datetime": {
                        "type": "string",
                        "description": "Start date/time in ISO 8601 format (e.g., '2025-12-07T00:00:00Z')"
                    },
                    "end_datetime": {
                        "type": "string",
                        "description": "End date/time in ISO 8601 format (e.g., '2025-12-14T23:59:59Z')"
                    },
                    "max_results": {
                        "type": "integer",
                        "description": "Maximum number of events to return (default: 50)",
                        "default": 50
                    }
                },
                "required": ["start_datetime", "end_datetime"]
            }
        ),
        Tool(
            name="get_event",
            description="Get details of a specific calendar event",
            inputSchema={
                "type": "object",
                "properties": {
                    "event_id": {
                        "type": "string",
                        "description": "The ID of the event to retrieve"
                    }
                },
                "required": ["event_id"]
            }
        ),
    ]

    if HAS_CAL_WRITE:
        tools += [
        Tool(
            name="create_event",
            description="Create a new calendar event",
            inputSchema={
                "type": "object",
                "properties": {
                    "calendar_id": {
                        "type": "string",
                        "description": "Calendar ID (use 'calendar' for primary calendar)",
                        "default": "calendar"
                    },
                    "subject": {
                        "type": "string",
                        "description": "Event title/subject"
                    },
                    "start_datetime": {
                        "type": "string",
                        "description": "Start date/time in ISO 8601 format"
                    },
                    "end_datetime": {
                        "type": "string",
                        "description": "End date/time in ISO 8601 format"
                    },
                    "body": {
                        "type": "string",
                        "description": "Event description/body (optional)"
                    },
                    "location": {
                        "type": "string",
                        "description": "Event location (optional)"
                    },
                    "attendees": {
                        "type": "array",
                        "description": "List of attendee email addresses (optional)",
                        "items": {"type": "string"}
                    },
                    "is_online_meeting": {
                        "type": "boolean",
                        "description": "Whether to create a Teams online meeting",
                        "default": False
                    },
                    "reminder_minutes": {
                        "type": "integer",
                        "description": "Reminder time in minutes before event (optional)"
                    }
                },
                "required": ["subject", "start_datetime", "end_datetime"]
            }
        ),
        Tool(
            name="update_event",
            description="Update an existing calendar event",
            inputSchema={
                "type": "object",
                "properties": {
                    "event_id": {
                        "type": "string",
                        "description": "The ID of the event to update"
                    },
                    "subject": {
                        "type": "string",
                        "description": "New event title/subject (optional)"
                    },
                    "start_datetime": {
                        "type": "string",
                        "description": "New start date/time in ISO 8601 format (optional)"
                    },
                    "end_datetime": {
                        "type": "string",
                        "description": "New end date/time in ISO 8601 format (optional)"
                    },
                    "body": {
                        "type": "string",
                        "description": "New event description/body (optional)"
                    },
                    "location": {
                        "type": "string",
                        "description": "New event location (optional)"
                    },
                    "reminder_minutes": {
                        "type": "integer",
                        "description": "New reminder time in minutes (optional)"
                    }
                },
                "required": ["event_id"]
            }
        ),
        Tool(
            name="delete_event",
            description="Delete a calendar event",
            inputSchema={
                "type": "object",
                "properties": {
                    "event_id": {
                        "type": "string",
                        "description": "The ID of the event to delete"
                    }
                },
                "required": ["event_id"]
            }
        )]

    tools += [
        Tool(
            name="rsvp_event",
            description="Respond to an event invitation (accept/decline/tentative).",
            inputSchema={
                "type": "object",
                "properties": {
                    "event_id": {"type": "string", "description": "Event ID"},
                    "response": {"type": "string", "enum": ["accept", "decline", "tentative"], "description": "Your response"},
                    "comment": {"type": "string", "description": "Optional comment"},
                    "sendResponse": {"type": "boolean", "default": True, "description": "Notify organizer"}
                },
                "required": ["event_id", "response"]
            }
        ),
        Tool(
            name="schedule_next_free_slot",
            description="Create a quick meeting in the next time slot (30/60 minutes).",
            inputSchema={
                "type": "object",
                "properties": {
                    "durationMinutes": {"type": "integer", "default": 30, "description": "Duration (30 or 60)"},
                    "subject": {"type": "string", "description": "Event subject"},
                    "attendees": {"type": "array", "items": {"type": "string"}, "description": "Attendee emails (optional)"}
                },
                "required": ["subject"]
            }
        ),
        Tool(
            name="search_events",
            description="Search for calendar events by keyword",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Search query string"
                    },
                    "calendar_id": {
                        "type": "string",
                        "description": "Calendar ID to search in (optional, defaults to primary)",
                        "default": "calendar"
                    },
                    "max_results": {
                        "type": "integer",
                        "description": "Maximum number of results (default: 25)",
                        "default": 25
                    }
                },
                "required": ["query"]
            }
        ),
        Tool(
            name="get_free_busy",
            description="Check free/busy status for a time range",
            inputSchema={
                "type": "object",
                "properties": {
                    "start_datetime": {
                        "type": "string",
                        "description": "Start date/time in ISO 8601 format"
                    },
                    "end_datetime": {
                        "type": "string",
                        "description": "End date/time in ISO 8601 format"
                    },
                    "email_addresses": {
                        "type": "array",
                        "description": "List of email addresses to check (optional, defaults to current user)",
                        "items": {"type": "string"}
                    }
                },
                "required": ["start_datetime", "end_datetime"]
            }
        )
    ]
    return tools

@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
    """Handle tool calls"""
    try:
        if name == "list_calendars":
            result = make_graph_request("GET", "/me/calendars")
            if "error" in result:
                return [TextContent(type="text", text=json.dumps(result, indent=2))]
            
            calendars = result.get("value", [])
            output = f"Found {len(calendars)} calendar(s):\n\n"
            for cal in calendars:
                output += f"📅 {cal.get('name', 'Unnamed')}\n"
                output += f"   ID: {cal.get('id')}\n"
                output += f"   Owner: {cal.get('owner', {}).get('name', 'Unknown')}\n"
                output += f"   Can Edit: {cal.get('canEdit', False)}\n\n"
            
            return [TextContent(type="text", text=output)]
        
        elif name == "list_events":
            calendar_id = arguments.get("calendar_id", "calendar")
            start_dt = arguments["start_datetime"]
            end_dt = arguments["end_datetime"]
            max_results = arguments.get("max_results", 50)
            
            params = {
                "$filter": f"start/dateTime ge '{start_dt}' and end/dateTime le '{end_dt}'",
                "$orderby": "start/dateTime",
                "$top": max_results
            }
            
            endpoint = f"/me/{calendar_id}/events" if calendar_id == "calendar" else f"/me/calendars/{calendar_id}/events"
            result = make_graph_request("GET", endpoint, params=params)
            
            if "error" in result:
                return [TextContent(type="text", text=json.dumps(result, indent=2))]
            
            events = result.get("value", [])
            output = f"Found {len(events)} event(s) between {start_dt} and {end_dt}:\n\n"
            
            for event in events:
                start = event.get("start", {})
                end = event.get("end", {})
                output += f"📅 {event.get('subject', 'No Subject')}\n"
                output += f"   ID: {event.get('id')}\n"
                output += f"   Start: {start.get('dateTime')} ({start.get('timeZone', 'UTC')})\n"
                output += f"   End: {end.get('dateTime')} ({end.get('timeZone', 'UTC')})\n"
                output += f"   Location: {event.get('location', {}).get('displayName', 'None')}\n"
                output += f"   Organizer: {event.get('organizer', {}).get('emailAddress', {}).get('name', 'Unknown')}\n"
                if event.get('isOnlineMeeting'):
                    output += f"   🎥 Online Meeting: {event.get('onlineMeetingUrl', 'Available')}\n"
                output += "\n"
            
            return [TextContent(type="text", text=output)]
        
        elif name == "get_event":
            event_id = arguments["event_id"]
            result = make_graph_request("GET", f"/me/events/{event_id}")
            
            if "error" in result:
                return [TextContent(type="text", text=json.dumps(result, indent=2))]
            
            start = result.get("start", {})
            end = result.get("end", {})
            
            output = f"Event Details:\n\n"
            output += f"📅 Subject: {result.get('subject', 'No Subject')}\n"
            output += f"ID: {result.get('id')}\n"
            output += f"Start: {start.get('dateTime')} ({start.get('timeZone', 'UTC')})\n"
            output += f"End: {end.get('dateTime')} ({end.get('timeZone', 'UTC')})\n"
            output += f"Location: {result.get('location', {}).get('displayName', 'None')}\n"
            output += f"Organizer: {result.get('organizer', {}).get('emailAddress', {}).get('name', 'Unknown')}\n"
            
            body = result.get('body', {})
            if body.get('content'):
                output += f"\nDescription:\n{body.get('content')}\n"
            
            attendees = result.get('attendees', [])
            if attendees:
                output += f"\nAttendees ({len(attendees)}):\n"
                for att in attendees:
                    email = att.get('emailAddress', {})
                    status = att.get('status', {}).get('response', 'none')
                    output += f"  • {email.get('name', 'Unknown')} ({email.get('address')}) - {status}\n"
            
            if result.get('isOnlineMeeting'):
                output += f"\n🎥 Online Meeting: {result.get('onlineMeetingUrl', 'Available')}\n"
            
            return [TextContent(type="text", text=output)]
        
        elif name == "create_event":
            if not HAS_CAL_WRITE:
                return [TextContent(type="text", text="Calendar write scope not granted (Calendars.ReadWrite required).")]
            calendar_id = arguments.get("calendar_id", "calendar")
            
            event_data = {
                "subject": arguments["subject"],
                "start": {
                    "dateTime": arguments["start_datetime"],
                    "timeZone": "UTC"
                },
                "end": {
                    "dateTime": arguments["end_datetime"],
                    "timeZone": "UTC"
                }
            }
            
            if "body" in arguments:
                event_data["body"] = {
                    "contentType": "text",
                    "content": arguments["body"]
                }
            
            if "location" in arguments:
                event_data["location"] = {
                    "displayName": arguments["location"]
                }
            
            if "attendees" in arguments:
                event_data["attendees"] = [
                    {
                        "emailAddress": {"address": email},
                        "type": "required"
                    }
                    for email in arguments["attendees"]
                ]
            
            if arguments.get("is_online_meeting", False):
                event_data["isOnlineMeeting"] = True
            
            if "reminder_minutes" in arguments:
                event_data["reminderMinutesBeforeStart"] = arguments["reminder_minutes"]
            
            endpoint = f"/me/{calendar_id}/events" if calendar_id == "calendar" else f"/me/calendars/{calendar_id}/events"
            result = make_graph_request("POST", endpoint, data=event_data)
            
            if "error" in result:
                return [TextContent(type="text", text=json.dumps(result, indent=2))]
            
            output = f"✅ Event created successfully!\n\n"
            output += f"Subject: {result.get('subject')}\n"
            output += f"ID: {result.get('id')}\n"
            output += f"Start: {result.get('start', {}).get('dateTime')}\n"
            output += f"End: {result.get('end', {}).get('dateTime')}\n"
            
            if result.get('isOnlineMeeting'):
                output += f"\n🎥 Teams Meeting URL: {result.get('onlineMeetingUrl')}\n"
            
            return [TextContent(type="text", text=output)]
        
        elif name == "update_event":
            if not HAS_CAL_WRITE:
                return [TextContent(type="text", text="Calendar write scope not granted (Calendars.ReadWrite required).")]
            event_id = arguments["event_id"]
            update_data = {}
            
            if "subject" in arguments:
                update_data["subject"] = arguments["subject"]
            
            if "start_datetime" in arguments:
                update_data["start"] = {
                    "dateTime": arguments["start_datetime"],
                    "timeZone": "UTC"
                }
            
            if "end_datetime" in arguments:
                update_data["end"] = {
                    "dateTime": arguments["end_datetime"],
                    "timeZone": "UTC"
                }
            
            if "body" in arguments:
                update_data["body"] = {
                    "contentType": "text",
                    "content": arguments["body"]
                }
            
            if "location" in arguments:
                update_data["location"] = {
                    "displayName": arguments["location"]
                }
            
            if "reminder_minutes" in arguments:
                update_data["reminderMinutesBeforeStart"] = arguments["reminder_minutes"]
            
            result = make_graph_request("PATCH", f"/me/events/{event_id}", data=update_data)
            
            if "error" in result:
                return [TextContent(type="text", text=json.dumps(result, indent=2))]
            
            output = f"✅ Event updated successfully!\n\n"
            output += f"Subject: {result.get('subject')}\n"
            output += f"ID: {result.get('id')}\n"
            
            return [TextContent(type="text", text=output)]
        
        elif name == "delete_event":
            if not HAS_CAL_WRITE:
                return [TextContent(type="text", text="Calendar write scope not granted (Calendars.ReadWrite required).")]
            event_id = arguments["event_id"]
            result = make_graph_request("DELETE", f"/me/events/{event_id}")
            
            if "error" in result:
                return [TextContent(type="text", text=json.dumps(result, indent=2))]
            
            return [TextContent(type="text", text=f"✅ Event {event_id} deleted successfully!")]
        
        elif name == "search_events":
            query = arguments["query"]
            calendar_id = arguments.get("calendar_id", "calendar")
            max_results = arguments.get("max_results", 25)
            
            params = {
                "$search": f'"{query}"',
                "$top": max_results
            }
            
            endpoint = f"/me/{calendar_id}/events" if calendar_id == "calendar" else f"/me/calendars/{calendar_id}/events"
            result = make_graph_request("GET", endpoint, params=params)
            
            if "error" in result:
                return [TextContent(type="text", text=json.dumps(result, indent=2))]
            
            events = result.get("value", [])
            output = f"Found {len(events)} event(s) matching '{query}':\n\n"
            
            for event in events:
                start = event.get("start", {})
                output += f"📅 {event.get('subject', 'No Subject')}\n"
                output += f"   ID: {event.get('id')}\n"
                output += f"   Start: {start.get('dateTime')} ({start.get('timeZone', 'UTC')})\n"
                output += f"   Location: {event.get('location', {}).get('displayName', 'None')}\n\n"
            
            return [TextContent(type="text", text=output)]
        
        elif name == "get_free_busy":
            start_dt = arguments["start_datetime"]
            end_dt = arguments["end_datetime"]
            email_addresses = arguments.get("email_addresses", [])
            
            # Get current user email if no addresses provided
            if not email_addresses:
                user_result = make_graph_request("GET", "/me")
                if "error" not in user_result:
                    email_addresses = [user_result.get("mail") or user_result.get("userPrincipalName")]
            
            request_data = {
                "schedules": email_addresses,
                "startTime": {
                    "dateTime": start_dt,
                    "timeZone": "UTC"
                },
                "endTime": {
                    "dateTime": end_dt,
                    "timeZone": "UTC"
                },
                "availabilityViewInterval": 60
            }
            
            result = make_graph_request("POST", "/me/calendar/getSchedule", data=request_data)
            
            if "error" in result:
                return [TextContent(type="text", text=json.dumps(result, indent=2))]
            
            schedules = result.get("value", [])
            output = f"Free/Busy Schedule ({start_dt} to {end_dt}):\n\n"
            
            for schedule in schedules:
                email = schedule.get("scheduleId")
                availability = schedule.get("availabilityView", "")
                schedule_items = schedule.get("scheduleItems", [])
                
                output += f"📧 {email}\n"
                output += f"   Availability: {availability}\n"
                output += f"   Busy periods: {len(schedule_items)}\n"
                
                for item in schedule_items:
                    status = item.get("status", "unknown")
                    start = item.get("start", {}).get("dateTime")
                    end = item.get("end", {}).get("dateTime")
                    output += f"   • {status}: {start} to {end}\n"
                
                output += "\n"
            
            return [TextContent(type="text", text=output)]
        elif name == "rsvp_event":
            event_id = arguments["event_id"]
            resp = arguments["response"]
            comment = arguments.get("comment", "")
            notify = arguments.get("sendResponse", True)
            endpoint = "/me/events/{}/accept".format(event_id) if resp == "accept" else "/me/events/{}/decline".format(event_id) if resp == "decline" else "/me/events/{}/tentativelyAccept".format(event_id)
            result = make_graph_request("POST", endpoint, data={"comment": comment, "sendResponse": notify})
            if "error" in result:
                return [TextContent(type="text", text=json.dumps(result, indent=2))]
            return [TextContent(type="text", text=f"✅ RSVP '{resp}' submitted for event {event_id}.")]
        elif name == "schedule_next_free_slot":
            if not HAS_CAL_WRITE:
                return [TextContent(type="text", text="Calendar write scope not granted (Calendars.ReadWrite required).")]
            subject = arguments["subject"]
            duration = arguments.get("durationMinutes", 30)
            duration = 60 if duration >= 60 else 30
            from datetime import datetime, timedelta, timezone
            now = datetime.now(timezone.utc).replace(microsecond=0)
            start_dt = (now + timedelta(minutes=15))
            end_dt = start_dt + timedelta(minutes=duration)
            event_data = {
                "subject": subject,
                "start": {"dateTime": start_dt.isoformat(), "timeZone": "UTC"},
                "end": {"dateTime": end_dt.isoformat(), "timeZone": "UTC"}
            }
            attendees = arguments.get("attendees", [])
            if attendees:
                event_data["attendees"] = [{"emailAddress": {"address": a}, "type": "required"} for a in attendees]
            create = make_graph_request("POST", "/me/calendar/events", data=event_data)
            if "error" in create:
                return [TextContent(type="text", text=json.dumps(create, indent=2))]
            return [TextContent(type="text", text=f"✅ Scheduled '{subject}' at {start_dt.isoformat()} for {duration} minutes. ID: {create.get('id')}")]
        
        else:
            return [TextContent(type="text", text=f"Unknown tool: {name}")]
    
    except Exception as e:
        logger.error(f"Error executing tool {name}: {e}")
        return [TextContent(type="text", text=f"Error: {str(e)}")]

async def main():
    """Run the MCP server"""
    async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
        await app.run(
            read_stream,
            write_stream,
            app.create_initialization_options()
        )

if __name__ == "__main__":
    asyncio.run(main())
