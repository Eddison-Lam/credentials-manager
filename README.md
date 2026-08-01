# Python Secure Credentials Manager

A lightweight, secure, and team-friendly encrypted configuration manager for Python applications, inspired by Ruby on Rails credentials. It utilizes AES-GCM encryption (via Cryptography's Fernet) and JSON5 to store sensitive environment settings (API tokens, database passwords) securely inside your Git repository without exposing plain-text secrets.

## Features

- AES-GCM Encryption: Securely encrypts secrets into a `.enc` file using a localized `.master.key`.
- Human-Friendly JSON5: Supports comments, unquoted keys, single quotes, and trailing commas for config files.
- Team-Ready Onboarding: Automatically detects and populates workspace editors using a shared `credentials.json5.example` template.
- Automated Type Hints: Smart recursion schema generator extracts type contexts (`<string>`, `<integer>`, `<boolean>`) to update team templates automatically on save.
- Robust Guard Mechanisms: Prevents accidental data leaks to `stdout` via CLI and intercepts critical key-less data corruptions instantly.

---

## Directory Structure

Ensure your project keeps the following architecture. Add `config/*` to your `.gitignore` while preserving the folder layout using `.gitkeep`.

```text
your-project/
├── config/
│   ├── .gitkeep                      # Keeps the empty directory tracked in Git
│   ├── credentials.json5.example     # Shared plaintext schema layout (Tracked in Git)
│   ├── .master.key                   # SECRET KEY (DO NOT COMMIT)
│   └── credentials.json5.enc         # ENCRYPTED CREDENTIALS (Safe to commit)
└── secure_cred.py                    # The management script
```

### Gitignore Configuration
To safely ignore secrets while preserving the directory structure and shared configuration template, add this to your `.gitignore`:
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
python secure_cred.py -e "code --wait"

# Launching with Nano
python secure_cred.py -e "nano"
```
Note: If a shared `config/credentials.json5.example` exists, it will load it as your baseline template. If not, it falls back to a clean interactive boilerplate.

### 2. Modifying Existing Credentials
To update your secrets at any time, execute the command with the edit argument:
```bash
python secure_cred.py -e "code --wait"
```
Upon closing the editor, you will be prompted:
> *Do you want to update the shared .example template file with this new structure? (y/n):*

Type `y` to automatically update `config/credentials.json5.example` with zero-knowledge structural Type Hints for your teammates.

### 3. Production Deployment (No-File Vault Mode)
In production or CI/CD pipelines where storing `.master.key` as a file is prohibited, expose the raw token string as an environment variable instead:
```bash
export PYTHON_MASTER_KEY="your-generated-raw-fernet-key-string"
```

---

## Code Integration API

To securely consume these settings natively inside your codebase without triggering CLI print logs or terminal leak vulnerabilities:

```python
from pathlib import Path
from secure_cred import get_secret_key, load_enc

# 1. Acquire the encryption token safely
secret_key = get_secret_key()

# 2. Parse and decrypt into a runtime dictionary mapping
config = load_enc(Path("config/credentials.json5.enc"), secret_key)

# 3. Access credentials cleanly
db_password = config["databases"]["password"]
api_endpoint = config["payment_gateway"]["api_url"]
```
