#!/usr/bin/env python3
"""
Google Drive MCP Server - Windows Fixed Version

Fixed Windows asyncio compatibility issues.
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
from typing import Any, Dict, List, Optional

# Import MCP components
from mcp.server.models import InitializationOptions
from mcp.server import NotificationOptions, Server
from mcp.types import Resource, Tool, TextContent
import mcp.types as types
from mcp.server.stdio import stdio_server

# Import Google Drive Auth
from auth import get_drive_service

# Configure minimal logging to avoid console issues
logging.basicConfig(level=logging.CRITICAL)
logger = logging.getLogger("gdrive-mcp")

class GoogleDriveMCP:
    """Google Drive MCP Server - Windows Compatible."""
    
    def __init__(self):
        self.service = None
        self.server = Server("leeloo-gdrive-mcp")
        self._setup_handlers()
    
    def _setup_handlers(self):
        """Setup MCP handlers."""
        
        @self.server.list_tools()
        async def handle_list_tools() -> list[Tool]:
            return [
                Tool(
                    name="list_files",
                    description="List files in Google Drive",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "max_results": {
                                "type": "integer", 
                                "description": "Maximum number of files to return (default: 10)",
                                "default": 10
                            },
                            "folder_id": {
                                "type": "string",
                                "description": "List files in specific folder (optional)"
                            }
                        }
                    }
                ),
                Tool(
                    name="search_files",
                    description="Search Google Drive files",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "query": {
                                "type": "string", 
                                "description": "Search query (e.g., 'name contains \"document\"')"
                            },
                            "max_results": {
                                "type": "integer", 
                                "description": "Maximum number of results (default: 10)",
                                "default": 10
                            }
                        },
                        "required": ["query"]
                    }
                ),
                Tool(
                    name="read_file",
                    description="Read content of a text file from Google Drive",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "file_id": {
                                "type": "string", 
                                "description": "Google Drive file ID"
                            }
                        },
                        "required": ["file_id"]
                    }
                ),
                Tool(
                    name="get_file_info",
                    description="Get detailed metadata for a file",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "file_id": {
                                "type": "string", 
                                "description": "Google Drive file ID"
                            }
                        },
                        "required": ["file_id"]
                    }
                ),
                Tool(
                    name="download_file",
                    description="Download a file from Google Drive to local storage",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "file_id": {
                                "type": "string",
                                "description": "Google Drive file ID"
                            },
                            "destination": {
                                "type": "string",
                                "description": "Local path to save the file"
                            }
                        },
                        "required": ["file_id", "destination"]
                    }
                ),
                Tool(
                    name="create_folder",
                    description="Create a new folder in Google Drive",
                    inputSchema={
                        "type": "object",
                        "properties": {
                            "name": {
                                "type": "string",
                                "description": "Folder name"
                            },
                            "parent_id": {
                                "type": "string",
                                "description": "Parent folder ID (optional, root if not specified)"
                            }
                        },
                        "required": ["name"]
                    }
                )
            ]
        
        @self.server.call_tool()
        async def handle_call_tool(name: str, arguments: dict) -> list[types.TextContent]:
            try:
                await self._ensure_authenticated()
                
                if name == "list_files":
                    result = await self._list_files(
                        arguments.get("max_results", 10),
                        arguments.get("folder_id")
                    )
                elif name == "search_files":
                    result = await self._search_files(
                        arguments["query"], 
                        arguments.get("max_results", 10)
                    )
                elif name == "read_file":
                    result = await self._read_file(arguments["file_id"])
                elif name == "get_file_info":
                    result = await self._get_file_info(arguments["file_id"])
                elif name == "download_file":
                    result = await self._download_file(
                        arguments["file_id"],
                        arguments["destination"]
                    )
                elif name == "create_folder":
                    result = await self._create_folder(
                        arguments["name"],
                        arguments.get("parent_id")
                    )
                else:
                    result = f"Unknown tool: {name}"
                
                return [types.TextContent(type="text", text=result)]
            
            except Exception as e:
                error_msg = f"Error in {name}: {str(e)}"
                return [types.TextContent(type="text", text=error_msg)]
    
    async def _ensure_authenticated(self):
        """Ensure Google Drive authentication."""
        if self.service:
            return
        
        self.service = get_drive_service()
    
    async def _list_files(self, max_results: int = 10, folder_id: str = None) -> str:
        """List files in Google Drive."""
        try:
            from googleapiclient.errors import HttpError
            
            # Build query
            query = "trashed=false"
            if folder_id:
                query += f" and '{folder_id}' in parents"
            
            results = self.service.files().list(
                q=query,
                pageSize=min(max_results, 100),
                fields="files(id, name, mimeType, size, modifiedTime, webViewLink, parents)",
                orderBy="modifiedTime desc"
            ).execute()
            
            files = results.get('files', [])
            if not files:
                return "No files found in Google Drive."
            
            file_list = []
            for file in files:
                file_info = {
                    "name": file['name'],
                    "id": file['id'],
                    "type": file['mimeType'],
                    "size": file.get('size', 'N/A'),
                    "modified": file['modifiedTime'],
                    "link": file.get('webViewLink', 'N/A')
                }
                file_list.append(file_info)
            
            return json.dumps(file_list, indent=2)
        
        except Exception as e:
            return f"Error listing files: {e}"
    
    async def _search_files(self, query: str, max_results: int = 10) -> str:
        """Search files in Google Drive."""
        try:
            # Ensure the query includes trashed=false
            search_query = f"({query}) and trashed=false"
            
            results = self.service.files().list(
                q=search_query,
                pageSize=min(max_results, 100),
                fields="files(id, name, mimeType, size, modifiedTime, webViewLink)",
                orderBy="modifiedTime desc"
            ).execute()
            
            files = results.get('files', [])
            if not files:
                return f"No files found for query: '{query}'"
            
            file_list = []
            for file in files:
                file_info = {
                    "name": file['name'],
                    "id": file['id'],
                    "type": file['mimeType'],
                    "size": file.get('size', 'N/A'),
                    "modified": file['modifiedTime'],
                    "link": file.get('webViewLink', 'N/A')
                }
                file_list.append(file_info)
            
            return json.dumps(file_list, indent=2)
        
        except Exception as e:
            return f"Error searching files: {e}"
    
    async def _read_file(self, file_id: str) -> str:
        """Read file content from Google Drive."""
        try:
            from googleapiclient.http import MediaIoBaseDownload
            import io
            
            # Get file metadata first
            file_meta = self.service.files().get(fileId=file_id).execute()
            mime_type = file_meta['mimeType']
            file_name = file_meta['name']
            
            # Handle different file types
            if mime_type.startswith('application/vnd.google-apps.'):
                # Google Workspace files need to be exported
                if mime_type == 'application/vnd.google-apps.document':
                    request = self.service.files().export_media(
                        fileId=file_id, mimeType='text/plain'
                    )
                elif mime_type == 'application/vnd.google-apps.spreadsheet':
                    request = self.service.files().export_media(
                        fileId=file_id, mimeType='text/csv'
                    )
                elif mime_type == 'application/vnd.google-apps.presentation':
                    request = self.service.files().export_media(
                        fileId=file_id, mimeType='text/plain'
                    )
                else:
                    return f"Cannot read {mime_type} files. File: {file_name}"
            else:
                # Regular files - check if text-based
                if not mime_type.startswith('text/') and mime_type not in [
                    'application/json', 'application/xml', 'application/javascript'
                ]:
                    return f"File '{file_name}' is binary ({mime_type}). Use download_file tool instead."
                
                request = self.service.files().get_media(fileId=file_id)
            
            # Download the content
            file_io = io.BytesIO()
            downloader = MediaIoBaseDownload(file_io, request)
            
            done = False
            while not done:
                status, done = downloader.next_chunk()
            
            # Decode content
            content = file_io.getvalue().decode('utf-8', errors='ignore')
            
            # Add file info header
            header = f"=== File: {file_name} ({mime_type}) ===\n\n"
            return header + content
        
        except Exception as e:
            return f"Error reading file: {e}"
    
    async def _get_file_info(self, file_id: str) -> str:
        """Get detailed file metadata."""
        try:
            file_info = self.service.files().get(
                fileId=file_id,
                fields="*"
            ).execute()
            
            # Format the most useful information
            formatted_info = {
                "id": file_info['id'],
                "name": file_info['name'],
                "mimeType": file_info['mimeType'],
                "size": file_info.get('size', 'N/A'),
                "createdTime": file_info['createdTime'],
                "modifiedTime": file_info['modifiedTime'],
                "owners": [owner['displayName'] for owner in file_info.get('owners', [])],
                "webViewLink": file_info.get('webViewLink', 'N/A'),
                "parents": file_info.get('parents', [])
            }
            
            return json.dumps(formatted_info, indent=2, default=str)
        
        except Exception as e:
            return f"Error getting file info: {e}"
    
    async def _download_file(self, file_id: str, destination: str) -> str:
        """Download a file to local storage."""
        try:
            from googleapiclient.http import MediaIoBaseDownload
            import io
            
            # Get file metadata
            file_meta = self.service.files().get(fileId=file_id).execute()
            file_name = file_meta['name']
            
            # Download file
            request = self.service.files().get_media(fileId=file_id)
            
            # Ensure destination directory exists
            os.makedirs(os.path.dirname(os.path.abspath(destination)), exist_ok=True)
            
            with open(destination, 'wb') as f:
                downloader = MediaIoBaseDownload(f, request)
                done = False
                while not done:
                    status, done = downloader.next_chunk()
            
            return f"File '{file_name}' downloaded successfully to: {destination}"
        
        except Exception as e:
            return f"Error downloading file: {e}"
    
    async def _create_folder(self, name: str, parent_id: str = None) -> str:
        """Create a new folder in Google Drive."""
        try:
            file_metadata = {
                'name': name,
                'mimeType': 'application/vnd.google-apps.folder'
            }
            
            if parent_id:
                file_metadata['parents'] = [parent_id]
            
            folder = self.service.files().create(
                body=file_metadata,
                fields='id, name, webViewLink'
            ).execute()
            
            return json.dumps({
                "id": folder['id'],
                "name": folder['name'],
                "link": folder.get('webViewLink', 'N/A')
            }, indent=2)
        
        except Exception as e:
            return f"Error creating folder: {e}"
    
    async def run(self):
        """Run the MCP server."""
        try:
            async with stdio_server() as (read_stream, write_stream):
                await self.server.run(
                    read_stream,
                    write_stream,
                    InitializationOptions(
                        server_name="gdrive-mcp",
                        server_version="1.0.0",
                        capabilities=self.server.get_capabilities(
                            notification_options=NotificationOptions(),
                            experimental_capabilities={}
                        )
                    )
                )
        except Exception as e:
            logger.critical(f"MCP Server Error: {e}")
            raise

async def main():
    """Main entry point."""
    try:
        server = GoogleDriveMCP()
        await server.run()
    except KeyboardInterrupt:
        pass
    except Exception as e:
        logger.critical(f"Startup Error: {e}")
        raise

if __name__ == "__main__":
    asyncio.run(main())
