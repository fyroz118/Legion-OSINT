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

