"""`python -m app` starts the app and opens it in the browser."""

import os
import socket
import threading
import time
import webbrowser

import uvicorn

PORT = int(os.environ.get("XTAB_PORT", 8020))
ADDRESS = f"http://localhost:{PORT}"


def is_taken() -> bool:
    """Trying to connect would take Windows two seconds, so this tries to use the port."""
    with socket.socket() as test:
        try:
            test.bind(("127.0.0.1", PORT))
        except OSError:
            return True
    return False


def show() -> None:
    if not os.environ.get("XTAB_NO_BROWSER"):
        webbrowser.open(ADDRESS)


def show_when_ready(server: uvicorn.Server) -> None:
    while not server.started:
        time.sleep(0.2)
    show()


if is_taken():
    print(f"The app seems to be running already, at {ADDRESS}. If another page opens there, set XTAB_PORT to another number, such as 8021.")
    show()
else:
    server = uvicorn.Server(uvicorn.Config("app.main:app", host="127.0.0.1", port=PORT))
    threading.Thread(target=show_when_ready, args=(server,), daemon=True).start()
    server.run()
