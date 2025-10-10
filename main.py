import os
import re
import getpass
import socket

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

def main():
    if "HOME" not in os.environ:
        os.environ["HOME"] = "/home/user"

    while True:
        try:
            prompt = get_prompt()
            user_input = input(prompt).strip()
            if not user_input:
                continue
            expanded_input = expand_env_vars(user_input)
            args = expanded_input.split()
            result = execute_command(args)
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