import os
import re
import sys
import argparse
import getpass
import socket
from pathlib import Path

VFS_PATH = None
SCRIPT_PATH = None
VFS_STRUCTURE = {}
CURRENT_VFS_PATH = "/"


def load_vfs(vfs_root):
    global VFS_STRUCTURE
    vfs_root = Path(vfs_root).resolve()
    if not vfs_root.exists() or not vfs_root.is_dir():
        raise FileNotFoundError(f"VFS root not found or not a directory: {vfs_root}")

    VFS_STRUCTURE["/"] = "dir"

    for root, dirs, files in os.walk(vfs_root):
        rel_root = Path(root).relative_to(vfs_root)
        if rel_root == Path("."):
            vfs_prefix = "/"
        else:
            vfs_prefix = "/" + str(rel_root).replace(os.sep, "/")

        for f in files:
            full_path = vfs_prefix.rstrip("/") + "/" + f if vfs_prefix != "/" else "/" + f
            VFS_STRUCTURE[full_path] = "file"

        for d in dirs:
            full_path = vfs_prefix.rstrip("/") + "/" + d if vfs_prefix != "/" else "/" + d
            VFS_STRUCTURE[full_path] = "dir"


def normalize_vfs_path(path):
    if not path.startswith("/"):
        path = CURRENT_VFS_PATH.rstrip("/") + "/" + path
    parts = path.split("/")
    stack = []
    for part in parts:
        if part == "" or part == ".":
            continue
        elif part == "..":
            if stack:
                stack.pop()
        else:
            stack.append(part)
    return "/" + "/".join(stack) if stack else "/"


def get_physical_path(vfs_path):
    if vfs_path == "/":
        return Path(VFS_PATH)
    rel_path = vfs_path.lstrip("/")
    return Path(VFS_PATH) / rel_path


def get_prompt():
    username = getpass.getuser()
    hostname = socket.gethostname()
    display_cwd = CURRENT_VFS_PATH
    if display_cwd == "/":
        display_cwd = "~"
    elif display_cwd.startswith("/"):
        display_cwd = "~" + display_cwd
    return f"{username}@{hostname}:{display_cwd}$ "


def expand_env_vars(command: str) -> str:
    def replace_var(match):
        var_name = match.group(1) or match.group(2)
        return os.environ.get(var_name, "")
    pattern = r'\$(\w+)|\$\{([^}]+)\}'
    return re.sub(pattern, replace_var, command)


def vfs_ls(path="."):
    target = normalize_vfs_path(path)

    if target not in VFS_STRUCTURE:
        print(f"ls: cannot access '{path}': No such file or directory")
        return

    if VFS_STRUCTURE[target] == "file":
        print(os.path.basename(target))
        return

    contents = []
    target_prefix = target if target == "/" else target + "/"
    for p in VFS_STRUCTURE:
        if p.startswith(target_prefix) and p != target:
            suffix = p[len(target_prefix):]
            if "/" not in suffix:
                contents.append(suffix)
    contents.sort()
    if contents:
        print(" ".join(contents))


def vfs_cd(path):
    global CURRENT_VFS_PATH
    target = normalize_vfs_path(path)
    if target in VFS_STRUCTURE and VFS_STRUCTURE[target] == "dir":
        CURRENT_VFS_PATH = target
    else:
        print(f"cd: no such directory: {path}")


def vfs_head(args):
    num_lines = 10

    if len(args) == 1:
        print("head: missing file operand")
        return
    elif len(args) == 2:
        filepath = args[1]
    elif len(args) >= 3 and args[1] == "-n":
        try:
            num_lines = int(args[2])
            if num_lines < 0:
                print(f"head: invalid number of lines: '{num_lines}'")
                return
            filepath = args[3] if len(args) > 3 else None
        except (ValueError, IndexError):
            print("head: invalid usage")
            return
    else:
        filepath = args[-1]

    if not filepath:
        print("head: missing file operand")
        return

    target = normalize_vfs_path(filepath)
    if target not in VFS_STRUCTURE:
        print(f"head: cannot open '{filepath}' for reading: No such file or directory")
        return
    if VFS_STRUCTURE[target] != "file":
        print(f"head: error reading '{filepath}': Is a directory")
        return

    try:
        phys_path = get_physical_path(target)
        with open(phys_path, 'r', encoding='utf-8', errors='replace') as f:
            for i, line in enumerate(f):
                if i >= num_lines:
                    break
                print(line.rstrip('\n'))
    except Exception as e:
        print(f"head: error reading '{filepath}': {e}")


