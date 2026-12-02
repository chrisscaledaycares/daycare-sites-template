# daycare-sites-template

A reusable template for daycare/childcare client websites (homepage, SMS program page,
terms of service, and privacy policy) with A2P 10DLC-compliant SMS opt-in language.

## How it works

- `template/` — the actual HTML/CSS, with `{{PLACEHOLDER}}` variables in place of
  anything client-specific (name, phone, address, colors, services).
- `clients/<client-name>/config.json` — the only thing that changes per client:
  roughly 15 fields (business name, contact info, domain, services, brand colors).
- `build.py` — stamps a client's config into the template and outputs finished
  static HTML to `clients/<client-name>/dist/`.

## Adding a new client

1. Create `clients/<new-client>/config.json` (copy `clients/mehr-daycare/config.json`
   as a starting point and edit the values).
2. Run:
   ```
   python3 build.py <new-client>
   ```
3. The finished site is in `clients/<new-client>/dist/` — push that folder's
   contents to its own repo (or deploy the folder directly) and point
   Cloudflare Pages / GitHub Pages at it. A `CNAME` file is generated
   automatically from `config.json`'s `domain` field.

## A2P wording is LOCKED

The opt-in form, use case description, sample messages, "how contacts opt in" text and
opt-in message live in `a2p_kit.py` (and the matching form HTML in `template/index.html`).
Only business name / legal entity, site URL, city and SMS frequency are substituted.

After every build, run:

```
python3 a2p_kit.py <slug>
```

It fails (exit 1) if the built site's wording differs from the locked text by even one
word, and otherwise prints the A2P registration text to copy. Never retype the kit by hand.
Never change the wording for one client. Change it in `a2p_kit.py` + `template/` together,
then `python3 build.py --all` and re-run the check for every client.

## Config fields

| Field | Example |
| --- | --- |
| `business_name` | `"Mehr Daycare"` |
| `legal_name` (optional) | `"Childcare Solutions, LLC"` — if it differs from `business_name`, consent text and legal pages render "<legal_name> dba <business_name>" |
| EIN | NOT in config.json (this repo is public). Put `{"ein": "XX-XXXXXXX"}` in `clients/<slug>/private.json`, which is gitignored; `a2p_kit.py` prints it in the kit. |
| `tagline` | `"Trusted daycare and childcare in North Vancouver"` |
| `city` | `"North Vancouver, BC"` |
| `phone_display` | `"+1 (604) 355-6790"` |
| `phone_href` | `"+16043556790"` |
| `email` | `"welcome@example.com"` |
| `address` | `"345 26th St W, North Vancouver, BC V7N 2G7"` |
| `domain` | `"clientname.daycaremedia.com"` |
| `accent_color` / `accent_color_dark` | `"#2f7a5c"` / `"#1f5e44"` |
| `effective_date` | `"October 12, 2025"` |
| `sms_frequency` | `"is up to 4 messages per month"` |
| `services` | list of `{"name": "...", "desc": "..."}` |
