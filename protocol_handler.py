import os
import subprocess
import sys
import time
import urllib.parse
import urllib.request

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SERVER_URL = "http://127.0.0.1:5000"


def is_server_running() -> bool:
    try:
        with urllib.request.urlopen(f"{SERVER_URL}/api/memory", timeout=1.5) as r:
            return r.status == 200
    except Exception:
        return False


def start_server() -> None:
    creation_flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    subprocess.Popen(
        [sys.executable, "-W", "ignore", os.path.join(BASE_DIR, "server.py")],
        cwd=BASE_DIR,
        creationflags=creation_flags,
    )
    for _ in range(30):
        if is_server_running():
            return
        time.sleep(0.3)


def main() -> None:
    raw = sys.argv[1] if len(sys.argv) > 1 else ""
    if not is_server_running():
        start_server()

    target = SERVER_URL
    if raw.startswith("charliz://"):
        parsed = urllib.parse.urlparse(raw)
        if parsed.netloc == "ask" and parsed.path.strip("/"):
            q = urllib.parse.quote(urllib.parse.unquote(parsed.path.strip("/")))
            target = f"{SERVER_URL}/?q={q}"
        elif parsed.netloc == "logs":
            target = f"{SERVER_URL}/?view=logs"
        elif parsed.netloc == "memory":
            target = f"{SERVER_URL}/?view=memory"

    if os.name == "nt":
        os.startfile(target)


if __name__ == "__main__":
    main()