def vfs_tail(args):
    num_lines = 10

    if len(args) == 1:
        print("tail: missing file operand")
        return
    elif len(args) == 2:
        filepath = args[1]
    elif len(args) >= 3 and args[1] == "-n":
        try:
            num_lines = int(args[2])
            if num_lines < 0:
                print(f"tail: invalid number of lines: '{num_lines}'")
                return
            filepath = args[3] if len(args) > 3 else None
        except (ValueError, IndexError):
            print("tail: invalid usage")
            return
    else:
        filepath = args[-1]

    if not filepath:
        print("tail: missing file operand")
        return

    target = normalize_vfs_path(filepath)
    if target not in VFS_STRUCTURE:
        print(f"tail: cannot open '{filepath}' for reading: No such file or directory")
        return
    if VFS_STRUCTURE[target] != "file":
        print(f"tail: error reading '{filepath}': Is a directory")
        return

    try:
        phys_path = get_physical_path(target)
        with open(phys_path, 'r', encoding='utf-8', errors='replace') as f:
            lines = f.readlines()
        start = max(0, len(lines) - num_lines)
        for line in lines[start:]:
            print(line.rstrip('\n'))
    except Exception as e:
        print(f"tail: error reading '{filepath}': {e}")


def get_parent_dir(path):
    if path == "/":
        return None
    parent = "/".join(path.rstrip("/").split("/")[:-1])
    return parent if parent else "/"


def vfs_mkdir(args):
    if len(args) < 2:
        print("mkdir: missing operand")
        return

    dir_path = args[1]
    target = normalize_vfs_path(dir_path)

    if target in VFS_STRUCTURE:
        print(f"mkdir: cannot create directory '{dir_path}': File exists")
        return

    parent = get_parent_dir(target)
    if parent is None:
        print(f"mkdir: cannot create directory '{dir_path}': Read-only file system")
        return

    if parent not in VFS_STRUCTURE or VFS_STRUCTURE[parent] != "dir":
        print(f"mkdir: cannot create directory '{dir_path}': No such file or directory")
        return

    VFS_STRUCTURE[target] = "dir"
    print(f"[DEBUG] Created directory: {target}")


def vfs_touch(args):
    if len(args) < 2:
        print("touch: missing file operand")
        return

    file_path = args[1]
    target = normalize_vfs_path(file_path)

    if target in VFS_STRUCTURE:
        if VFS_STRUCTURE[target] == "dir":
            print(f"touch: cannot touch '{file_path}': Is a directory")
        return

    parent = get_parent_dir(target)
    if parent is None:
        print(f"touch: cannot touch '{file_path}': Read-only file system")
        return

    if parent not in VFS_STRUCTURE or VFS_STRUCTURE[parent] != "dir":
        print(f"touch: cannot touch '{file_path}': No such file or directory")
        return

    VFS_STRUCTURE[target] = "file"
    print(f"[DEBUG] Created file: {target}")


def execute_command(args):
    if not args:
        return

    cmd = args[0]
    if cmd == "exit":
        print("Exiting shell...")
        return "exit"
    elif cmd == "ls":
        path = args[1] if len(args) > 1 else "."
        vfs_ls(path)
    elif cmd == "cd":
        path = args[1] if len(args) > 1 else "/"
        vfs_cd(path)
    elif cmd == "head":
        vfs_head(args)
    elif cmd == "tail":
        vfs_tail(args)
    elif cmd == "mkdir":
        vfs_mkdir(args)
    elif cmd == "touch":
        vfs_touch(args)
    else:
        print(f"shell: command not found: {cmd}")
        return "error"


def run_script(script_path):
    if not os.path.isfile(script_path):
        print(f"shell: script not found: {script_path}", file=sys.stderr)
        return

    with open(script_path, 'r', encoding='utf-8') as f:
        for line in f:
            stripped = line.strip()
            if not stripped or stripped.startswith('#'):
                continue

            print(stripped)
            expanded = expand_env_vars(stripped)
            cmd_args = expanded.split()
            result = execute_command(cmd_args)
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

    try:
        load_vfs(VFS_PATH)
        print(f"[INFO] VFS loaded with {len(VFS_STRUCTURE)} entries.")
    except Exception as e:
        print(f"shell: failed to load VFS: {e}", file=sys.stderr)
        sys.exit(1)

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