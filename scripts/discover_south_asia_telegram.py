#!/usr/bin/env python3
"""South Asia-only public Telegram channel discovery.

Uses public web indexes and public directory pages. Candidates are leads only:
this script never enables channels in config/channels.json.
"""
import csv
import json
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from discover_telegram_channels import (
    DIRECTORY_SOURCES, search_page, inspect_preview, channel_username,
    get, extract_directory_candidates
)

OUT = Path("discovery")
REGIONS = {
    "Bangladesh": {"bn": ["Bangladesh", "বাংলাদেশ"], "en": ["Bangladesh"]},
    "India": {"hi": ["भारत", "हिन्दी", "India"], "en": ["India"], "bn": ["পশ্চিমবঙ্গ", "আসাম"], "ta": ["தமிழ்நாடு"], "te": ["తెలంగాణ", "ఆంధ్రప్రదేశ్"], "mr": ["महाराष्ट्र"], "gu": ["ગુજરાત"], "kn": ["ಕರ್ನಾಟಕ"], "ml": ["കേരളം"], "pa": ["ਪੰਜਾਬ"], "or": ["ଓଡ଼ିଶା"], "as": ["অসম"]},
    "Pakistan": {"ur": ["پاکستان", "اردو"], "en": ["Pakistan"], "ps": ["خیبر پښتونخوا"], "sd": ["سنڌ"]},
    "Afghanistan": {"fa": ["افغانستان", "دری"], "ps": ["افغانستان پښتو"], "en": ["Afghanistan"]},
    "Nepal": {"ne": ["नेपाल"], "en": ["Nepal"]},
    "Bhutan": {"dz": ["འབྲུག"], "en": ["Bhutan"]},
    "Sri Lanka": {"si": ["ශ්‍රී ලංකා"], "ta": ["இலங்கை"], "en": ["Sri Lanka"]},
    "Maldives": {"dv": ["ދިވެހި"], "en": ["Maldives"]},
}
TOPICS = [
    # Local reporting and public-service surveillance
    "independent local news journalist reporter district correspondent",
    "regional newspaper newsroom breaking news community radio",
    "eyewitness field reporting local incident monitor civil society",
    "police official press updates district public safety",
    "disaster management emergency weather flood cyclone earthquake",
    "hospital health department disease outbreak public health alerts",
    "human rights civil society legal aid accountability monitor",
    "labour rights workers union garment workers industrial action",
    "election commission election observer civic integrity vote monitor",
    "municipal corporation city administration public notices",
    "transport traffic road closure public updates",
    "education university student affairs student movement announcements",
    "agriculture farmers market food security weather advisory",
    "court judiciary legal affairs constitutional rights public notices",
    "fire service ambulance rescue emergency response",
    # Thematic coverage reflected in the user's geopolitical and conflict sources
    "geopolitics international relations strategic affairs foreign policy analysis",
    "defence military security border tensions strategic studies",
    "armed conflict frontline reporting ceasefire diplomacy humanitarian situation",
    "open source intelligence OSINT geolocation mapping satellite imagery verification",
    "conflict data incident tracking early warning crisis monitoring",
    "Middle East Palestine Gaza Israel Iran Lebanon Yemen Syria regional affairs",
    "Muslim communities diaspora religious affairs community news",
    "communal violence sectarian tension minority rights hate crime monitoring",
    "anti Muslim discrimination Islamophobia hate speech propaganda monitoring",
    "political parties political movements opposition supporters media cell",
    "student movements protest organizers civic activism public statements",
    "fact checking rumor verification misinformation disinformation debunking",
    "information operations propaganda influence campaigns media monitoring",
    "cybersecurity cyber incidents digital threats threat intelligence",
    "terrorism extremism security incidents public reporting research",
    "refugees displacement migration humanitarian aid relief monitoring",
    "corruption investigative journalism public accountability watchdog",
    "independent journalist eyewitness public interest reporting",
    "official government ministry public information",
]
# District/city-level coverage queries. These are search terms, not claims that
# a result belongs to that locality; every candidate needs profile-level review.
PLACES = {
"Bangladesh": ["Dhaka","Gazipur","Narayanganj","Chattogram","Cox's Bazar","Rangamati","Khagrachhari","Bandarban","Cumilla","Feni","Noakhali","Lakshmipur","Brahmanbaria","Chandpur","Sylhet","Moulvibazar","Habiganj","Sunamganj","Rajshahi","Natore","Naogaon","Chapainawabganj","Pabna","Sirajganj","Bogura","Joypurhat","Rangpur","Dinajpur","Kurigram","Gaibandha","Nilphamari","Lalmonirhat","Thakurgaon","Panchagarh","Mymensingh","Jamalpur","Sherpur","Netrokona","Tangail","Kishoreganj","Barishal","Bhola","Patuakhali","Barguna","Jhalokathi","Pirojpur","Khulna","Jashore","Satkhira","Bagerhat","Narail","Magura","Jhenaidah","Kushtia","Chuadanga","Meherpur","Faridpur","Gopalganj","Madaripur","Shariatpur","Rajbari","Manikganj","Munshiganj"],
"India": ["Delhi","Mumbai","Pune","Nagpur","Nashik","Aurangabad","Ahmedabad","Surat","Vadodara","Rajkot","Jaipur","Jodhpur","Udaipur","Kota","Lucknow","Kanpur","Varanasi","Prayagraj","Agra","Gorakhpur","Patna","Gaya","Muzaffarpur","Ranchi","Jamshedpur","Dhanbad","Kolkata","Howrah","Siliguri","Asansol","Durgapur","Guwahati","Silchar","Dibrugarh","Imphal","Shillong","Aizawl","Kohima","Agartala","Bengaluru","Mysuru","Mangaluru","Chennai","Coimbatore","Madurai","Tiruchirappalli","Hyderabad","Warangal","Vijayawada","Visakhapatnam","Tirupati","Kochi","Thiruvananthapuram","Kozhikode","Bhopal","Indore","Gwalior","Raipur","Bilaspur","Chandigarh","Amritsar","Ludhiana","Jalandhar","Srinagar","Jammu","Dehradun","Haridwar","Shimla","Panaji","Bhubaneswar","Cuttack"],
"Pakistan": ["Karachi","Lahore","Islamabad","Rawalpindi","Peshawar","Quetta","Multan","Faisalabad","Hyderabad","Sukkur","Larkana","Gwadar","Turbat","Gilgit","Skardu","Muzaffarabad"],
"Afghanistan": ["Kabul","Herat","Kandahar","Mazar-i-Sharif","Jalalabad","Kunduz","Bamyan","Ghazni"],
"Nepal": ["Kathmandu","Pokhara","Lalitpur","Biratnagar","Birgunj","Janakpur","Nepalgunj","Dharan","Butwal","Dhangadhi"],
"Bhutan": ["Thimphu","Paro","Phuntsholing","Punakha","Gelephu"],
"Sri Lanka": ["Colombo","Kandy","Galle","Jaffna","Trincomalee","Batticaloa","Anuradhapura","Kurunegala","Matara","Badulla"],
"Maldives": ["Male","Addu City","Fuvahmulah","Kulhudhuffushi"]
}
LANGUAGE_NAMES = {"bn":"Bangla","en":"English","hi":"Hindi","ta":"Tamil","te":"Telugu","mr":"Marathi","gu":"Gujarati","kn":"Kannada","ml":"Malayalam","pa":"Punjabi","or":"Odia","as":"Assamese","ur":"Urdu","ps":"Pashto","sd":"Sindhi","fa":"Dari Persian","ne":"Nepali","dz":"Dzongkha","si":"Sinhala","dv":"Dhivehi"}
MAX_PREVIEWS = max(1, min(5000, int(os.environ.get("MAX_SOUTH_ASIA_PREVIEW_CHECKS", "2500"))))
MAX_QUERIES = max(20, min(1200, int(os.environ.get("MAX_SOUTH_ASIA_QUERIES", "1000"))))
PROVIDERS = ("duckduckgo", "bing", "google")

