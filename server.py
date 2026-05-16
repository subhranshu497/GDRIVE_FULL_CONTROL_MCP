"""
Google Drive MCP Server
Exposes Google Drive operations as MCP tools.
All destructive operations (create/update/delete) require explicit user approval
through Claude's built-in tool-call confirmation mechanism.
"""

import json
from mcp.server.fastmcp import FastMCP
import gdrive_client as gdrive

mcp = FastMCP(
    name="gdrive-full-control",
    instructions=(
        "You have access to the user's Google Drive. "
        "ALWAYS confirm with the user before creating, updating, or deleting any file. "
        "For read-only operations (list, read, get metadata) you may proceed directly."
    ),
)


# ---------------------------------------------------------------------------
# READ-ONLY TOOLS
# ---------------------------------------------------------------------------

@mcp.tool(
    description=(
        "List files in Google Drive. "
        "Pass folder_id to list a specific folder, or leave empty to list the root. "
        "Use page_size to control how many results are returned (max 50)."
    )
)
def list_drive_files(folder_id: str = "", page_size: int = 30) -> str:
    """List files in a Drive folder or root."""
    files = gdrive.list_files(folder_id=folder_id or None, page_size=page_size)
    if not files:
        return "No files found."
    lines = ["Found {} file(s):\n".format(len(files))]
    for f in files:
        size = f.get("size", "—")
        lines.append(
            f"  • [{f['mimeType'].split('.')[-1]}] {f['name']}\n"
            f"    ID: {f['id']}  |  Modified: {f.get('modifiedTime', 'unknown')}  |  Size: {size} bytes"
        )
    return "\n".join(lines)


@mcp.tool(
    description=(
        "Search for files in Google Drive by name. "
        "Returns matching files with their IDs, types, and modification times."
    )
)
def search_drive_files(query: str, page_size: int = 20) -> str:
    """Search Drive files by name substring."""
    files = gdrive.search_files(query_text=query, page_size=page_size)
    if not files:
        return f"No files found matching '{query}'."
    lines = [f"Found {len(files)} file(s) matching '{query}':\n"]
    for f in files:
        lines.append(
            f"  • {f['name']}\n"
            f"    ID: {f['id']}  |  Type: {f['mimeType']}  |  Modified: {f.get('modifiedTime', 'unknown')}"
        )
    return "\n".join(lines)


@mcp.tool(
    description=(
        "Read the content of a file from Google Drive by its file ID. "
        "Google Docs are exported as plain text, Sheets as CSV, Presentations as plain text. "
        "Binary files are downloaded and returned as text (may be garbled for non-text formats)."
    )
)
def read_drive_file(file_id: str) -> str:
    """Read file content from Drive."""
    content, mime_type = gdrive.read_file(file_id)
    header = f"[File ID: {file_id} | MIME: {mime_type}]\n{'─' * 60}\n"
    return header + content


@mcp.tool(
    description="Get detailed metadata for a specific Google Drive file (name, type, size, owners, link, etc.)."
)
def get_drive_file_metadata(file_id: str) -> str:
    """Get metadata for a Drive file."""
    meta = gdrive.get_file_metadata(file_id)
    return json.dumps(meta, indent=2)


# ---------------------------------------------------------------------------
# WRITE TOOLS  (require user approval via Claude's confirmation prompt)
# ---------------------------------------------------------------------------

@mcp.tool(
    description=(
        "⚠️  REQUIRES USER APPROVAL. "
        "Create a new file in Google Drive with the given name and text content. "
        "Optionally specify a parent folder_id and mime_type (default: text/plain). "
        "Returns the new file's ID and shareable link."
    )
)
def create_drive_file(
    name: str,
    content: str,
    folder_id: str = "",
    mime_type: str = "text/plain",
) -> str:
    """Create a new Drive file."""
    result = gdrive.create_file(
        name=name,
        content=content,
        folder_id=folder_id or None,
        mime_type=mime_type,
    )
    return (
        f"File created successfully!\n"
        f"  Name   : {result['name']}\n"
        f"  ID     : {result['id']}\n"
        f"  Type   : {result['mimeType']}\n"
        f"  Link   : {result.get('webViewLink', 'N/A')}"
    )


@mcp.tool(
    description=(
        "⚠️  REQUIRES USER APPROVAL. "
        "Update the content of an existing Google Drive file by its file ID. "
        "Optionally provide a new_name to rename the file at the same time. "
        "The existing content will be REPLACED with the new content."
    )
)
def update_drive_file(file_id: str, content: str, new_name: str = "") -> str:
    """Update an existing Drive file's content."""
    result = gdrive.update_file(
        file_id=file_id,
        content=content,
        new_name=new_name or None,
    )
    return (
        f"File updated successfully!\n"
        f"  Name     : {result['name']}\n"
        f"  ID       : {result['id']}\n"
        f"  Modified : {result.get('modifiedTime', 'unknown')}"
    )


@mcp.tool(
    description=(
        "Permanently delete a file from Google Drive by its file ID. "
        "The file will be removed immediately (not sent to Trash). "
        "Always confirm the file name with the user before calling this tool, "
        "then call get_drive_file_metadata to verify the correct file ID."
    )
)
def delete_drive_file(file_id: str) -> str:
    """Permanently delete a Drive file."""
    meta = gdrive.delete_file(file_id)
    return (
        f"File permanently deleted.\n"
        f"  Name : {meta['name']}\n"
        f"  ID   : {meta['id']}\n"
        f"  Type : {meta['mimeType']}"
    )


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    mcp.run()
