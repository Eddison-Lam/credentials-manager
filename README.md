# Python Secure Credentials Manager

A lightweight, secure, and team-friendly encrypted configuration manager for Python applications, inspired by Ruby on Rails credentials. It utilizes AES-GCM encryption (via Cryptography's Fernet) and JSON5 to store sensitive environment settings (API tokens, database passwords) securely inside your Git repository without exposing plain-text secrets.

## Features

- AES-GCM Encryption: Securely encrypts secrets into a `.enc` file.
- Master key stored in the user's home directory (`~/.credentials/master.key`), similar to SSH keys.
- Human-Friendly JSON5: Supports comments, unquoted keys, single quotes, and trailing commas for config files.
- Team-Ready Onboarding: Automatically detects and populates workspace editors using a shared `credentials.json5.example` template.
- Automated Type Hints: Smart recursion schema generator extracts type contexts (`<string>`, `<integer>`, `<boolean>`) to update team templates automatically on save.
- Robust Guard Mechanisms: Prevents accidental data leaks to `stdout` via CLI and intercepts critical key-less data corruptions instantly.

---

## Directory Structure

```text
your-project/
├── config/
│   ├── .gitkeep                      # Keeps the empty directory tracked in Git
│   ├── credentials.json5.example     # Shared plaintext schema layout (Tracked in Git)
│   └── credentials.json5.enc         # ENCRYPTED CREDENTIALS (Safe to commit)
└── credential_manager.py            # The management script
```

Master key location (not in the project):
```text
~/.credentials/master.key          # SECRET KEY (stored in user home directory)
```

### Gitignore Configuration
```text
config/*
!config/.gitkeep
!config/credentials.json5.example
```

---

## Usage Guide

### 1. First-Time Initialization
Run the script with your preferred editor flag (e.g., VS Code or Nano). If no keys or configurations exist, the script automatically provisions your environment:
```bash
# Launching with VS Code (Recommended)
python credential_manager.py -e "code --wait"

# Launching with Nano
python credential_manager.py -e "nano"
```
The master key will be generated at `~/.credentials/master.key`.

### 2. Modifying Existing Credentials
To update your secrets at any time, execute the command with the edit argument:
```bash
python credential_manager.py -e "code --wait"
```
Upon closing the editor, you will be prompted:
> *Do you want to update the shared .example template file with this new structure? (y/n):*

Type `y` to automatically update `config/credentials.json5.example` with zero-knowledge structural Type Hints for your teammates.

### 3. Production Deployment (No-File Vault Mode)
In production or CI/CD pipelines, expose the raw token string as an environment variable instead:
```bash
export PYTHON_MASTER_KEY="your-generated-raw-fernet-key-string"
```

### Sharing the Master Key
Share `~/.credentials/master.key` with teammates through a secure channel (password manager, encrypted chat, etc.). Once they place it in their own home directory, they can decrypt the shared `credentials.json5.enc` file.

---

## Code Integration API

```python
from pathlib import Path
from credential_manager import get_secret_key, load_enc

# 1. Acquire the encryption token safely
secret_key = get_secret_key()

# 2. Parse and decrypt into a runtime dictionary mapping
config = load_enc(Path("config/credentials.json5.enc"), secret_key)

# 3. Access credentials cleanly
db_password = config["databases"]["password"]
api_endpoint = config["payment_gateway"]["api_url"]
```
