"""Local storefront listing drafts and safe order import helpers.

This module prepares listings; it never publishes to an external marketplace.
"""
import csv
import io
import json
import re
from datetime import datetime, timezone

from core.database import connect, now, record_event

def _slug(value):
    return re.sub(r"[^a-z0-9-]+", "-", value.lower()).strip("-")[:64]

def create_listing(product_slug, platform, price, currency="USD", title="", description=""):
    product_slug = _slug(str(product_slug))
    platform = str(platform).strip().lower()
    currency = str(currency).strip().upper()
    if not product_slug:
        raise ValueError("A valid product slug is required.")
    if not re.fullmatch(r"[a-z0-9_-]{2,40}", platform):
        raise ValueError("Platform must be a short identifier such as gumroad, github, or manual.")
    try:
        price = round(float(price), 2)
    except (TypeError, ValueError):
        raise ValueError("Price must be a number.")
    if price < 0 or price > 100000000:
        raise ValueError("Price is outside the allowed range.")
    if not re.fullmatch(r"[A-Z]{3}", currency):
        raise ValueError("Currency must be a 3-letter code.")
    with connect() as db:
        product = db.execute("SELECT name,description FROM products WHERE lower(replace(name,' ','-'))=? OR id=(SELECT id FROM products WHERE id=?)",
                             (product_slug, -1)).fetchone()
        # Product workspace manifest is authoritative for slug; verify it in the local workspace.
        from pathlib import Path
        manifest_path = Path(__file__).resolve().parents[1] / "products" / product_slug / "product.json"
        if not manifest_path.exists():
            raise FileNotFoundError("Product workspace not found.")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        final_title = (title or manifest.get("name", "")).strip()[:120]
        final_description = (description or manifest.get("description", "")).strip()[:4000]
        if not final_title:
            raise ValueError("Listing title is required.")
        cur = db.execute("""INSERT INTO storefront_listings
            (product_slug,platform,title,description,price,currency,status,created_at)
            VALUES(?,?,?,?,?,?,?,?)""",
            (product_slug, platform, final_title, final_description, price, currency, "draft", now()))
        listing_id = cur.lastrowid
        db.execute("INSERT INTO audit_log(event,detail,created_at) VALUES(?,?,?)",
                   ("storefront.listing_created", f"{platform}:{product_slug}", now()))
        return get_listing(listing_id)

def get_listing(listing_id):
    with connect() as db:
        row = db.execute("SELECT * FROM storefront_listings WHERE id=?", (listing_id,)).fetchone()
        return dict(row) if row else None

def list_listings():
    with connect() as db:
        return [dict(r) for r in db.execute("SELECT * FROM storefront_listings ORDER BY id DESC").fetchall()]

def approve_listing(listing_id):
    with connect() as db:
        row = db.execute("SELECT * FROM storefront_listings WHERE id=?", (listing_id,)).fetchone()
        if not row:
            raise FileNotFoundError("Listing not found.")
        db.execute("UPDATE storefront_listings SET status='approved',approved_at=? WHERE id=?",
                   (now(), listing_id))
        db.execute("INSERT INTO audit_log(event,detail,created_at) VALUES(?,?,?)",
                   ("storefront.listing_approved", f"Listing #{listing_id}; external publishing still not performed", now()))
    return get_listing(listing_id)

def import_orders_csv(csv_text, platform):
    if not isinstance(csv_text, str) or len(csv_text.encode("utf-8")) > 1_000_000:
        raise ValueError("CSV must be text no larger than 1 MB.")
    platform = str(platform).strip().lower()
    if not re.fullmatch(r"[a-z0-9_-]{2,40}", platform):
        raise ValueError("Invalid platform identifier.")
    reader = csv.DictReader(io.StringIO(csv_text))
    required = {"order_id", "amount"}
    if not reader.fieldnames or not required.issubset({x.strip().lower() for x in reader.fieldnames}):
        raise ValueError("CSV requires order_id and amount columns.")
    # Normalize header names before processing.
    rows = []
    for raw in reader:
        item = {str(k).strip().lower(): (v or "").strip() for k, v in raw.items() if k}
        order_id = item.get("order_id", "")
        if not order_id or len(order_id) > 160:
            raise ValueError("Every row needs an order_id (max 160 characters).")
        status = item.get("status", "paid").lower() or "paid"
        if status not in ("paid", "completed", "succeeded", "refunded", "pending", "failed"):
            raise ValueError(f"Unsupported order status: {status}")
        try:
            amount = round(float(item.get("amount", "")), 2)
        except ValueError:
            raise ValueError(f"Invalid amount for order {order_id}.")
        if amount < 0 or amount > 100000000:
            raise ValueError(f"Amount out of range for order {order_id}.")
        currency = (item.get("currency") or "USD").upper()
        if not re.fullmatch(r"[A-Z]{3}", currency):
            raise ValueError(f"Invalid currency for order {order_id}.")
        rows.append((order_id, amount, currency, status, item.get("occurred_at") or now()))
    inserted = 0
    skipped = 0
    with connect() as db:
        for order_id, amount, currency, status, occurred_at in rows:
            try:
                db.execute("""INSERT INTO imported_orders(platform,external_id,amount,currency,status,occurred_at,imported_at)
                              VALUES(?,?,?,?,?,?,?)""",
                           (platform, order_id, amount, currency, status, occurred_at, now()))
            except Exception as exc:
                if "UNIQUE constraint failed" in str(exc):
                    skipped += 1
                    continue
                raise
            if status in ("paid", "completed", "succeeded"):
                db.execute("""INSERT INTO transactions(kind,amount,currency,reference,notes,occurred_at)
                              VALUES('sale',?,?,?,?,?)""",
                           (amount, currency, f"{platform}:{order_id}", "Imported order", occurred_at))
            elif status == "refunded":
                db.execute("""INSERT INTO transactions(kind,amount,currency,reference,notes,occurred_at)
                              VALUES('refund',?,?,?,?,?)""",
                           (amount, currency, f"{platform}:{order_id}:refund", "Imported refund", occurred_at))
            inserted += 1
        db.execute("INSERT INTO audit_log(event,detail,created_at) VALUES(?,?,?)",
                   ("orders.imported", f"{platform}: imported={inserted}, duplicates={skipped}", now()))
    return {"imported": inserted, "duplicates_skipped": skipped, "rows_seen": len(rows)}
