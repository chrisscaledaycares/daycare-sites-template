#!/usr/bin/env python3
"""
Build a client's static site from template/ + clients/<name>/config.json.

Usage:
    python3 build.py mehr-daycare
    python3 build.py --all

Output goes to clients/<name>/dist/ as plain static HTML/CSS,
ready to push to its own repo or serve as a Cloudflare Pages project.
"""
import json
import sys
import shutil
from pathlib import Path
from datetime import date

ROOT = Path(__file__).parent
TEMPLATE = ROOT / "template"
CLIENTS = ROOT / "clients"

PAGES = ["index.html", "sms.html", "terms.html", "privacy.html"]


def render_services_html(services):
    cards = []
    for s in services:
        cards.append(
            f'      <div class="card">\n'
            f'        <h3>{s["name"]}</h3>\n'
            f'        <p>{s["desc"]}</p>\n'
            f'      </div>'
        )
    return "\n".join(cards)


def format_date(iso_str):
    y, m, d = (int(p) for p in iso_str.split("-"))
    return date(y, m, d).strftime("%B %-d, %Y") if hasattr(date(y, m, d), "strftime") else iso_str


def legal_entity(cfg):
    """Name used in consent text and legal pages.

    If the client's legal name differs from its brand (DBA), render
    "<legal_name> dba <business_name>"; otherwise just the brand name.
    """
    legal = (cfg.get("legal_name") or "").strip()
    brand = cfg["business_name"]
    if legal and legal.lower() != brand.lower():
        return f"{legal} dba {brand}"
    return brand


def build_client(name):
    client_dir = CLIENTS / name
    config_path = client_dir / "config.json"
    if not config_path.exists():
        print(f"✗ No config.json found for client '{name}' at {config_path}")
        sys.exit(1)

    cfg = json.loads(config_path.read_text())

    replacements = {
        "{{BUSINESS_NAME}}": cfg["business_name"],
        "{{LEGAL_ENTITY}}": legal_entity(cfg),
        "{{TAGLINE}}": cfg["tagline"],
        "{{CITY}}": cfg["city"],
        "{{CITY_SHORT}}": cfg.get("city_short") or cfg["city"].split(",")[0].strip(),
        "{{PHONE_DISPLAY}}": cfg["phone_display"],
        "{{PHONE_HREF}}": cfg["phone_href"],
        "{{EMAIL}}": cfg["email"],
        "{{ADDRESS}}": cfg["address"],
        "{{DOMAIN}}": cfg["domain"],
        "{{ACCENT_COLOR}}": cfg.get("accent_color", "#2f7a5c"),
        "{{ACCENT_COLOR_DARK}}": cfg.get("accent_color_dark", "#1f5e44"),
        "{{SMS_FREQUENCY}}": cfg.get("sms_frequency", "varies"),
        "{{EFFECTIVE_DATE_DISPLAY}}": cfg.get("effective_date", str(date.today())),
        "{{YEAR}}": str(date.today().year),
        "{{SERVICES_HTML}}": render_services_html(cfg.get("services", [])),
        "{{GHL_WEBHOOK_URL}}": cfg.get("ghl_webhook_url", ""),
        "{{GOVERNING_LAW}}": cfg.get("governing_law", f"the jurisdiction in which {cfg['business_name']} operates"),
    }

    dist = client_dir / "dist"
    if dist.exists():
        shutil.rmtree(dist)
    dist.mkdir(parents=True)

    for page in PAGES:
        text = (TEMPLATE / page).read_text()
        for k, v in replacements.items():
            text = text.replace(k, v)
        (dist / page).write_text(text)

    css = (TEMPLATE / "styles.css").read_text()
    for k in ("{{ACCENT_COLOR}}", "{{ACCENT_COLOR_DARK}}"):
        css = css.replace(k, replacements[k])
    (dist / "styles.css").write_text(css)

    # CNAME file for Cloudflare Pages / GitHub Pages custom domain
    (dist / "CNAME").write_text(cfg["domain"] + "\n")

    print(f"✓ Built {name} -> {dist}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    if sys.argv[1] == "--all":
        for d in sorted(CLIENTS.iterdir()):
            if (d / "config.json").exists():
                build_client(d.name)
    else:
        build_client(sys.argv[1])
