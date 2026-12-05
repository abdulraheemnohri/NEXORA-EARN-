from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse
import json
from core.database import initialize, summary, recent_activity

ROOT = Path(__file__).parent
HOST, PORT = "127.0.0.1", 8765

class Handler(BaseHTTPRequestHandler):
    def _send(self, status, body, content_type="text/html; charset=utf-8"):
        data = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/summary":
            payload = {"summary": summary(), "activity": recent_activity()}
            return self._send(200, json.dumps(payload), "application/json; charset=utf-8")
        if path in ("/", "/index.html"):
            return self._send(200, (ROOT / "dashboard" / "index.html").read_text(encoding="utf-8"))
        return self._send(404, "Not found")

    def log_message(self, fmt, *args):
        print("[HTTP]", fmt % args)

if __name__ == "__main__":
    initialize()
    print(f"NEXORA EARN running locally: http://{HOST}:{PORT}")
    print("Press Ctrl+C to stop. Local-only server; do not expose this port to the internet.")
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
