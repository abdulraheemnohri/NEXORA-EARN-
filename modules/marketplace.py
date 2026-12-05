"""Local product releases, manual purchase records, license checks and downloads."""
import hashlib, json, re, secrets
from pathlib import Path
from core.database import connect, now

ROOT=Path(__file__).resolve().parents[1]
PRODUCTS=ROOT/"products"
RELEASES=ROOT/"releases"
CHANNEL_COSTS={"free","freemium","paid","unknown"}
PURCHASE_STATES={"pending","paid","refunded","cancelled"}

def _slug(value):
    raw=str(value or "")
    if "/" in raw or chr(92) in raw or raw in (".",".."): raise ValueError("Invalid product slug.")
    s=re.sub(r"[^a-z0-9]+","-",str(value or "").lower()).strip("-")
    if not s or len(s)>56: raise ValueError("Invalid product slug.")
    return s

def _text(value,field,limit,required=False):
    s=str(value or "").strip()
    if required and not s: raise ValueError(field+" is required.")
    if len(s)>limit: raise ValueError(field+" must be "+str(limit)+" characters or fewer.")
    return s

def _product(slug):
    slug=_slug(slug); folder=(PRODUCTS/slug).resolve()
    if folder.parent!=PRODUCTS.resolve() or not folder.is_dir(): raise FileNotFoundError("Product workspace not found.")
    manifest=folder/"product.json"
    if not manifest.is_file(): raise FileNotFoundError("Product manifest not found.")
    return slug,folder,json.loads(manifest.read_text(encoding="utf-8"))

def create_release(product_slug,version,notes="",approved=False):
    slug,folder,manifest=_product(product_slug)
    version=_text(version,"Version",40,True)
    if not re.fullmatch(r"[0-9A-Za-z][0-9A-Za-z.+_-]{0,39}",version): raise ValueError("Invalid version format.")
    notes=_text(notes,"Release notes",4000)
    RELEASES.mkdir(parents=True,exist_ok=True)
    package=RELEASES/(slug+"-"+version+".zip")
    if package.exists(): raise FileExistsError("This release package already exists.")
    import zipfile
    with zipfile.ZipFile(package,"w",zipfile.ZIP_DEFLATED) as target:
        for file in folder.rglob("*"):
            if file.is_file(): target.write(file,file.relative_to(folder.parent))
    status="approved" if bool(approved) else "draft"
    with connect() as db:
        cur=db.execute("INSERT INTO product_releases(product_slug,version,notes,package_path,status,created_at,approved_at) VALUES(?,?,?,?,?,?,?)",
            (slug,version,notes,str(package.relative_to(ROOT)),status,now(),now() if status=="approved" else None))
        rid=cur.lastrowid
        db.execute("INSERT INTO audit_log(event,detail,created_at) VALUES(?,?,?)",("marketplace.release_created",slug+" "+version+" ("+status+")",now()))
        row=db.execute("SELECT * FROM product_releases WHERE id=?",(rid,)).fetchone()
    return dict(row)

def approve_release(release_id):
    try: rid=int(release_id)
    except (TypeError,ValueError): raise ValueError("Release ID must be an integer.")
    with connect() as db:
        row=db.execute("SELECT * FROM product_releases WHERE id=?",(rid,)).fetchone()
        if not row: raise FileNotFoundError("Release not found.")
        db.execute("UPDATE product_releases SET status='approved',approved_at=? WHERE id=?",(now(),rid))
        db.execute("INSERT INTO audit_log(event,detail,created_at) VALUES(?,?,?)",("marketplace.release_approved",str(rid),now()))
        return dict(db.execute("SELECT * FROM product_releases WHERE id=?",(rid,)).fetchone())

def list_releases(product_slug=None):
    with connect() as db:
        if product_slug:
            slug=_slug(product_slug); rows=db.execute("SELECT * FROM product_releases WHERE product_slug=? ORDER BY id DESC",(slug,))
        else: rows=db.execute("SELECT * FROM product_releases ORDER BY id DESC")
        return [dict(r) for r in rows]

def create_purchase(product_slug,buyer_ref,order_ref,amount,currency="PKR",status="pending"):
    slug,_,manifest=_product(product_slug)
    buyer_ref=_text(buyer_ref,"Buyer reference",180,True)
    order_ref=_text(order_ref,"Order reference",180,True)
    try: amount=round(float(amount),2)
    except (TypeError,ValueError): raise ValueError("Amount must be numeric.")
    if amount<0 or amount>100000000: raise ValueError("Amount outside allowed range.")
    currency=str(currency or "PKR").upper()
    if not re.fullmatch(r"[A-Z]{3}",currency): raise ValueError("Currency must be a 3-letter code.")
    status=str(status or "pending").lower()
    if status not in PURCHASE_STATES: raise ValueError("Unsupported purchase status.")
    with connect() as db:
        try:
            cur=db.execute("INSERT INTO product_purchases(product_slug,buyer_ref,order_ref,amount,currency,status,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?)",
                (slug,buyer_ref,order_ref,amount,currency,status,now(),now()))
        except Exception as exc:
            if "UNIQUE constraint failed" in str(exc): raise ValueError("Order reference already exists.")
            raise
        pid=cur.lastrowid
        if status=="paid":
            db.execute("INSERT INTO transactions(kind,amount,currency,reference,notes,occurred_at) VALUES('sale',?,?,?,?,?)",
                (amount,currency,"nexora:"+order_ref,"Manually recorded product purchase: "+slug,now()))
        db.execute("INSERT INTO audit_log(event,detail,created_at) VALUES(?,?,?)",("marketplace.purchase_recorded",order_ref+" "+status,now()))
        return dict(db.execute("SELECT * FROM product_purchases WHERE id=?",(pid,)).fetchone())

