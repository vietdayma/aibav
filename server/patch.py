path = "/usr/local/lib/python3.11/site-packages/passlib/handlers/bcrypt.py"
try:
    with open(path, "r") as f:
        c = f.read()
    c = c.replace("def detect_wrap_bug(", "def OLD_detect_wrap_bug(")
    c += "\n\ndef detect_wrap_bug(ident):\n    return False\n"
    with open(path, "w") as f:
        f.write(c)
    print("Passlib successfully patched")
except Exception as e:
    print(f"Error patching: {e}")
