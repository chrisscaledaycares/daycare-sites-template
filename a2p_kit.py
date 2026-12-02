#!/usr/bin/env python3
"""
LOCKED A2P 10DLC wording: the single source of truth for every client.

Usage:
    python3 a2p_kit.py <slug>

1. Checks clients/<slug>/dist/ word for word against the locked opt-in form
   wording below, and exits non-zero on any mismatch.
2. Prints the A2P registration kit (Use Case, Sample Messages, How Contacts
   Opt In, Opt-In Message, Toll-Free Message Content) for that client from
   the locked text below.

Only these variables are ever substituted:
    {BUSINESS_NAME}        config business_name
    {LEGAL_ENTITY}         "<legal_name> dba <business_name>" if legal_name differs, else business_name
    {SITE_URL}             https://<domain>
    {CITY_SHORT}           config city_short, else city up to the first comma
    {SMS_FREQUENCY}        config sms_frequency           e.g. "up to 4 messages per month"
    {SMS_FREQUENCY_SHORT}  config sms_frequency_short, else derived  e.g. "Up to 4 msgs/month"
Square-bracket placeholders ([first_name], [rep_name], [website],
[privacy_policy_link], [terms_link]) are NEVER replaced.

Do not edit the locked text for a single client. If the wording changes,
change it here AND in template/*.html in the same commit, then rebuild
every client (python3 build.py --all) and run this script for each one.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).parent

# ---------------------------------------------------------------- LOCKED TEXT
# Opt-in form, rendered HTML exactly as it must appear in dist/index.html
FORM_LOCKED = [
    "Request Information",
    "Reach out to {BUSINESS_NAME} to learn more about our childcare services and the day-to-day approach we use for children in {CITY_SHORT}.",
    "Full Name *",
    "Email Address *",
    "Mobile Phone Number (Optional)",
    "I consent to receive <strong>non-marketing messages about general inquiry follow-ups, information requests, service-related updates</strong> from <strong>{LEGAL_ENTITY_HTML}</strong>. Message frequency varies, {SMS_FREQUENCY}. Message &amp; data rates may apply. Text HELP for assistance, reply STOP to opt out.",
    "I consent to receive <strong>promotional notifications about daycare updates, early learning activity ideas, seasonal childcare information</strong> from <strong>{LEGAL_ENTITY_HTML}</strong> at the phone number provided. Message frequency varies, {SMS_FREQUENCY}. Message &amp; data rates may apply. Text HELP for assistance, reply STOP to opt out.",
    '<a href="/privacy">Privacy Policy</a> &middot; <a href="/terms">Terms of Service</a>',
    ">Submit</button>",
]

# Message categories that must appear identically on /sms and /terms
CATEGORIES_LOCKED = {
    "sms.html": [
        "general inquiry follow-ups, information requests, service-related updates",
        "daycare updates, early learning activity ideas, seasonal childcare information",
    ],
    "terms.html": [
        "general inquiry follow-ups, information requests, service-related updates",
        "daycare updates, early learning activity ideas, seasonal childcare information",
    ],
}

USE_CASE = (
    "This campaign, operated by {LEGAL_ENTITY}, sends SMS messages to customers regarding general "
    "inquiry follow-ups, information requests, service-related updates. Customers may also opt in to "
    "promotional notifications, including daycare updates, early learning activity ideas, seasonal "
    "childcare information. Messages are only sent to users who provide explicit consent via an online "
    "form. {SMS_FREQUENCY_SHORT}. Msg & data rates may apply. Reply STOP to opt out."
)

SAMPLE_1 = (
    "Hi [first_name], it's {BUSINESS_NAME}! As a valued subscriber, we wanted to let you know about a "
    "limited-time offer just for you. Visit [website] to learn more. Reply STOP to opt out or HELP for "
    "assistance. Msg & data rates may apply."
)

SAMPLE_2 = (
    "Hi [first_name], this is [rep_name] from {BUSINESS_NAME}. Thank you for reaching out to us! We "
    "received your inquiry and a team member will be in touch within the next 24 hours. Reply STOP to "
    "opt out or HELP for assistance. Msg & data rates may apply."
)

HOW_OPT_IN = (
    "Users opt in by submitting their mobile phone number and actively selecting one or both unchecked "
    "consent checkboxes on the contact form at {SITE_URL} . Each checkbox clearly describes the category "
    "of messages the user will receive (non-promotional or promotional), as detailed in the Use Case "
    "above.\n\n"
    "Consent is optional and not required to use the service. After submitting the form and selecting "
    "consent, users receive a confirmation SMS message.\n\n"
    "Please refer to {SITE_URL} for the most up-to-date version of the business website and opt-in form."
)

OPT_IN_MESSAGE = (
    "You are now subscribed to receive SMS messages from {BUSINESS_NAME}. {SMS_FREQUENCY_SHORT}. "
    "Msg & data rates may apply. Reply STOP to unsubscribe, HELP for help. Privacy Policy: "
    "[privacy_policy_link] Terms: [terms_link]"
)
# ------------------------------------------------------------ END LOCKED TEXT


def variables(cfg):
    brand = cfg["business_name"]
    legal = (cfg.get("legal_name") or "").strip()
    legal_entity = f"{legal} dba {brand}" if legal and legal.lower() != brand.lower() else brand
    freq = cfg["sms_frequency"]
    short = cfg.get("sms_frequency_short")
    if not short:
        m = re.fullmatch(r"up to (\d+) messages per (month|week)", freq.strip(), re.I)
        if not m:
            sys.exit(f"✗ Can't derive sms_frequency_short from '{freq}'. Add it to config.json.")
        short = f"Up to {m.group(1)} msgs/{m.group(2).lower()}"
    return {
        "BUSINESS_NAME": brand,
        "LEGAL_ENTITY": legal_entity,
        "LEGAL_ENTITY_HTML": legal_entity,
        "SITE_URL": "https://" + cfg["domain"],
        "CITY_SHORT": cfg.get("city_short") or cfg["city"].split(",")[0].strip(),
        "SMS_FREQUENCY": freq,
        "SMS_FREQUENCY_SHORT": short,
    }


def fill(text, v):
    for k, val in v.items():
        text = text.replace("{" + k + "}", val)
    return text


def check(slug, v):
    dist = ROOT / "clients" / slug / "dist"
    errors = []
    pages = {f: (dist / f).read_text() for f in ("index.html", "sms.html", "terms.html", "privacy.html")}
    for f, txt in pages.items():
        if "{{" in txt:
            errors.append(f"{f}: unfilled template placeholder")
    idx = pages["index.html"]
    for line in FORM_LOCKED:
        if fill(line, v) not in idx:
            errors.append(f"index.html: missing locked text -> {fill(line, v)[:90]}…")
    for box in re.findall(r'<input type="checkbox"[^>]*>', idx):
        if "checked" in box or "required" in box:
            errors.append(f"index.html: checkbox must be unchecked and optional -> {box}")
    if len(re.findall(r'<input type="checkbox"', idx)) != 2:
        errors.append("index.html: expected exactly 2 consent checkboxes")
    for f, cats in CATEGORIES_LOCKED.items():
        for c in cats:
            if c not in pages[f]:
                errors.append(f"{f}: message categories don't match the form -> {c}")
    return errors


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    slug = sys.argv[1]
    cfg = json.loads((ROOT / "clients" / slug / "config.json").read_text())
    v = variables(cfg)

    errors = check(slug, v)
    if errors:
        print("✗ LOCKED WORDING CHECK FAILED. Do not deliver this site:")
        for e in errors:
            print("  -", e)
        sys.exit(1)
    print(f"✓ Locked wording check passed for {slug}\n")

    url = v["SITE_URL"]
    # EIN lives in clients/<slug>/private.json (gitignored: this repo is public). Never commit it.
    priv_path = ROOT / "clients" / slug / "private.json"
    ein = (json.loads(priv_path.read_text()).get("ein") or "").strip() if priv_path.exists() else ""
    print(f"""=== A2P 10DLC KIT: {v['BUSINESS_NAME']} ===
