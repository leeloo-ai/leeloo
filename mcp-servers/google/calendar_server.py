#!/usr/bin/env python3
"""
Google Calendar MCP Server
Provides calendar operations via Model Context Protocol
"""

import asyncio
import json
from datetime import datetime, timedelta
from typing import Any, Optional
from mcp.server import Server
from mcp.types import Tool, TextContent
from auth import get_calendar_service

# Initialize MCP server
app = Server("gcalendar-mcp")

# Initialize Google Calendar service
try:
    calendar_service = get_calendar_service()
except Exception as e:
    print(f"Warning: Calendar service initialization failed: {e}")
    calendar_service = None


def format_event(event: dict) -> str:
    """Format an event for display."""
    summary = event.get('summary', 'No title')
    start = event.get('start', {}).get('dateTime') or event.get('start', {}).get('date', 'No start time')
    end = event.get('end', {}).get('dateTime') or event.get('end', {}).get('date', 'No end time')
    location = event.get('location', 'No location')
    description = event.get('description', 'No description')
    event_id = event.get('id', 'No ID')
    
    return f"""
Event: {summary}
ID: {event_id}
Start: {start}
End: {end}
Location: {location}
Description: {description}
"""


@app.list_tools()
async def list_tools() -> list[Tool]:
    """List available calendar tools."""
    return [
        Tool(
            name="list_calendars",
            description="List all available calendars",
            inputSchema={
                "type": "object",
                "properties": {},
            }
        ),
        Tool(
            name="list_events",
            description="List events from a calendar within a time range",
            inputSchema={
                "type": "object",
                "properties": {
                    "calendar_id": {
                        "type": "string",
                        "description": "Calendar ID (default: 'primary' for main calendar)",
                        "default": "primary"
                    },
                    "time_min": {
                        "type": "string",
                        "description": "Start time in ISO format (default: now)",
                    },
                    "time_max": {
                        "type": "string",
                        "description": "End time in ISO format (default: 7 days from now)",
                    },
                    "max_results": {
                        "type": "integer",
                        "description": "Maximum number of events to return (default: 10)",
                        "default": 10
                    },
                    "single_events": {
                        "type": "boolean",
                        "description": "Expand recurring events into instances (default: true)",
                        "default": True
                    }
                },
            }
        ),
        Tool(
            name="get_event",
            description="Get details of a specific event",
            inputSchema={
                "type": "object",
                "properties": {
                    "calendar_id": {
                        "type": "string",
                        "description": "Calendar ID (default: 'primary')",
                        "default": "primary"
                    },
                    "event_id": {
                        "type": "string",
                        "description": "Event ID",
                    }
                },
                "required": ["event_id"]
            }
        ),
        Tool(
            name="create_event",
            description="Create a new calendar event",
            inputSchema={
                "type": "object",
                "properties": {
                    "calendar_id": {
                        "type": "string",
                        "description": "Calendar ID (default: 'primary')",
                        "default": "primary"
                    },
                    "summary": {
                        "type": "string",
                        "description": "Event title/summary",
                    },
                    "start_time": {
                        "type": "string",
                        "description": "Start time in ISO format (e.g., '2024-12-07T10:00:00')",
                    },
                    "end_time": {
                        "type": "string",
                        "description": "End time in ISO format",
                    },
                    "description": {
                        "type": "string",
                        "description": "Event description (optional)",
                    },
                    "location": {
                        "type": "string",
                        "description": "Event location (optional)",
                    },
                    "attendees": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of attendee email addresses (optional)",
                    },
                    "timezone": {
                        "type": "string",
                        "description": "Timezone (default: UTC)",
                        "default": "UTC"
                    }
                },
                "required": ["summary", "start_time", "end_time"]
            }
        ),
        Tool(
            name="update_event",
            description="Update an existing calendar event",
            inputSchema={
                "type": "object",
                "properties": {
                    "calendar_id": {
                        "type": "string",
                        "description": "Calendar ID (default: 'primary')",
                        "default": "primary"
                    },
                    "event_id": {
                        "type": "string",
                        "description": "Event ID to update",
                    },
                    "summary": {
                        "type": "string",
                        "description": "New event title/summary (optional)",
                    },
                    "start_time": {
                        "type": "string",
                        "description": "New start time in ISO format (optional)",
                    },
                    "end_time": {
                        "type": "string",
                        "description": "New end time in ISO format (optional)",
                    },
                    "description": {
                        "type": "string",
                        "description": "New event description (optional)",
                    },
                    "location": {
                        "type": "string",
                        "description": "New event location (optional)",
                    },
                    "attendees": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "New list of attendee email addresses (optional)",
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
                    "calendar_id": {
                        "type": "string",
                        "description": "Calendar ID (default: 'primary')",
                        "default": "primary"
                    },
                    "event_id": {
                        "type": "string",
                        "description": "Event ID to delete",
                    }
                },
                "required": ["event_id"]
            }
        ),
        Tool(
            name="search_events",
            description="Search for events by query string",
            inputSchema={
                "type": "object",
                "properties": {
                    "calendar_id": {
                        "type": "string",
                        "description": "Calendar ID (default: 'primary')",
                        "default": "primary"
                    },
                    "query": {
                        "type": "string",
                        "description": "Search query (searches title, description, location, attendees)",
                    },
                    "max_results": {
                        "type": "integer",
                        "description": "Maximum number of events to return (default: 10)",
                        "default": 10
                    }
                },
                "required": ["query"]
            }
        ),
        Tool(
            name="get_free_busy",
            description="Check free/busy information for calendars",
            inputSchema={
                "type": "object",
                "properties": {
                    "calendar_ids": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of calendar IDs to check",
                    },
                    "time_min": {
                        "type": "string",
                        "description": "Start time in ISO format (default: now)",
                    },
                    "time_max": {
                        "type": "string",
                        "description": "End time in ISO format (default: 7 days from now)",
                    }
                },
                "required": ["calendar_ids"]
            }
        )
    ]


