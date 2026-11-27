<div align="center">
  <img src="logo.svg" alt="GoFileCLI Logo" width="500"/>
  <h1>GoFileCLI v2.1.0</h1>
  <p><i>The modern command-line & interactive TUI companion for <a href="https://gofile.io/">GoFile.io</a></i></p>
  <p>
    <a href="https://www.python.org"><img src="https://img.shields.io/badge/python-3.10+-blue.svg?style=flat-square&logo=python&logoColor=white" alt="Python"/></a>
    <a href="https://gofile.io/api"><img src="https://img.shields.io/badge/API-GoFile-orange.svg?style=flat-square" alt="GoFile"/></a>
    <a href="https://github.com/Abdo-omran2206/Gofilecli/issues"><img src="https://img.shields.io/badge/contributions-welcome-brightgreen.svg?style=flat-square" alt="Contributions Welcome"/></a>
  </p>
</div>

---

## Features

- 📤 **Upload** single files or entire folders concurrently (`ThreadPoolExecutor`) with live Rich progress bars
- 📥 **Download** files from any GoFile link or content ID with `.part` resume & password support
- 📱 **Terminal QR Codes** rendered directly in your terminal for instant mobile sharing
- ☁️ **Cloud Manager** to browse your GoFile account root folder, set passwords/expiry, or delete remote content
- 🗃️ **Smart Upload History** stored in SQLite (`%LOCALAPPDATA%\GofileCli`) with search, JSON/CSV export & cloud deletion
- 📋 **Auto-Copy** download links to clipboard automatically after upload
- 🔔 **Desktop Toast Notifications** on upload/download completion (Windows)
- 🖱️ **Windows Explorer Right-Click Menu** integration (*"Upload with GoFileCLI"*)
- 🎹 **Modern Arrow-Key TUI** (`↑`/`↓`, `Enter`, quick-jump hotkeys, `Esc`/`q`) **and** full scriptable CLI
- 🔄 **GitHub Update Checker** (`gofilecli update`)

---

## Project Structure

```
Gofilecli/
├── pyproject.toml                       # PEP 621 package metadata & dependencies
├── readme.md
├── logo.svg
└── src/
    └── gofilecli/
        ├── __init__.py                  # Package version (2.1.0)
        ├── __main__.py                  # Entry point — CLI or interactive TUI
        ├── cli/
        │   ├── parser.py                # argparse subcommand definitions
        │   └── commands.py              # CLI command handlers
        ├── lib/
        │   ├── gofile.py                # GoFile API client (upload, download, cloud)
        │   ├── config.py                # .env config stored in AppData\Local\GofileCli
        │   └── db.py                    # SQLite history DB stored in AppData\Local\GofileCli
        ├── screens/
        │   ├── upload_menu.py           # Interactive upload screen
        │   ├── download_menu.py         # Interactive download screen
        │   ├── history_menu.py          # Interactive history browser (search, QR, export)
        │   ├── cloud_menu.py            # Interactive GoFile Cloud manager
        │   ├── account_menu.py          # Token login/logout & live account info
        │   └── settings_menu.py         # In-place settings toggles & update check
        └── utils/
            ├── paths.py                 # %LOCALAPPDATA%\GofileCli path resolution
            ├── ui.py                    # ASCII header, arrow-key menu engine, progress bars
            ├── qr.py                    # Unicode half-block terminal QR renderer
            ├── notify.py                # Windows toast notifications
            ├── updater.py               # GitHub release update checker
            └── windows_integration.py   # Windows Explorer context menu (HKCU)
```

---

## Installation

```bash
git clone https://github.com/Abdo-omran2206/Gofilecli.git
cd Gofilecli
pip install -e .
```

**Dependencies** (managed in `pyproject.toml`):
- `requests>=2.25.1`
- `rich>=13.0`
- `prompt-toolkit>=3.0.0`
- `pyperclip>=1.8`
- `python-dotenv>=1.0.0`
- `qrcode>=7.4`
- `art>=5.9`

---

## Usage

### Interactive TUI Mode

Launch the arrow-key interactive dashboard:

```bash
gofilecli
# or
python -m gofilecli
```

Navigate with **`↑` / `↓`** (or `j`/`k`), **`Enter`** to select, **`1`–`7`** for quick-jump, and **`Esc` / `q`** to go back or quit.

---

### CLI Mode

```bash
gofilecli <command> [options]
```

#### `upload` — Upload files or folders

```bash
gofilecli upload <FILE_PATH> [FILE_PATH ...] [--no-save] [--password PWD] [--expire DAYS] [--qr]
```

| Option | Description |
|---|---|
| `FILE_PATH` | One or more file or folder paths |
| `--no-save` | Skip saving to local history database |
| `--password PWD` | Protect uploaded folder with a password *(active account)* |
| `--expire DAYS` | Set folder expiration in days *(active account)* |
| `--qr` | Display a terminal QR code for the download link |

#### `download` — Download from a GoFile link or ID

```bash
gofilecli download <URL_OR_ID> [-o DIR] [-p PASSWORD]
```

#### `history` — View, search, export or manage history

```bash
gofilecli history [--show ID] [--delete ID] [--clear] [--search QUERY] [--export PATH]
```

```bash
gofilecli history --search "report"
gofilecli history --export backup.json
gofilecli history --export backup.csv
```

#### `token` — Manage your GoFile API token

```bash
gofilecli token [--set API_TOKEN] [--remove]
```

#### `config` — Manage configuration settings

```bash
gofilecli config [--toggle-autosave] [--get-autosave]
                 [--toggle-autocopy] [--get-autocopy]
                 [--toggle-notifications]
                 [--toggle-account-status] [--get-account-status]
```

#### `update` & `version`

```bash
gofilecli update     # Check GitHub for a newer release
gofilecli version    # Show installed version
```

---

## Local Data & Configuration

All local configuration (`.env`) and history (`gofilecli.db`) are stored in:
- **Windows:** `%LOCALAPPDATA%\GofileCli\`
- **Linux / macOS:** `~/.local/share/GofileCli/`

| Key | Default | Description |
|---|---|---|
| `API_TOKEN` | *(empty)* | Your GoFile API token |
| `ACCOUNT_STATUS` | `guest` | `guest` or `active` |
| `AUTO_SAVE` | `true` | Save uploads to SQLite history automatically |
| `AUTO_COPY` | `true` | Copy download link to clipboard after upload |
| `NOTIFICATIONS` | `true` | Show desktop toast notifications |

---

## Author

Made by [AkiraOmran](https://github.com/Abdo-omran2206)
