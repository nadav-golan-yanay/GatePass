from pathlib import Path
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
import os, subprocess, sys, webbrowser
root = Path(__file__).resolve().parent / "app"
url = "http://127.0.0.1:8794/"
server = ThreadingHTTPServer(("127.0.0.1", 8794), partial(SimpleHTTPRequestHandler, directory=str(root)))
print("Custom Betaflight OSD editor: " + url, flush=True)
print("Keep this window open. Close the app tab, then press Ctrl+C to stop.", flush=True)
if "--no-browser" not in sys.argv:
    browsers = [Path(os.environ.get("PROGRAMFILES", "")) / "Google/Chrome/Application/chrome.exe",
                Path(os.environ.get("PROGRAMFILES(X86)", "")) / "Microsoft/Edge/Application/msedge.exe"]
    browser = next((p for p in browsers if p.is_file()), None)
    if browser: subprocess.Popen([str(browser), url])
    else:
        print("Use Chrome or Edge for USB serial access.", flush=True)
        webbrowser.open(url)
try: server.serve_forever()
except KeyboardInterrupt: pass
finally: server.server_close()
