from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse
import json
from core.database import initialize, summary, recent_activity, record_product, record_event
from modules.product_factory import create_product, list_products, package_product
from modules.storefront import create_listing, list_listings, approve_listing, import_orders_csv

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

    def _json(self, status, payload):
        return self._send(status, json.dumps(payload), "application/json; charset=utf-8")

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/summary":
            return self._json(200, {"summary": summary(), "activity": recent_activity()})
        if path == "/api/products":
            return self._json(200, {"products": list_products()})
        if path == "/api/storefront/listings":
            return self._json(200, {"listings": list_listings()})
        if path in ("/", "/index.html"):
            return self._send(200, (ROOT / "dashboard" / "index.html").read_text(encoding="utf-8"))
        return self._send(404, "Not found")

    def do_POST(self):
        path = urlparse(self.path).path
        if path not in ("/api/products", "/api/products/package", "/api/storefront/listings", "/api/storefront/approve", "/api/storefront/import-orders"):
            return self._send(404, "Not found")
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length < 2 or length > 1_100_000:
                return self._json(400, {"error": "Request body must be between 2 bytes and 1.1 MB."})
            body = json.loads(self.rfile.read(length).decode("utf-8"))
            if not isinstance(body, dict):
                return self._json(400, {"error": "JSON object required."})
            if path == "/api/products":
                manifest = create_product(body.get("name", ""), body.get("category", "utility"), body.get("description", ""))
                record_product(manifest)
                return self._json(201, {"product": manifest})
            if path == "/api/storefront/listings":
                listing = create_listing(body.get("product_slug", ""), body.get("platform", "manual"),
                                          body.get("price", 0), body.get("currency", "USD"),
                                          body.get("title", ""), body.get("description", ""))
                return self._json(201, {"listing": listing})
            if path == "/api/storefront/approve":
                listing = approve_listing(int(body.get("id", 0)))
                return self._json(200, {"listing": listing, "external_publish": False})
            if path == "/api/storefront/import-orders":
                result = import_orders_csv(body.get("csv", ""), body.get("platform", "manual"))
                return self._json(200, result)
            relative = package_product(body.get("slug", ""))
            record_event("product.packaged", relative)
            return self._json(200, {"package": relative, "status": "draft"})
        except FileExistsError as exc:
            return self._json(409, {"error": str(exc)})
        except FileNotFoundError as exc:
            return self._json(404, {"error": str(exc)})
        except (ValueError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            return self._json(400, {"error": str(exc)})
        except Exception:
            return self._json(500, {"error": "Unexpected local error. Check logs."})

    def log_message(self, fmt, *args):
        print("[HTTP]", fmt % args)

if __name__ == "__main__":
    initialize()
    print(f"NEXORA EARN running locally: http://{HOST}:{PORT}")
    print("Press Ctrl+C to stop. Local-only server; do not expose this port to the internet.")
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