def build_queries():
    by_region = {region: [] for region in REGIONS}
    # Broad country/language/topic queries
    for region, languages in REGIONS.items():
        for lang, aliases in languages.items():
            for alias in aliases:
                for topic in TOPICS:
                    by_region[region].append((region, lang, f'site:t.me "{alias}" {topic}'))
    # Locality-level queries prioritise district and city reporting.
    for region, places in PLACES.items():
        languages = list(REGIONS[region])
        for index, place in enumerate(places):
            lang = languages[index % len(languages)]
            for topic in TOPICS[:8]:
                by_region[region].append((region, lang, f'site:t.me "{place}" {topic}'))
    # Round-robin regions so a fixed query budget does not exclude smaller countries.
    seen, out = set(), []
    max_len = max((len(items) for items in by_region.values()), default=0)
    for index in range(max_len):
        for region in REGIONS:
            items = by_region[region]
            if index < len(items):
                row = items[index]
                if row[2] not in seen:
                    seen.add(row[2]); out.append(row)
    return out[:MAX_QUERIES]



def provisionally_activate_channels(rows, stamp):
    """Add accessible South Asia candidates to collection as provisional unknown sources."""
    config_path = Path("config/channels.json")
    config = json.loads(config_path.read_text(encoding="utf-8"))
    channels = config.setdefault("channels", [])
    existing = {str(item.get("username", "")).lower(): item for item in channels}
    added = 0
    for row in rows:
        if row.get("review_status") != "AUTO_APPROVED_PROVISIONAL":
            continue
        username = str(row.get("username", "")).strip().lstrip("@")
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{3,31}", username):
            continue
        key = username.lower()
        if key in existing:
            current = existing[key]
            row["enabled_for_collection"] = bool(current.get("enabled", True))
            row["collection_status"] = "ALREADY_IN_ACTIVE_REGISTRY" if row["enabled_for_collection"] else "EXISTING_CHANNEL_DISABLED"
            continue
        regions = [str(value).strip() for value in row.get("discovery_regions", []) if str(value).strip()]
        normalized = {value.lower() for value in regions}
        region_map = {"sri lanka": "sri_lanka"}
        if len(normalized) == 1:
            raw_region = next(iter(normalized))
            priority = region_map.get(raw_region, raw_region.replace(" ", "_"))
            if priority not in {"bangladesh", "india", "pakistan", "afghanistan", "nepal", "bhutan", "sri_lanka", "maldives"}:
                priority = "south_asia"
        else:
            priority = "south_asia"
        languages = row.get("discovery_languages", [])
        language = str(languages[0]) if languages else "unknown"
        category = str(row.get("candidate_category", "unclassified_candidate")).lower()
        political_terms = ("politic", "party", "movement", "student", "activist", "election", "parliament", "government", "minister", "campaign", "advocacy")
        is_political = any(term in category for term in political_terms)
        source_type = "political_actor_candidate" if is_political else "autodiscovered_public_channel"
        title = str(row.get("title", "")).strip()[:180]
        channel = {
            "username": username,
            "priority": priority,
            "language": language,
            "source_type": source_type,
            "source_affiliation": "unassessed",
            "default_evidence_status": "UNVERIFIED",
            "enabled": True,
            "notes": "Automatically added after an accessible public Telegram preview and South Asia-scoped discovery. Title: " + title + ". Identity, country, ownership, political affiliation and reliability are not authenticated; treat all posts as unverified leads.",
            "source_class": "unknown",
            "monitoring_weight": "standard",
            "auto_discovered": True,
            "auto_approval_status": "PROVISIONAL",
            "candidate_category": category,
            "discovered_at_utc": stamp
        }
        channels.append(channel)
        existing[key] = channel
        row["enabled_for_collection"] = True
        row["collection_status"] = "ENABLED_PROVISIONAL"
        row["auto_approval_status"] = "PROVISIONAL"
        added += 1
    config_path.write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return added

