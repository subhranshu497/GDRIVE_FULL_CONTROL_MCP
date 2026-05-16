"""Google Drive API client with OAuth2 authentication."""

import os
import io
import pickle
from pathlib import Path
from typing import Optional

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload, MediaIoBaseUpload, MediaIoBaseDownload
from googleapiclient.errors import HttpError

# Scopes required for full Drive access
SCOPES = ["https://www.googleapis.com/auth/drive"]

BASE_DIR = Path(__file__).parent
CREDENTIALS_FILE = BASE_DIR / "credentials" / "client_secret.json"
TOKEN_FILE = BASE_DIR / "credentials" / "token.pickle"


def get_drive_service():
    """Authenticate and return a Google Drive service object."""
    creds = None

    if TOKEN_FILE.exists():
        with open(TOKEN_FILE, "rb") as f:
            creds = pickle.load(f)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not CREDENTIALS_FILE.exists():
                raise FileNotFoundError(
                    f"OAuth credentials not found at {CREDENTIALS_FILE}. "
                    "Download client_secret.json from Google Cloud Console and place it in the credentials/ folder."
                )
            flow = InstalledAppFlow.from_client_secrets_file(str(CREDENTIALS_FILE), SCOPES)
            creds = flow.run_local_server(port=0)

        TOKEN_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(TOKEN_FILE, "wb") as f:
            pickle.dump(creds, f)

    return build("drive", "v3", credentials=creds)


def list_files(folder_id: Optional[str] = None, page_size: int = 50) -> list[dict]:
    """List files in a folder (defaults to root)."""
    service = get_drive_service()

    query = f"'{folder_id}' in parents" if folder_id else "'root' in parents"
    query += " and trashed = false"

    results = (
        service.files()
        .list(
            q=query,
            pageSize=page_size,
            fields="files(id, name, mimeType, size, modifiedTime, parents)",
        )
        .execute()
    )
    return results.get("files", [])


def search_files(query_text: str, page_size: int = 20) -> list[dict]:
    """Search files by name across all of Drive."""
    service = get_drive_service()

    query = f"name contains '{query_text}' and trashed = false"

    results = (
        service.files()
        .list(
            q=query,
            pageSize=page_size,
            fields="files(id, name, mimeType, size, modifiedTime, parents)",
        )
        .execute()
    )
    return results.get("files", [])


def read_file(file_id: str) -> tuple[str, str]:
    """
    Read file content. Returns (content_text, mime_type).
    For Google Docs/Sheets/Slides, exports as plain text or CSV.
    """
    service = get_drive_service()

    meta = service.files().get(fileId=file_id, fields="name,mimeType").execute()
    mime_type = meta["mimeType"]

    export_types = {
        "application/vnd.google-apps.document": "text/plain",
        "application/vnd.google-apps.spreadsheet": "text/csv",
        "application/vnd.google-apps.presentation": "text/plain",
    }

    buffer = io.BytesIO()

    if mime_type in export_types:
        export_mime = export_types[mime_type]
        request = service.files().export_media(fileId=file_id, mimeType=export_mime)
    else:
        request = service.files().get_media(fileId=file_id)

    downloader = MediaIoBaseDownload(buffer, request)
    done = False
    while not done:
        _, done = downloader.next_chunk()

    content = buffer.getvalue().decode("utf-8", errors="replace")
    return content, mime_type


def create_file(name: str, content: str, folder_id: Optional[str] = None, mime_type: str = "text/plain") -> dict:
    """Create a new file with text content in Drive."""
    service = get_drive_service()

    metadata = {"name": name, "mimeType": mime_type}
    if folder_id:
        metadata["parents"] = [folder_id]

    media = MediaIoBaseUpload(
        io.BytesIO(content.encode("utf-8")),
        mimetype=mime_type,
        resumable=False,
    )

    file = (
        service.files()
        .create(body=metadata, media_body=media, fields="id, name, mimeType, webViewLink")
        .execute()
    )
    return file


def update_file(file_id: str, content: str, new_name: Optional[str] = None) -> dict:
    """Update the content (and optionally name) of an existing file."""
    service = get_drive_service()

    meta = service.files().get(fileId=file_id, fields="name,mimeType").execute()
    mime_type = meta["mimeType"]

    # Google Docs native types cannot be updated via binary upload; convert to plain text mime
    if mime_type.startswith("application/vnd.google-apps"):
        mime_type = "text/plain"

    media = MediaIoBaseUpload(
        io.BytesIO(content.encode("utf-8")),
        mimetype=mime_type,
        resumable=False,
    )

    body = {}
    if new_name:
        body["name"] = new_name

    file = (
        service.files()
        .update(fileId=file_id, body=body, media_body=media, fields="id, name, mimeType, modifiedTime")
        .execute()
    )
    return file


def delete_file(file_id: str) -> dict:
    """Permanently delete a file. Returns metadata of deleted file."""
    service = get_drive_service()

    # Fetch metadata before deletion so we can report what was deleted
    meta = service.files().get(fileId=file_id, fields="id,name,mimeType").execute()
    service.files().delete(fileId=file_id).execute()
    return meta


def get_file_metadata(file_id: str) -> dict:
    """Get metadata for a specific file."""
    service = get_drive_service()
    return (
        service.files()
        .get(fileId=file_id, fields="id,name,mimeType,size,modifiedTime,parents,webViewLink,owners")
        .execute()
    )
