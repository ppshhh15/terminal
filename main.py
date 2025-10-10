import os
import re
import getpass
import socket
import sys
import argparse

VFS_PATH = None
SCRIPT_PATH = None

def get_prompt():
    username = getpass.getuser()
    hostname = socket.gethostname()
    cwd = os.getcwd()
    home = os.path.expanduser("~")
    if cwd == home:
        display_cwd = "~"
    elif cwd.startswith(home + os.sep):
        display_cwd = "~" + cwd[len(home):]
    else:
        display_cwd = cwd
    return f"{username}@{hostname}:{display_cwd}$ "

def expand_env_vars(command: str) -> str:
    def replace_var(match):
        var_name = match.group(1) or match.group(2)
        return os.environ.get(var_name, "")
    pattern = r'\$(\w+)|\$\{([^}]+)\}'
    return re.sub(pattern, replace_var, command)

def execute_command(args):
    if not args:
        return

    cmd = args[0]
    if cmd == "exit":
        print("Exiting shell...")
        return "exit"
    elif cmd == "ls":
        print(f"ls {' '.join(args[1:])}")
    elif cmd == "cd":
        print(f"cd {' '.join(args[1:])}")
    else:
        print(f"shell: command not found: {cmd}")
        return "error"

def run_script(script_path):
    if not os.path.isfile(script_path):
        print(f"shell: script not found: {script_path}", file=sys.stderr)
        return

    with open(script_path, 'r', encoding='utf-8') as f:
        for line_num, line in enumerate(f, 1):
            stripped = line.strip()
            if not stripped or stripped.startswith('#'):
                continue

            print(stripped)
            expanded = expand_env_vars(stripped)
            args = expanded.split()
            result = execute_command(args)
            if result == "exit":
                break

def main():
    global VFS_PATH, SCRIPT_PATH

    parser = argparse.ArgumentParser()
    parser.add_argument('--vfs-path', required=True)
    parser.add_argument('--script', required=False)

    args = parser.parse_args()

    VFS_PATH = args.vfs_path
    SCRIPT_PATH = args.script

    print("[DEBUG] Configuration:")
    print(f"  --vfs-path = {VFS_PATH}")
    print(f"  --script   = {SCRIPT_PATH if SCRIPT_PATH else 'None'}")
    print()

    if not os.path.isdir(VFS_PATH):
        print(f"Warning: VFS path does not exist: {VFS_PATH}", file=sys.stderr)

    if "HOME" not in os.environ:
        os.environ["HOME"] = "/home/user"

    if SCRIPT_PATH:
        run_script(SCRIPT_PATH)
        return

    while True:
        try:
            prompt = get_prompt()
            user_input = input(prompt).strip()
            if not user_input:
                continue
            expanded_input = expand_env_vars(user_input)
            cmd_args = expanded_input.split()
            result = execute_command(cmd_args)
            if result == "exit":
                break
        except KeyboardInterrupt:
            print("\nUse 'exit' to quit.")
        except EOFError:
            print()
            break
        except Exception as e:
            print(f"shell: internal error: {e}")

if __name__ == "__main__":
    main()