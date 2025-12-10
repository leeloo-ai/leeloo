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
logger = logging.getLogger('outlook-todo-mcp')

GRAPH = "https://graph.microsoft.com/v1.0"

app = Server("outlook-todo-mcp")

@app.list_tools()
async def list_tools() -> list[Tool]:
    return [
        Tool(
            name="add_todo_task",
            description="Create a Microsoft To Do task in the default list",
            inputSchema={
                "type": "object",
                "properties": {
                    "title": {"type": "string", "description": "Task title"},
                    "dueDateTime": {"type": "string", "description": "ISO 8601 due datetime (optional)"},
                    "notes": {"type": "string", "description": "Task notes (optional)"},
                    "listId": {"type": "string", "description": "Target list ID (optional)"},
                    "listName": {"type": "string", "description": "Target list name (optional)"}
                },
                "required": ["title"]
            }
        ),
        Tool(
            name="list_todo_tasks",
            description="List tasks from the default Microsoft To Do list",
            inputSchema={
                "type": "object",
                "properties": {
                    "top": {"type": "integer", "description": "Max results", "default": 25},
                    "status": {"type": "string", "description": "Filter by status (notStarted|inProgress|completed)", "default": ""},
                    "listId": {"type": "string", "description": "Target list ID (optional)"},
                    "listName": {"type": "string", "description": "Target list name (optional)"}
                },
                "required": []
            }
        ),
        Tool(
            name="complete_todo_task",
            description="Mark a Microsoft To Do task as completed",
            inputSchema={
                "type": "object",
                "properties": {
                    "taskId": {"type": "string", "description": "Task ID to complete"},
                    "listId": {"type": "string", "description": "Target list ID (optional)"},
                    "listName": {"type": "string", "description": "Target list name (optional)"}
                },
                "required": ["taskId"]
            }
        ),
        Tool(
            name="list_todo_lists",
            description="List Microsoft To Do lists for the signed-in user",
            inputSchema={
                "type": "object",
                "properties": {},
                "required": []
            }
        )
    ]

@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
    try:
        headers = get_auth_headers()
        if name == "add_todo_task":
            lists_resp = requests.get(f"{GRAPH}/me/todo/lists", headers=headers)
            if lists_resp.status_code >= 400:
                return [TextContent(type="text", text=f"Error {lists_resp.status_code}: {lists_resp.text}")]
            lists = lists_resp.json().get("value", [])
            list_id_arg = arguments.get("listId")
            list_name = arguments.get("listName")
            chosen = None
            if list_id_arg:
                chosen = next((l for l in lists if l.get("id") == list_id_arg), None)
            elif list_name:
                chosen = next((l for l in lists if (l.get("displayName") or "").lower() == list_name.lower()), None)
            else:
                chosen = lists[0] if lists else None
            if not chosen:
                return [TextContent(type="text", text="No matching To Do list found.")]
            list_id = chosen.get("id")
            payload = {"title": arguments["title"]}
            notes = arguments.get("notes")
            due = arguments.get("dueDateTime")
            if notes:
                payload["body"] = {"content": notes, "contentType": "text"}
            if due:
                payload["dueDateTime"] = {"dateTime": due, "timeZone": "UTC"}
            t_resp = requests.post(f"{GRAPH}/me/todo/lists/{list_id}/tasks", headers=headers, json=payload)
            if t_resp.status_code >= 400:
                return [TextContent(type="text", text=f"Error {t_resp.status_code}: {t_resp.text}")]
            t = t_resp.json()
            return [TextContent(type="text", text=f"✅ Task created\nTitle: {t.get('title')}\nID: {t.get('id')}")]
        elif name == "list_todo_tasks":
            lists_resp = requests.get(f"{GRAPH}/me/todo/lists", headers=headers)
            if lists_resp.status_code >= 400:
                return [TextContent(type="text", text=f"Error {lists_resp.status_code}: {lists_resp.text}")]
            lists = lists_resp.json().get("value", [])
            list_id_arg = arguments.get("listId")
            list_name = arguments.get("listName")
            chosen = None
            if list_id_arg:
                chosen = next((l for l in lists if l.get("id") == list_id_arg), None)
            elif list_name:
                chosen = next((l for l in lists if (l.get("displayName") or "").lower() == list_name.lower()), None)
            else:
                chosen = lists[0] if lists else None
            if not chosen:
                return [TextContent(type="text", text="No matching To Do list found.")]
            list_id = chosen.get("id")
            top = arguments.get("top", 25)
            status_filter = arguments.get("status", "")
            params = {"$top": top}
            tasks_resp = requests.get(f"{GRAPH}/me/todo/lists/{list_id}/tasks", headers=headers, params=params)
            if tasks_resp.status_code >= 400:
                return [TextContent(type="text", text=f"Error {tasks_resp.status_code}: {tasks_resp.text}")]
            tasks = tasks_resp.json().get("value", [])
            if status_filter:
                tasks = [t for t in tasks if t.get("status") == status_filter]
            lines = []
            for t in tasks:
                title = t.get("title")
                tid = t.get("id")
                status = t.get("status")
                due = t.get("dueDateTime", {}).get("dateTime")
                lines.append(f"• {title}\n   ID: {tid}\n   Status: {status}\n   Due: {due or '—'}")
            return [TextContent(type="text", text=("Tasks:\n\n" + "\n\n".join(lines)) or "No tasks found.")]
        elif name == "complete_todo_task":
            lists_resp = requests.get(f"{GRAPH}/me/todo/lists", headers=headers)
            if lists_resp.status_code >= 400:
                return [TextContent(type="text", text=f"Error {lists_resp.status_code}: {lists_resp.text}")]
            lists = lists_resp.json().get("value", [])
            list_id_arg = arguments.get("listId")
            list_name = arguments.get("listName")
            chosen = None
            if list_id_arg:
                chosen = next((l for l in lists if l.get("id") == list_id_arg), None)
            elif list_name:
                chosen = next((l for l in lists if (l.get("displayName") or "").lower() == list_name.lower()), None)
            else:
                chosen = lists[0] if lists else None
            if not chosen:
                return [TextContent(type="text", text="No matching To Do list found.")]
            list_id = chosen.get("id")
            task_id = arguments["taskId"]
            payload = {"status": "completed"}
            patch_resp = requests.patch(f"{GRAPH}/me/todo/lists/{list_id}/tasks/{task_id}", headers=headers, json=payload)
            if patch_resp.status_code >= 400:
                return [TextContent(type="text", text=f"Error {patch_resp.status_code}: {patch_resp.text}")]
            t = patch_resp.json()
            return [TextContent(type="text", text=f"✅ Task completed\nID: {t.get('id')}\nTitle: {t.get('title')}")]
        elif name == "list_todo_lists":
            lists_resp = requests.get(f"{GRAPH}/me/todo/lists", headers=headers)
            if lists_resp.status_code >= 400:
                return [TextContent(type="text", text=f"Error {lists_resp.status_code}: {lists_resp.text}")]
            lists = lists_resp.json().get("value", [])
            if not lists:
                return [TextContent(type="text", text="No To Do lists found.")]
            lines = [f"• {l.get('displayName') or 'Unnamed'}\n   ID: {l.get('id')}" for l in lists]
            return [TextContent(type="text", text="To Do Lists:\n\n" + "\n\n".join(lines))]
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