Legal business name: {cfg.get('legal_name') or '(not set: ASK before brand registration)'}
EIN: {ein or '(not set: ASK before brand registration)'}
Opt-In Type: Web Form
Use Case Categories: BOTH Marketing and Customer Support
Website / Opt-In Workflow URL: {url}
Privacy Policy URL: {url}/privacy
Terms of Service URL: {url}/terms
Business email: {cfg['email']}

--- Step 1: Use Case Description ---
{fill(USE_CASE, v)}

--- Step 2: Sample Message One (Promotional/Marketing) ---
{fill(SAMPLE_1, v)}

--- Step 2: Sample Message Two (Transactional/Informational) ---
{fill(SAMPLE_2, v)}

--- Step 4: How do Contacts Opt-in to Messages? ---
{fill(HOW_OPT_IN, v)}

--- Step 5: Opt-In Message (do NOT replace the brackets) ---
{fill(OPT_IN_MESSAGE, v)}

--- Toll-Free Message Content ---
1. {fill(SAMPLE_1, v)}

2. {fill(SAMPLE_2, v)}
""")
    if not cfg.get("ghl_webhook_url"):
        print("⚠ ghl_webhook_url is empty: the form sends nothing and no confirmation SMS goes out, so Step 4 is not yet true.")
    if not cfg.get("legal_name"):
        print("⚠ legal_name not set: confirm the IRS legal name for the EIN before brand registration.")
    if not ein:
        print("⚠ EIN not set: put {\"ein\": \"XX-XXXXXXX\"} in clients/<slug>/private.json (gitignored) before brand registration.")


if __name__ == "__main__":
    main()