@app.call_tool()
async def call_tool(name: str, arguments: Any) -> list[TextContent]:
    """Handle tool calls."""
    
    if calendar_service is None:
        return [TextContent(type="text", text="Calendar service not initialized. Please authenticate first.")]
    
    try:
        if name == "list_calendars":
            return await _list_calendars()
        elif name == "list_events":
            return await _list_events(arguments)
        elif name == "get_event":
            return await _get_event(arguments)
        elif name == "create_event":
            return await _create_event(arguments)
        elif name == "update_event":
            return await _update_event(arguments)
        elif name == "delete_event":
            return await _delete_event(arguments)
        elif name == "search_events":
            return await _search_events(arguments)
        elif name == "get_free_busy":
            return await _get_free_busy(arguments)
        else:
            return [TextContent(type="text", text=f"Unknown tool: {name}")]
    except Exception as e:
        return [TextContent(type="text", text=f"Error: {str(e)}")]


async def _list_calendars() -> list[TextContent]:
    """List all calendars."""
    calendars = calendar_service.calendarList().list().execute()
    
    result = "Your calendars:\n\n"
    for calendar in calendars.get('items', []):
        result += f"- {calendar['summary']}\n"
        result += f"  ID: {calendar['id']}\n"
        result += f"  Access: {calendar.get('accessRole', 'N/A')}\n"
        result += f"  Primary: {calendar.get('primary', False)}\n\n"
    
    return [TextContent(type="text", text=result)]


async def _list_events(arguments: dict) -> list[TextContent]:
    """List events from a calendar."""
    calendar_id = arguments.get('calendar_id', 'primary')
    max_results = arguments.get('max_results', 10)
    single_events = arguments.get('single_events', True)
    
    # Default time range: now to 7 days from now
    time_min = arguments.get('time_min', datetime.utcnow().isoformat() + 'Z')
    time_max = arguments.get('time_max', (datetime.utcnow() + timedelta(days=7)).isoformat() + 'Z')
    
    events_result = calendar_service.events().list(
        calendarId=calendar_id,
        timeMin=time_min,
        timeMax=time_max,
        maxResults=max_results,
        singleEvents=single_events,
        orderBy='startTime' if single_events else None
    ).execute()
    
    events = events_result.get('items', [])
    
    if not events:
        return [TextContent(type="text", text="No events found.")]
    
    result = f"Found {len(events)} events:\n"
    for event in events:
        result += format_event(event)
        result += "\n---\n"
    
    return [TextContent(type="text", text=result)]


async def _get_event(arguments: dict) -> list[TextContent]:
    """Get details of a specific event."""
    calendar_id = arguments.get('calendar_id', 'primary')
    event_id = arguments['event_id']
    
    event = calendar_service.events().get(
        calendarId=calendar_id,
        eventId=event_id
    ).execute()
    
    result = format_event(event)
    return [TextContent(type="text", text=result)]


