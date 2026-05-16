# Google Drive MCP Server

A Model Context Protocol (MCP) server that gives Claude full control over your Google Drive — with your approval for every write operation.

## Tools exposed

| Tool | Operation | Approval needed? |
|------|-----------|-----------------|
| `list_drive_files` | List files in a folder or root | No |
| `search_drive_files` | Search files by name | No |
| `read_drive_file` | Read file content | No |
| `get_drive_file_metadata` | Get file details | No |
| `create_drive_file` | Create a new file | **Yes** |
| `update_drive_file` | Replace file content | **Yes** |
| `delete_drive_file` | Permanently delete a file | **Yes** |

---

## Setup

### Step 1 — Install dependencies

```bash
cd GDRIVE_FULL_CONTROL_MCP
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Step 2 — Create a Google Cloud project & enable Drive API

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project (e.g. `gdrive-mcp`)
3. Navigate to **APIs & Services → Library**
4. Search for **Google Drive API** and click **Enable**

### Step 3 — Create OAuth 2.0 credentials

1. Go to **APIs & Services → Credentials**
2. Click **+ Create Credentials → OAuth client ID**
3. Application type: **Desktop app**
4. Name it anything (e.g. `gdrive-mcp-client`)
5. Click **Create**, then **Download JSON**
6. Rename the downloaded file to `client_secret.json`
7. Place it in the `credentials/` folder:
   ```
   GDRIVE_FULL_CONTROL_MCP/
   └── credentials/
       └── client_secret.json   ← put it here
   ```

> If this is your first time using Google OAuth, you may need to set up the **OAuth consent screen** first (APIs & Services → OAuth consent screen → External → fill in App name + your email).

### Step 4 — First-time authentication

Run the server once manually to trigger the browser OAuth flow:

```bash
source .venv/bin/activate
python server.py
```

A browser window will open asking you to log in to Google and grant Drive access. After approval, a `token.pickle` file is saved in `credentials/` — subsequent runs will reuse it automatically.

### Step 5 — Register with Claude Code (claude terminal)

Add the server to your Claude Code MCP config. Run:

```bash
claude mcp add gdrive-full-control \
  -s user \
  -- /Users/subh/Documents/Career/CODEBASE/AI/GDRIVE_FULL_CONTROL_MCP/.venv/bin/python \
     /Users/subh/Documents/Career/CODEBASE/AI/GDRIVE_FULL_CONTROL_MCP/server.py
```

Or manually edit `~/.claude/settings.json` and add under `mcpServers`:

```json
{
  "mcpServers": {
    "gdrive-full-control": {
      "command": "/Users/subh/Documents/Career/CODEBASE/AI/GDRIVE_FULL_CONTROL_MCP/.venv/bin/python",
      "args": [
        "/Users/subh/Documents/Career/CODEBASE/AI/GDRIVE_FULL_CONTROL_MCP/server.py"
      ]
    }
  }
}
```

### Step 6 — Verify the server is connected

Start a new Claude Code session and run:

```
/mcp
```

You should see `gdrive-full-control` listed as a connected server with all 7 tools.

---

## Usage examples

Once connected, just talk to Claude naturally:

- *"List the files in my Drive root"*
- *"Search for files named 'budget'"*
- *"Read the content of file ID 1aBcDeFgH..."*
- *"Create a file called notes.txt with content 'hello world'"*
- *"Update file 1aBcDeFgH with this new content: ..."*
- *"Delete file 1aBcDeFgH"* — Claude will confirm before executing

---

## Security notes

- `credentials/` is gitignored — never commit `client_secret.json` or `token.pickle`
- Write/delete tools include `⚠️ REQUIRES USER APPROVAL` in their description — Claude's permission prompt will fire before any destructive action
- The OAuth token is stored locally in `credentials/token.pickle`
