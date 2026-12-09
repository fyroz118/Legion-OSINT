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
MAX_PREVIEWS = max(1, min(5000, int(os.environ.get("MAX_SOUTH_ASIA_PREVIEW_CHECKS", "1000"))))
MAX_QUERIES = max(20, min(1000, int(os.environ.get("MAX_SOUTH_ASIA_QUERIES", "260"))))
PROVIDERS = ("duckduckgo", "bing", "google")

def build_queries():
    rows = []
    # Broad country/language/topic queries
    for region, languages in REGIONS.items():
        for lang, aliases in languages.items():
            for alias in aliases:
                for topic in TOPICS:
                    rows.append((region, lang, f'site:t.me "{alias}" {topic}'))
    # Locality-level queries prioritise district and city reporting.
    for region, places in PLACES.items():
        languages = list(REGIONS[region])
        for index, place in enumerate(places):
            lang = languages[index % len(languages)]
            for topic in TOPICS[:8]:
                rows.append((region, lang, f'site:t.me "{place}" {topic}'))
    # Stable de-duplication; South Asia regions only.
    seen, out = set(), []
    for row in rows:
        if row[2] not in seen:
            seen.add(row[2]); out.append(row)
    return out[:MAX_QUERIES]

def main():
    OUT.mkdir(exist_ok=True)
    registry_path = OUT / "south_asia_telegram_candidates.json"
    prior = {}
    if registry_path.exists():
        try:
            prior = {x["username"].lower(): x for x in json.loads(registry_path.read_text(encoding="utf-8")).get("candidates", [])}
        except Exception:
            prior = {}
    # Import South Asia seed leads only; preserve original registry unchanged.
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
            key = username.lower()
            row = prior.setdefault(key, {"username": username, "candidate_url": "https://t.me/" + username, "discovery_regions": [], "discovery_languages": [], "discovery_queries": [], "discovery_providers": []})
            row["discovery_regions"] = sorted(set(row.get("discovery_regions", [])) | {region})
            row["discovery_languages"] = sorted(set(row.get("discovery_languages", [])) | {seed.get("language", "unknown")})
            row["discovery_providers"] = sorted(set(row.get("discovery_providers", [])) | {"existing_south_asia_seed"})
            row["candidate_category"] = seed.get("candidate_category", "unclassified_candidate")
            row["source_class"] = seed.get("source_class", "unknown")
            row["source_affiliation"] = seed.get("source_affiliation", "unassessed")
            row["source_identity_status"] = seed.get("source_identity_status", "unassessed")
            row["discovery_notes"] = seed.get("discovery_notes", "Prior directory lead; unverified.")
            seed_count += 1
    stats = {p: {"queries_attempted": 0, "queries_with_links": 0, "links_found": 0, "errors": []} for p in PROVIDERS}
    queries = build_queries()
    for region, language, query in queries:
        for provider in PROVIDERS:
            st = stats[provider]
            if len(st["errors"]) >= 5 or st.get("empty", 0) >= 18:
                continue
            st["queries_attempted"] += 1
            try:
                usernames, _, status = search_page(provider, query)
                if usernames:
                    st["queries_with_links"] += 1
                    st["links_found"] += len(usernames)
                if status == "no_telegram_links":
                    st["empty"] = st.get("empty", 0) + 1
                for username in usernames:
                    key = username.lower()
                    row = prior.setdefault(key, {"username": username, "candidate_url": "https://t.me/" + username, "discovery_regions": [], "discovery_languages": [], "discovery_queries": [], "discovery_providers": []})
                    for field, value in (("discovery_regions", region), ("discovery_languages", language), ("discovery_queries", query), ("discovery_providers", provider)):
                        row[field] = sorted(set(row.get(field, [])) | {value})
            except Exception as exc:
                st["errors"].append({"query": query, "error": type(exc).__name__, "detail": str(exc)[:160]})
            time.sleep(0.35)
    # Preserve only records whose discovery evidence is South Asia scoped.
    rows = list(prior.values())
    for row in rows:
        row["discovery_regions"] = [x for x in row.get("discovery_regions", []) if x in REGIONS]
        row["first_seen_utc"] = row.get("first_seen_utc") or datetime.now(timezone.utc).isoformat()
        row["last_seen_utc"] = datetime.now(timezone.utc).isoformat()
    rows.sort(key=lambda x: (-len(x.get("discovery_queries", [])), x["username"].lower()))
    for row in rows[:MAX_PREVIEWS]:
        try:
            preview = inspect_preview(row["username"])
            row.update(preview)
        except Exception as exc:
            row["preview_error"] = type(exc).__name__
        row["source_class"] = row.get("source_class") or "unknown"
        row["source_affiliation"] = row.get("source_affiliation") or "unassessed"
        row["review_status"] = "UNREVIEWED_CANDIDATE"
        row["collection_status"] = "NOT_ENABLED"
        row["enabled_for_collection"] = False
        time.sleep(0.2)
    for row in rows[MAX_PREVIEWS:]:
        row.setdefault("accessible", None)
        row.setdefault("title", "")
        row.setdefault("description", "")
        row["source_class"] = row.get("source_class") or "unknown"
        row["source_affiliation"] = row.get("source_affiliation") or "unassessed"
        row["review_status"] = "UNREVIEWED_CANDIDATE"
        row["collection_status"] = "NOT_ENABLED"
        row["enabled_for_collection"] = False
    payload = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "scope": "Bangladesh, India, Pakistan, Afghanistan, Nepal, Bhutan, Sri Lanka and Maldives only",
        "discovery_method": "Public web-index search plus South Asia-filtered prior seed candidates",
        "unique_candidates": len(rows),
        "new_candidates_this_run": sum(1 for x in rows if x.get("last_seen_utc") == x.get("first_seen_utc")),
        "south_asia_seed_candidates_loaded": seed_count,
        "queries_attempted": len(queries),
        "preview_checks_this_run": min(len(rows), MAX_PREVIEWS),
        "unreviewed_not_enabled_candidates": len(rows),
        "providers": stats,
        "limitations": [
            "Search-engine indexes are incomplete, ranking-biased and may block automated requests.",
            "The 1000 setting is a preview-inspection ceiling, not a guarantee of 1000 newly discovered channels.",
            "Candidate regional attribution is based on discovery query context and requires profile-level verification.",
            "No private channels or Telegram global search are accessed.",
            "No candidate is automatically added to active collection."
        ],
        "candidates": rows
    }
    registry_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    fields = ["username","candidate_url","title","description","accessible","source_class","source_affiliation","source_identity_status","review_status","collection_status","enabled_for_collection","discovery_regions","discovery_languages","discovery_queries","discovery_providers","discovery_notes"]
    with (OUT / "south_asia_telegram_candidates.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore"); w.writeheader()
        for row in rows:
            w.writerow({**row, "discovery_regions":";".join(row.get("discovery_regions",[])), "discovery_languages":";".join(row.get("discovery_languages",[])), "discovery_queries":" | ".join(row.get("discovery_queries",[])), "discovery_providers":";".join(row.get("discovery_providers",[]))})
    summary = {k:v for k,v in payload.items() if k != "candidates"}
    (OUT / "south_asia_discovery_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k:payload[k] for k in ("unique_candidates","new_candidates_this_run","south_asia_seed_candidates_loaded","queries_attempted","preview_checks_this_run","unreviewed_not_enabled_candidates")}, ensure_ascii=False))
    if not rows:
        raise RuntimeError("No South Asia candidates available; inspect provider diagnostics.")

if __name__ == "__main__":
    main()
