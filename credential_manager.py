import argparse
import os
import subprocess
import tempfile
from pathlib import Path
from cryptography.fernet import Fernet
import json5

# Master key is now stored in the user's home directory (like SSH keys)
DEFAULT_KEY_PATH = Path.home() / ".credentials" / "master.key"
DEFAULT_CRED_PATH = Path("config/credentials.json5.enc")
DEFAULT_EXAMPLE_PATH = Path("config/credentials.json5.example")
ENV_KEY_NAME = "PYTHON_MASTER_KEY"

def ensure_gitignore(key_path: Path):
    """Ensures the key path is appended to the root .gitignore file if it is inside the project."""
    try:
        # Only add to .gitignore if the key is inside the current working directory
        key_path.relative_to(Path.cwd())
    except ValueError:
        return  # Key is outside the project, no need to gitignore

    gitignore_path = Path(".gitignore")
    rule = str(key_path).replace("\\", "/")

    if not gitignore_path.exists():
        gitignore_path.write_text(f"{rule}\n", encoding="utf-8")
        return

    content = gitignore_path.read_text(encoding="utf-8")
    if rule not in content.splitlines():
        with open(gitignore_path, "a", encoding="utf-8") as f:
            if content and not content.endswith("\n"):
                f.write("\n")
            f.write(f"{rule}\n")

def ensure_master_key(key_path: Path):
    if not key_path.exists():
        key_path.parent.mkdir(parents=True, exist_ok=True)
        secret_key = Fernet.generate_key()
        key_path.write_bytes(secret_key)
        
        # Automatically add to .gitignore if the key is inside the project
        ensure_gitignore(key_path)
        
        print(f"SECURITY WARNING: Secret key generated at [{key_path}]")
        print("SECURITY WARNING: Keep this key private and share it only through secure channels.\n")

def get_secret_key(args_key=None) -> bytes:
    if os.environ.get(ENV_KEY_NAME):
        return os.environ[ENV_KEY_NAME].encode('utf-8')
    key_path = Path(args_key) if args_key else DEFAULT_KEY_PATH
    if key_path.exists():
        return key_path.read_bytes()
    raise FileNotFoundError("Secret key not found.")

def load_enc(cred_path: Path, secret_key: bytes) -> dict:
    fernet = Fernet(secret_key)
    return json5.loads(fernet.decrypt(cred_path.read_bytes()).decode('utf-8'))

def get_initial_template(example_file: Path) -> str:
    if example_file.exists():
        return example_file.read_text(encoding='utf-8')
        
    return (
        "// =========================================================\n"
        "// REFERENCE EXAMPLES (Do not uncomment, write your data below)\n"
        "// =========================================================\n"
        "// {\n"
        "//   environment: 'production',\n"
        "//   debug: false,\n"
        "//   databases: [\n"
        "//     { id: 1, host: 'localhost', password: 'secret_pass' }\n"
        "//   ]\n"
        "// }\n"
        "// =========================================================\n\n"
        "// Write your configuration below this line (Ensure it is valid JSON5):\n"
        "{\n"
        "  \n"
        "}\n"
    )

def strip_values(data):
    """Recursively processes the data structure and replaces leaf values with type hints."""
    if isinstance(data, dict):
        return {k: strip_values(v) for k, v in data.items()}
    elif isinstance(data, list):
        return [strip_values(data[0])] if data else []
    else:
        if isinstance(data, bool):
            return "<boolean>"
        elif isinstance(data, int):
            return "<integer>"
        elif isinstance(data, float):
            return "<float>"
        elif data is None:
            return "<null>"
        else:
            return "<string>"

def update_example(config_dict: dict, example_path: Path):
    """Extracts schema structure, removes values, and dumps to the .example file."""
    clean_structure = strip_values(config_dict)
    example_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Prettify output with 2 spaces indent
    example_content = json5.dumps(clean_structure, indent=2)
    example_path.write_text(example_content, encoding='utf-8')
    print(f"SUCCESS: Team template automatically updated at [{example_path}]")

def edit_cred(cred_path: Path, secret_key: bytes, editor: str, example_path: Path, initial_text: str = None):
    fernet = Fernet(secret_key)
    decrypted_text = initial_text if initial_text is not None else fernet.decrypt(cred_path.read_bytes()).decode('utf-8')
    
    with tempfile.NamedTemporaryFile(mode='w+', suffix='.json5', delete=False) as temp_file:
        temp_file.write(decrypted_text)
        temp_file.flush()
        temp_path = temp_file.name

    try:
        print(f"INSTRUCTION: Opening editor [{editor}]. Save and Close when finished.")
        subprocess.run(f"{editor} {temp_path}", shell=True, check=True)
        
        with open(temp_path, 'r', encoding='utf-8') as f:
            updated_text = f.read()
            
        try:
            config_dict = json5.loads(updated_text)
        except Exception as e:
            print(f"JSON5 syntax error. Changes not saved.\n{e}")
            return

        # Prompt user whether to sync structure back to the shared .example file
        print("Do you want to update the shared .example template file with this new structure? (y/n): ", end="")
        valid_choice = False
        while not valid_choice:
            choice = input().strip().lower()
            match choice:
                case 'y'|'yes'| '1'| 'true':
                    update_example(config_dict, example_path)
                    valid_choice = True
                case 'n'|'no'| '0'| 'false':
                    valid_choice = True
                case _:
                    print("Invalid choice. Please enter 'y' or 'n'.")

        cred_path.write_bytes(fernet.encrypt(updated_text.encode('utf-8')))
    finally:
        if os.path.exists(temp_path):
            os.remove(temp_path)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("-k", "--key")
    parser.add_argument("-c", "--cred")
    parser.add_argument("-x", "--example")
    parser.add_argument("-e", "--edit")
    args = parser.parse_args()
    
    key_file = Path(args.key) if args.key else DEFAULT_KEY_PATH
    cred_file = Path(args.cred) if args.cred else DEFAULT_CRED_PATH
    example_file = Path(args.example) if args.example else DEFAULT_EXAMPLE_PATH
    editor = args.edit if args.edit else "nano"
    
    has_key = bool(os.environ.get(ENV_KEY_NAME)) or key_file.exists()

    # 1. Guard Clauses (Early validation)
    if cred_file.exists() and not has_key:
        raise ValueError(
            f"FATAL ERROR: Encrypted file [{cred_file}] exists, but master key is missing. "
            "Cannot recover data. Please restore key or manually delete the encrypted file."
        )

    # 2. Stop execution if no edit flag is provided
    if not args.edit and cred_file.exists():
        raise argparse.ArgumentError(
            None, "Error: Specify -e/--edit to update credentials. Plain viewing via CLI is disabled for security."
        )

    # 3. Handle setup and pass flow directly into edit_cred
    if not has_key:
        ensure_master_key(key_file)
    
    initial_text = None
    if not cred_file.exists():
        initial_text = get_initial_template(example_file)

    edit_cred(cred_file, get_secret_key(args.key), editor, example_file, initial_text=initial_text)

if __name__ == "__main__":
    main()
