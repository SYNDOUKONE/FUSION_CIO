from __future__ import annotations

import os
import site
import sys
import threading
import time
import webbrowser
from pathlib import Path

RUNTIME_DIR = Path(__file__).resolve().parent
INSTALL_DIR = RUNTIME_DIR.parent
SITE_PACKAGES = RUNTIME_DIR / "Lib" / "site-packages"

sys.path.insert(0, str(RUNTIME_DIR / "backend"))
site.addsitedir(str(SITE_PACKAGES))
os.environ["CIO_DATA_DIR"] = os.environ.get("CIO_DATA_DIR", str(Path.home() / "CIO Fusion" / "data"))
os.chdir(INSTALL_DIR)

from uvicorn import Config, Server
from app.main import app


def open_browser(port: int) -> None:
    time.sleep(1.5)
    webbrowser.open(f"http://127.0.0.1:{port}")


def main() -> None:
    port = int(os.environ.get("CIO_PORT", "8000"))
    threading.Thread(target=open_browser, args=(port,), daemon=True).start()
    config = Config(app=app, host="127.0.0.1", port=port, log_level="info")
    Server(config).run()


if __name__ == "__main__":
    main()