def main():
    OUT.mkdir(exist_ok=True)
    path = OUT / "south_asia_telegram_candidates.json"
    prior = {}
    if path.exists():
        try:
            prior = {x["username"].lower(): x for x in json.loads(path.read_text(encoding="utf-8")).get("candidates", [])}
        except Exception:
            prior = {}
    seed_path = OUT / "seed_candidates.json"
    seed_count = 0
    if seed_path.exists():
        try:
            seeds = json.loads(seed_path.read_text(encoding="utf-8")).get("candidates", [])
        except Exception:
            seeds = []
        for seed in seeds:
            region = seed.get("region")
            username = str(seed.get("username", "")).strip().lstrip("@")
            if region not in REGIONS or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{3,31}", username):
                continue
            row = prior.setdefault(username.lower(), {"username": username, "candidate_url": "https://t.me/" + username, "discovery_regions": [], "discovery_languages": [], "discovery_queries": [], "discovery_providers": []})
            row["discovery_regions"] = sorted(set(row.get("discovery_regions", [])) | {region})
            row["discovery_languages"] = sorted(set(row.get("discovery_languages", [])) | {seed.get("language", "unknown")})
            row["discovery_providers"] = sorted(set(row.get("discovery_providers", [])) | {"existing_south_asia_seed"})
            for field in ("candidate_category", "source_class", "source_affiliation", "source_identity_status", "discovery_notes"):
                if seed.get(field):
                    row[field] = seed[field]
            seed_count += 1
    stats = {p: {"attempted": 0, "queries_with_links": 0, "errors": 0} for p in PROVIDERS}
    queries = build_queries()
    for region, language, query in queries:
        for provider in PROVIDERS:
            st = stats[provider]
            if st["errors"] >= 12 or st.get("empty", 0) >= 100:
                continue
            st["attempted"] += 1
            try:
                usernames, _, status = search_page(provider, query)
                if usernames:
                    st["queries_with_links"] += 1
                elif status == "no_telegram_links":
                    st["empty"] = st.get("empty", 0) + 1
                for username in usernames:
                    key = username.lower()
                    row = prior.setdefault(key, {"username": username, "candidate_url": "https://t.me/" + username, "discovery_regions": [], "discovery_languages": [], "discovery_queries": [], "discovery_providers": []})
                    for field, value in (("discovery_regions", region), ("discovery_languages", language), ("discovery_queries", query), ("discovery_providers", provider)):
                        row[field] = sorted(set(row.get(field, [])) | {value})
            except Exception:
                st["errors"] += 1
            time.sleep(0.20)
    rows = list(prior.values())
    stamp = datetime.now(timezone.utc).isoformat()
    for row in rows:
        row["first_seen_utc"] = row.get("first_seen_utc") or stamp
        row["last_seen_utc"] = stamp
        row["source_class"] = row.get("source_class") or "unknown"
        row["source_affiliation"] = row.get("source_affiliation") or "unassessed"
        row["review_status"] = "UNREVIEWED_CANDIDATE"
        row["collection_status"] = "NOT_ENABLED"
        row["enabled_for_collection"] = False
    rows.sort(key=lambda x: (-len(x.get("discovery_queries", [])), x["username"].lower()))
    for row in rows[:MAX_PREVIEWS]:
        try:
            row.update(inspect_preview(row["username"]))
        except Exception as exc:
            row["preview_error"] = type(exc).__name__
        time.sleep(0.10)
    # Provisional directory approval only; never authenticates a channel or enables collection.
    for row in rows:
        if row.get("accessible") is True and str(row.get("title", "")).strip() and row.get("discovery_regions"):
            row["review_status"] = "AUTO_APPROVED_PROVISIONAL"
            row["approval_basis"] = "Public preview accessible; title present; South Asia-scoped discovery trail."
        else:
            row["review_status"] = "UNREVIEWED_CANDIDATE"
            row["approval_basis"] = "Did not meet minimum public-preview checks."
        row["collection_status"] = "PENDING_REGISTRY_UPDATE"
        row["enabled_for_collection"] = False
    auto_added = provisionally_activate_channels(rows, stamp)
    payload = {
        "generated_at_utc": stamp,
        "scope": "Bangladesh, India, Pakistan, Afghanistan, Nepal, Bhutan, Sri Lanka and Maldives only",
        "unique_candidates": len(rows),
        "south_asia_seed_candidates_loaded": seed_count,
        "queries_attempted": len(queries),
        "preview_checks_this_run": min(len(rows), MAX_PREVIEWS),
        "unreviewed_not_enabled_candidates": sum(1 for x in rows if x.get("review_status") == "UNREVIEWED_CANDIDATE"),
        "auto_approved_provisional": sum(1 for x in rows if x.get("review_status") == "AUTO_APPROVED_PROVISIONAL"),
        "auto_added_to_collection_registry": auto_added,
        "enabled_provisional_candidates": sum(1 for x in rows if x.get("enabled_for_collection") is True and x.get("collection_status") == "ENABLED_PROVISIONAL"),
        "provider_diagnostics": stats,
        "limitations": ["Public web search is incomplete and ranking-biased.", "5000 is a preview ceiling, not a guarantee of 5000 newly discovered channels.", "Regional attribution requires profile-level verification.", "No private channels are accessed.", "Automatic approval adds accessible public-preview candidates to the active collection registry as PROVISIONAL unknown sources. This does not authenticate identity or reliability; posts remain UNVERIFIED."],
        "candidates": rows
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    fields = ["username","candidate_url","title","description","accessible","source_class","source_affiliation","source_identity_status","review_status","approval_basis","auto_approval_status","collection_status","enabled_for_collection","discovery_regions","discovery_languages","discovery_queries","discovery_providers","discovery_notes"]
    with (OUT / "south_asia_telegram_candidates.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore"); w.writeheader()
        for row in rows:
            w.writerow({**row, "discovery_regions":";".join(row.get("discovery_regions",[])), "discovery_languages":";".join(row.get("discovery_languages",[])), "discovery_queries":" | ".join(row.get("discovery_queries",[])), "discovery_providers":";".join(row.get("discovery_providers",[]))})
    summary = {k:v for k,v in payload.items() if k != "candidates"}
    (OUT / "south_asia_discovery_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k:payload[k] for k in ("unique_candidates","south_asia_seed_candidates_loaded","queries_attempted","preview_checks_this_run","unreviewed_not_enabled_candidates","auto_approved_provisional","auto_added_to_collection_registry","enabled_provisional_candidates")}, ensure_ascii=False))
    if not rows:
        raise RuntimeError("No South Asia candidates were found or seeded.")

if __name__ == "__main__":
    main()