async def _create_event(arguments: dict) -> list[TextContent]:
    """Create a new event."""
    calendar_id = arguments.get('calendar_id', 'primary')
    timezone = arguments.get('timezone', 'UTC')
    
    event_body = {
        'summary': arguments['summary'],
        'start': {
            'dateTime': arguments['start_time'],
            'timeZone': timezone,
        },
        'end': {
            'dateTime': arguments['end_time'],
            'timeZone': timezone,
        }
    }
    
    if 'description' in arguments:
        event_body['description'] = arguments['description']
    
    if 'location' in arguments:
        event_body['location'] = arguments['location']
    
    if 'attendees' in arguments:
        event_body['attendees'] = [{'email': email} for email in arguments['attendees']]
    
    event = calendar_service.events().insert(
        calendarId=calendar_id,
        body=event_body
    ).execute()
    
    result = f"Event created successfully!\n{format_event(event)}"
    return [TextContent(type="text", text=result)]


async def _update_event(arguments: dict) -> list[TextContent]:
    """Update an existing event."""
    calendar_id = arguments.get('calendar_id', 'primary')
    event_id = arguments['event_id']
    
    # Get existing event
    event = calendar_service.events().get(
        calendarId=calendar_id,
        eventId=event_id
    ).execute()
    
    # Update fields if provided
    if 'summary' in arguments:
        event['summary'] = arguments['summary']
    
    if 'start_time' in arguments:
        event['start']['dateTime'] = arguments['start_time']
    
    if 'end_time' in arguments:
        event['end']['dateTime'] = arguments['end_time']
    
    if 'description' in arguments:
        event['description'] = arguments['description']
    
    if 'location' in arguments:
        event['location'] = arguments['location']
    
    if 'attendees' in arguments:
        event['attendees'] = [{'email': email} for email in arguments['attendees']]
    
    updated_event = calendar_service.events().update(
        calendarId=calendar_id,
        eventId=event_id,
        body=event
    ).execute()
    
    result = f"Event updated successfully!\n{format_event(updated_event)}"
    return [TextContent(type="text", text=result)]


async def _delete_event(arguments: dict) -> list[TextContent]:
    """Delete an event."""
    calendar_id = arguments.get('calendar_id', 'primary')
    event_id = arguments['event_id']
    
    calendar_service.events().delete(
        calendarId=calendar_id,
        eventId=event_id
    ).execute()
    
    return [TextContent(type="text", text=f"Event {event_id} deleted successfully.")]


async def _search_events(arguments: dict) -> list[TextContent]:
    """Search for events."""
    calendar_id = arguments.get('calendar_id', 'primary')
    query = arguments['query']
    max_results = arguments.get('max_results', 10)
    
    events_result = calendar_service.events().list(
        calendarId=calendar_id,
        q=query,
        maxResults=max_results,
        singleEvents=True,
        orderBy='startTime'
    ).execute()
    
    events = events_result.get('items', [])
    
    if not events:
        return [TextContent(type="text", text=f"No events found matching '{query}'.")]
    
    result = f"Found {len(events)} events matching '{query}':\n"
    for event in events:
        result += format_event(event)
        result += "\n---\n"
    
    return [TextContent(type="text", text=result)]


async def _get_free_busy(arguments: dict) -> list[TextContent]:
    """Get free/busy information."""
    calendar_ids = arguments['calendar_ids']
    
    # Default time range: now to 7 days from now
    time_min = arguments.get('time_min', datetime.utcnow().isoformat() + 'Z')
    time_max = arguments.get('time_max', (datetime.utcnow() + timedelta(days=7)).isoformat() + 'Z')
    
    body = {
        "timeMin": time_min,
        "timeMax": time_max,
        "items": [{"id": cal_id} for cal_id in calendar_ids]
    }
    
    freebusy_result = calendar_service.freebusy().query(body=body).execute()
    
    result = "Free/Busy Information:\n\n"
    for calendar_id in calendar_ids:
        result += f"Calendar: {calendar_id}\n"
        busy_times = freebusy_result['calendars'].get(calendar_id, {}).get('busy', [])
        
        if not busy_times:
            result += "  No busy times\n"
        else:
            result += "  Busy times:\n"
            for busy in busy_times:
                result += f"    {busy['start']} - {busy['end']}\n"
        result += "\n"
    
    return [TextContent(type="text", text=result)]


async def main():
    """Run the MCP server."""
    from mcp.server.stdio import stdio_server
    
    async with stdio_server() as (read_stream, write_stream):
        await app.run(
            read_stream,
            write_stream,
            app.create_initialization_options()
        )


if __name__ == "__main__":
    asyncio.run(main())