def list_purchases():
    with connect() as db:return [dict(r) for r in db.execute("SELECT * FROM product_purchases ORDER BY id DESC")]

def issue_license(product_slug,purchase_id=None,expires_at=""):
    slug,_,_= _product(product_slug)
    expiry=_text(expires_at,"Expiry",40)
    if expiry and not re.fullmatch(r"\d{4}-\d{2}-\d{2}",expiry): raise ValueError("Expiry must use YYYY-MM-DD.")
    if purchase_id not in (None,""):
        try: pid=int(purchase_id)
        except (TypeError,ValueError): raise ValueError("Purchase ID must be an integer.")
        with connect() as db:
            row=db.execute("SELECT * FROM product_purchases WHERE id=? AND product_slug=?",(pid,slug)).fetchone()
            if not row or row["status"]!="paid": raise ValueError("A matching paid purchase is required.")
    key="NEX-"+secrets.token_urlsafe(24)
    digest=hashlib.sha256(key.encode("utf-8")).hexdigest()
    with connect() as db:
        cur=db.execute("INSERT INTO product_licenses(product_slug,purchase_id,key_hash,status,expires_at,created_at) VALUES(?,?,?,'active',?,?)",
            (slug,int(purchase_id) if purchase_id not in (None,"") else None,digest,expiry,now()))
        lid=cur.lastrowid
        db.execute("INSERT INTO audit_log(event,detail,created_at) VALUES(?,?,?)",("marketplace.license_issued",slug+" license #"+str(lid),now()))
    return {"id":lid,"product_slug":slug,"license_key":key,"status":"active","expires_at":expiry}

def verify_license(product_slug,license_key):
    slug=_slug(product_slug)
    key=_text(license_key,"License key",200,True)
    digest=hashlib.sha256(key.encode("utf-8")).hexdigest()
    with connect() as db:
        row=db.execute("SELECT id,status,expires_at FROM product_licenses WHERE product_slug=? AND key_hash=?",(slug,digest)).fetchone()
    if not row:return {"valid":False,"reason":"License not found."}
    expired=bool(row["expires_at"] and row["expires_at"]<now()[:10])
    return {"valid":row["status"]=="active" and not expired,"status":row["status"],"expired":expired,"license_id":row["id"]}

def set_license_status(license_id,status):
    status=str(status or "").lower()
    if status not in {"active","revoked"}: raise ValueError("License status must be active or revoked.")
    try: lid=int(license_id)
    except (TypeError,ValueError): raise ValueError("License ID must be numeric.")
    with connect() as db:
        if not db.execute("SELECT id FROM product_licenses WHERE id=?",(lid,)).fetchone(): raise FileNotFoundError("License not found.")
        db.execute("UPDATE product_licenses SET status=? WHERE id=?",(status,lid))
        db.execute("INSERT INTO audit_log(event,detail,created_at) VALUES(?,?,?)",("marketplace.license_status",str(lid)+" "+status,now()))
        row=db.execute("SELECT id,product_slug,purchase_id,status,expires_at,created_at FROM product_licenses WHERE id=?",(lid,)).fetchone()
        return dict(row)

def list_licenses():
    with connect() as db:return [dict(r) for r in db.execute("SELECT id,product_slug,purchase_id,status,expires_at,created_at FROM product_licenses ORDER BY id DESC")]

def prepare_download(product_slug,release_id=None):
    slug,_,_=_product(product_slug)
    with connect() as db:
        if release_id not in (None,""):
            try: rid=int(release_id)
            except (TypeError,ValueError): raise ValueError("Release ID must be numeric.")
            row=db.execute("SELECT * FROM product_releases WHERE id=? AND product_slug=? AND status='approved'",(rid,slug)).fetchone()
        else:
            row=db.execute("SELECT * FROM product_releases WHERE product_slug=? AND status='approved' ORDER BY id DESC LIMIT 1",(slug,)).fetchone()
        if row:
            path=(ROOT/row["package_path"]).resolve()
            version=row["version"]
        else:
            raise FileNotFoundError("No approved release is available for download.")
        if path.parent!=RELEASES.resolve() or not path.is_file(): raise FileNotFoundError("Release package is missing.")
        db.execute("INSERT INTO product_downloads(product_slug,release_id,downloaded_at) VALUES(?,?,?)",(slug,row["id"],now()))
    return {"path":path,"filename":path.name,"version":version}

def download_stats():
    with connect() as db:
        return [dict(r) for r in db.execute("SELECT product_slug,COUNT(*) AS downloads,MAX(downloaded_at) AS last_download FROM product_downloads GROUP BY product_slug ORDER BY downloads DESC")]

def add_market_channel(name,url,cost="unknown",notes=""):
    name=_text(name,"Channel name",120,True);url=_text(url,"URL",500,True)
    if not re.match(r"^https://",url,re.I):raise ValueError("Channel URL must use HTTPS.")
    cost=str(cost or "unknown").lower()
    if cost not in CHANNEL_COSTS:raise ValueError("Invalid channel cost.")
    notes=_text(notes,"Notes",1000)
    with connect() as db:
        cur=db.execute("INSERT INTO marketplace_channels(name,url,cost,notes,created_at) VALUES(?,?,?,?,?)",(name,url,cost,notes,now()))
        db.execute("INSERT INTO audit_log(event,detail,created_at) VALUES(?,?,?)",("marketplace.channel_added",name,now()))
        return dict(db.execute("SELECT * FROM marketplace_channels WHERE id=?",(cur.lastrowid,)).fetchone())

def list_market_channels():
    with connect() as db:return [dict(r) for r in db.execute("SELECT * FROM marketplace_channels ORDER BY id DESC")]
