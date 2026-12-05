"""Local digital-product workspace generator. No code is executed by this module."""
from pathlib import Path
from datetime import datetime, timezone
from zipfile import ZipFile, ZIP_DEFLATED
import json, re

ROOT = Path(__file__).resolve().parents[1]
PRODUCTS = ROOT / "products"
CATEGORIES = {"utility", "template", "script", "developer_tool", "android_app", "desktop_app", "website", "automation"}
def slugify(value):
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    if not slug or len(slug) > 56:
        raise ValueError("Product name must contain 1–56 letters or numbers.")
    return slug

def create_product(name, category="utility", description=""):
    name = str(name).strip()
    description = str(description).strip()
    if category not in CATEGORIES:
        raise ValueError("Unsupported category.")
    if not name or len(name) > 80:
        raise ValueError("Name is required and must be 80 characters or fewer.")
    if len(description) > 1200:
        raise ValueError("Description must be 1200 characters or fewer.")
    slug = slugify(name)
    PRODUCTS.mkdir(parents=True, exist_ok=True)
    target = PRODUCTS / slug
    if target.exists():
        raise FileExistsError("A product with this name already exists.")
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    target.mkdir()
    try:
        (target / "docs").mkdir()
        (target / "tests").mkdir()
        manifest = {"name": name, "slug": slug, "category": category, "description": description,
                    "status": "draft", "created_at": now, "release": "0.1.0"}
        (target / "product.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        (target / "README.md").write_text(
            f"# {name}\n\n{description or 'Describe what this product does.'}\n\n"
            "## Installation\nAdd installation instructions here.\n\n"
            "## Usage\nAdd usage examples here.\n\n"
            "## Support\nAdd a support contact or issue tracker.\n", encoding="utf-8")
        (target / "docs" / "PRODUCT-BRIEF.md").write_text(
            f"# Product brief: {name}\n\n- Category: {category}\n- Status: Draft\n"
            f"- Created: {now}\n\n## Problem\nDescribe the customer problem.\n\n"
            "## Target customer\nDescribe the intended user.\n\n## Value proposition\n"
            "Explain why this product is useful.\n\n## Pricing hypothesis\nResearch comparable products before setting a price.\n",
            encoding="utf-8")
        (target / "tests" / "QA-CHECKLIST.md").write_text(
            "# Release QA checklist\n\n"
            "- [ ] Requirements and intended customer are documented\n"
            "- [ ] Install and uninstall tested on a clean environment\n"
            "- [ ] Main workflows tested\n"
            "- [ ] Error handling and invalid inputs tested\n"
            "- [ ] No secrets, passwords, tokens or personal data committed\n"
            "- [ ] Third-party licenses reviewed\n"
            "- [ ] Accessibility and responsive layout checked where applicable\n"
            "- [ ] Screenshots and documentation reviewed\n"
            "- [ ] Security review completed\n"
            "- [ ] Human approval recorded before public release\n", encoding="utf-8")
        return manifest
    except Exception:
        import shutil
        shutil.rmtree(target, ignore_errors=True)
        raise

def list_products():
    if not PRODUCTS.exists(): return []
    result = []
    for file in PRODUCTS.glob("*/product.json"):
        try: result.append(json.loads(file.read_text(encoding="utf-8")))
        except (OSError, json.JSONDecodeError): continue
    return sorted(result, key=lambda x: x.get("created_at", ""), reverse=True)

def package_product(slug):
    slug = slugify(slug)
    folder = PRODUCTS / slug
    if not folder.is_dir() or folder.parent != PRODUCTS:
        raise FileNotFoundError("Product workspace not found.")
    output_dir = ROOT / "releases"
    output_dir.mkdir(exist_ok=True)
    archive = output_dir / f"{slug}-draft.zip"
    with ZipFile(archive, "w", ZIP_DEFLATED) as zf:
        for file in folder.rglob("*"):
            if file.is_file():
                zf.write(file, file.relative_to(folder.parent))
    return str(archive.relative_to(ROOT))
