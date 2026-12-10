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
    "local news journalist reporter district correspondent",
    "regional newspaper newsroom breaking news",
    "police official press updates district",
    "disaster management emergency weather flood cyclone",
    "hospital health department public health alerts",
    "human rights civil society legal aid",
    "labour rights workers union garment workers",
    "election commission election observer civic monitor",
    "municipal corporation city administration public notices",
    "transport traffic road closure public updates",
    "education university student affairs public notices",
    "agriculture farmers market weather advisory",
    "community radio local media",
    "independent journalist eyewitness public interest reporting",
    "fact checking misinformation verification",
    "official government ministry public information",
    "court judiciary legal affairs public notices",
    "fire service ambulance rescue emergency",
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
MAX_QUERIES = max(20, min(1000, int(os.environ.get("MAX_SOUTH_ASIA_QUERIES", "800"))))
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
        row["collection_status"] = "NOT_ENABLED"
        row["enabled_for_collection"] = False
    payload = {
        "generated_at_utc": stamp,
        "scope": "Bangladesh, India, Pakistan, Afghanistan, Nepal, Bhutan, Sri Lanka and Maldives only",
        "unique_candidates": len(rows),
        "south_asia_seed_candidates_loaded": seed_count,
        "queries_attempted": len(queries),
        "preview_checks_this_run": min(len(rows), MAX_PREVIEWS),
        "unreviewed_not_enabled_candidates": sum(1 for x in rows if x.get("review_status") == "UNREVIEWED_CANDIDATE"),
        "auto_approved_provisional_not_enabled": sum(1 for x in rows if x.get("review_status") == "AUTO_APPROVED_PROVISIONAL"),
        "provider_diagnostics": stats,
        "limitations": ["Public web search is incomplete and ranking-biased.", "1000 is a preview ceiling, not a guarantee of 1000 newly discovered channels.", "Regional attribution requires profile-level verification.", "No private channels are accessed.", "Automatic approval is provisional directory acceptance only; no candidate is automatically enabled for collection."],
        "candidates": rows
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    fields = ["username","candidate_url","title","description","accessible","source_class","source_affiliation","source_identity_status","review_status","collection_status","enabled_for_collection","discovery_regions","discovery_languages","discovery_queries","discovery_providers","discovery_notes"]
    with (OUT / "south_asia_telegram_candidates.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore"); w.writeheader()
        for row in rows:
            w.writerow({**row, "discovery_regions":";".join(row.get("discovery_regions",[])), "discovery_languages":";".join(row.get("discovery_languages",[])), "discovery_queries":" | ".join(row.get("discovery_queries",[])), "discovery_providers":";".join(row.get("discovery_providers",[]))})
    summary = {k:v for k,v in payload.items() if k != "candidates"}
    (OUT / "south_asia_discovery_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k:payload[k] for k in ("unique_candidates","south_asia_seed_candidates_loaded","queries_attempted","preview_checks_this_run","unreviewed_not_enabled_candidates","auto_approved_provisional_not_enabled")}, ensure_ascii=False))
    if not rows:
        raise RuntimeError("No South Asia candidates were found or seeded.")

if __name__ == "__main__":
    main()
