#!/usr/bin/env python3
"""Discover candidate public Telegram channels from several public web indexes.

No Telegram account, bot token, Telegram API credentials, Gemini key or paid API
is required. Discovery is not verification; candidates are never auto-enabled.
"""
import csv
import html
import json
import os
import re
import time
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse, parse_qs, unquote, urlencode, urljoin
from urllib.request import Request, urlopen

OUT = Path("discovery")
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124 Safari/537.36"
MAX_PREVIEW_CHECKS = max(1, min(5000, int(os.environ.get("MAX_PREVIEW_CHECKS", "1000"))))
QUERIES = [
    ("Bangladesh","bn","site:t.me/s/ বাংলাদেশ জেলা সংবাদ সাংবাদিক"),
    ("Bangladesh","bn","site:t.me বাংলাদেশ স্থানীয় সংবাদ জেলা প্রতিনিধি"),
    ("Bangladesh","bn","site:t.me বাংলাদেশ মানবাধিকার পর্যবেক্ষক"),
    ("Bangladesh","bn","site:t.me বাংলাদেশ প্রত্যক্ষদর্শী সংবাদ"),
    ("Bangladesh","en","site:t.me Bangladesh local journalist district news"),
    ("Bangladesh","en","site:t.me Bangladesh eyewitness monitor civil society"),
    ("India","hi","site:t.me India regional news पत्रकार जिला"),
    ("India","en","site:t.me India independent journalist local news"),
    ("Pakistan","ur","site:t.me Pakistan local news صحافی شہر"),
    ("Pakistan","en","site:t.me Pakistan independent journalist monitor"),
    ("Afghanistan","fa","site:t.me Afghanistan local news خبرنگار"),
    ("Myanmar","my","site:t.me Myanmar independent news journalist"),
    ("Myanmar","en","site:t.me Myanmar local eyewitness monitoring"),
    ("Sri Lanka","si","site:t.me Sri Lanka local news journalist"),
    ("Nepal","ne","site:t.me Nepal local news journalist"),
    ("Middle East","ar","site:t.me فلسطين صحفي محلي أخبار"),
    ("Middle East","ar","site:t.me سوريا مراسل أخبار محلية"),
    ("Middle East","ar","site:t.me السودان صحفي أخبار"),
    ("Middle East","ar","site:t.me اليمن صحفي أخبار"),
    ("Middle East","en","site:t.me Lebanon local journalist monitor"),
    ("Ukraine/Russia","uk","site:t.me Україна місцеві новини журналіст"),
    ("Ukraine/Russia","ru","site:t.me независимый журналист новости регионы"),
    ("Europe","en","site:t.me local journalist protest monitor Europe"),
    ("Africa","am","site:t.me Ethiopia local news journalist"),
    ("Africa","ar","site:t.me السودان دارفور أخبار مراسل"),
    ("Africa","en","site:t.me Sudan local monitor journalist"),
    ("Africa","fr","site:t.me Sahel journaliste actualités locales"),
    ("Africa","en","site:t.me DRC local news journalist"),
    ("East/Southeast Asia","my","site:t.me Myanmar local eyewitness news"),
    ("East/Southeast Asia","id","site:t.me Indonesia local news journalist"),
    ("East/Southeast Asia","th","site:t.me Thailand local news journalist"),
    ("Americas","es","site:t.me Venezuela periodista noticias locales"),
    ("Americas","es","site:t.me Haiti journaliste actualités locales"),
    ("Global","en","site:t.me OSINT independent conflict monitor journalist"),
    ("Global","en","site:t.me local eyewitness conflict monitoring"),
    ("Global","en","site:t.me civil society conflict monitor"),
    ("Bangladesh","bn","site:t.me গাজীপুর নারায়ণগঞ্জ পোশাক শ্রমিক স্থানীয় সংবাদ"),
    ("Bangladesh","bn","site:t.me চট্টগ্রাম কক্সবাজার পার্বত্য চট্টগ্রাম সংবাদ প্রতিনিধি"),
    ("Bangladesh","bn","site:t.me বরিশাল খুলনা রাজশাহী সিলেট জেলা সংবাদ"),
    ("Bangladesh","bn","site:t.me রংপুর ময়মনসিংহ জেলা সাংবাদিক সংবাদ"),
    ("Bangladesh","bn","site:t.me বাংলাদেশ মানবাধিকার পর্যবেক্ষক শ্রমিক অধিকার"),
    ("Bangladesh","en","site:t.me Bangladesh district correspondent local eyewitness reporter"),
    ("Bangladesh","en","site:t.me Bangladesh labour rights monitor civil society"),
    ("Myanmar","my","site:t.me ရခိုင် ဒေသခံ သတင်း သတင်းထောက်"),
    ("Myanmar","my","site:t.me ကချင် ရှမ်း ကရင် ဒေသခံ သတင်း"),
    ("Myanmar","my","site:t.me စစ်ကိုင်း မကွေး ဒေသခံ သတင်း သတင်းထောက်"),
    ("Myanmar","en","site:t.me Rakhine Kachin Karen Shan local independent reporter"),
    ("Myanmar","en","site:t.me Myanmar civil society human rights field monitor"),
    ("India","bn","site:t.me Assam Tripura West Bengal local news reporter"),
    ("India","hi","site:t.me मणिपुर असम स्थानीय पत्रकार समाचार"),
    ("Pakistan","ur","site:t.me بلوچستان خیبر پختونخوا مقامی صحافی خبر"),
    ("South Asia","en","site:t.me South Asia local eyewitness independent monitor"),
    ("Middle East","ar","site:t.me غزة صحفي محلي مراسل ميداني أخبار"),
    ("Middle East","ar","site:t.me الضفة الغربية القدس مراسل محلي أخبار"),
    ("Middle East","ar","site:t.me السودان دارفور كردفان مراسل محلي"),
    ("Middle East","ar","site:t.me لبنان سوريا اليمن صحفي مستقل أخبار محلية"),
    ("Africa","am","site:t.me አማራ ትግራይ ኦሮሚያ የአካባቢ ዜና"),
    ("Africa","fr","site:t.me RDC Kivu journaliste local société civile"),
    ("Ukraine/Russia","uk","site:t.me Харків Херсон Запоріжжя місцевий журналіст"),
    ("Ukraine/Russia","ru","site:t.me независимый местный корреспондент Украина Россия"),
    ("Global","en","site:t.me independent local newsroom eyewitness public monitor conflict"),

    # Political-party and movement source discovery: candidates are actor sources,
    # not neutral reporting or independent corroboration.
    ("Bangladesh","bn","site:t.me বাংলাদেশ আওয়ামী লীগ অফিসিয়াল টেলিগ্রাম চ্যানেল"),
    ("Bangladesh","bn","site:t.me বাংলাদেশ বিএনপি অফিসিয়াল টেলিগ্রাম চ্যানেল"),
    ("Bangladesh","bn","site:t.me বাংলাদেশ জামায়াতে ইসলামী টেলিগ্রাম চ্যানেল"),
    ("Bangladesh","bn","site:t.me বাংলাদেশ ছাত্রশিবির ছাত্রদল ছাত্রলীগ টেলিগ্রাম"),
    ("Bangladesh","en","site:t.me Bangladesh Awami League BNP Jamaat political party channel"),
    ("Bangladesh","en","site:t.me Bangladesh political party media cell student wing"),
    ("India","hi","site:t.me भाजपा आधिकारिक टेलीग्राम चैनल"),
    ("India","hi","site:t.me कांग्रेस पार्टी आधिकारिक टेलीग्राम चैनल"),
    ("India","en","site:t.me BJP Bharatiya Janata Party state unit Telegram"),
    ("India","en","site:t.me Indian National Congress state unit Telegram"),
    ("India","en","site:t.me Aam Aadmi Party CPI CPI(M) political party Telegram"),
    ("India","bn","site:t.me পশ্চিমবঙ্গ বিজেপি তৃণমূল কংগ্রেস সিপিআইএম টেলিগ্রাম"),
    ("India","mr","site:t.me महाराष्ट्र भाजपा कांग्रेस शिवसेना टेलीग्राम"),
    ("India","ta","site:t.me தமிழ்நாடு திமுக அதிமுக பாஜக காங்கிரஸ் Telegram"),
    ("India","ml","site:t.me കേരളം ബിജെപി കോൺഗ്രസ് സിപിഎം ടെലിഗ്രാം"),
    ("India","en","site:t.me India political reporter election monitor civil society"),
    ("South Asia","en","site:t.me South Asia political party student wing movement channel"),
    ("Global","en","site:t.me political party official media cell public channel"),
    ("Global","en","site:t.me opposition party supporters activist public channel"),
    ("Global","en","site:t.me election observer civic monitor public channel"),
    ("Global","ar","site:t.me حزب سياسي قناة رسمية أخبار محلية"),
    ("Global","es","site:t.me partido político canal oficial noticias locales"),
    ("Global","en","site:t.me South Asia military security border conflict OSINT channel"),
    ("India","en","site:t.me India defence military analysis strategic affairs channel"),
    ("Pakistan","en","site:t.me Pakistan defence military analysis strategic affairs channel"),
    ("Bangladesh","bn","site:t.me বাংলাদেশ সীমান্ত সংঘাত নিরাপত্তা প্রতিরক্ষা সংবাদ"),
    ("Bangladesh","bn","site:t.me বাংলাদেশ সাম্প্রদায়িক সহিংসতা সংখ্যালঘু অধিকার মানবাধিকার"),
    ("India","hi","site:t.me भारत सांप्रदायिक हिंसा अल्पसंख्यक अधिकार तथ्य जांच"),
    ("India","en","site:t.me India communal violence minority rights fact check"),
    ("Pakistan","ur","site:t.me پاکستان فرقہ وارانہ تشدد انسانی حقوق صحافی"),
    ("Afghanistan","fa","site:t.me افغانستان حقوق بشر خبرنگار محلی خبر"),
    ("South Asia","en","site:t.me South Asia election misinformation fact checking verification"),
    ("South Asia","en","site:t.me South Asia protest movement student organization public updates"),
    ("South Asia","en","site:t.me South Asia human rights civil liberties legal aid monitor"),
    ("South Asia","en","site:t.me South Asia labour workers rights union monitoring"),
    ("South Asia","en","site:t.me South Asia cyber security incident response threat intelligence"),
    ("South Asia","en","site:t.me South Asia disaster flood cyclone earthquake emergency alerts"),
    ("Middle East","ar","site:t.me فلسطين غزة صحافة مستقلة مراسل محلي أخبار"),
    ("Middle East","ar","site:t.me فلسطين الضفة الغربية القدس انتهاكات حقوق الإنسان"),
    ("Middle East","ar","site:t.me إيران إسرائيل حرب أمن تحليل جيوسياسي"),
    ("Middle East","ar","site:t.me لبنان اليمن سوريا السودان مراقبة النزاعات أخبار"),
    ("Middle East","en","site:t.me Palestine Israel Gaza independent journalist humanitarian monitor"),
    ("Middle East","en","site:t.me Iran Israel Lebanon Yemen conflict OSINT analysis"),
    ("Middle East","en","site:t.me Middle East communal violence minority rights human rights monitor"),
    ("Global","en","site:t.me open source intelligence geospatial satellite imagery conflict mapping"),
    ("Global","en","site:t.me military analysis defence policy strategic studies geopolitics"),
    ("Global","en","site:t.me conflict data incident monitoring humanitarian situation reports"),
    ("Global","en","site:t.me disinformation influence operations propaganda fact checking"),
    ("Global","en","site:t.me anti Muslim hate crime discrimination community monitoring"),
    ("Global","ar","site:t.me مكافحة التضليل تحقق الأخبار حقوق الإنسان رصد النزاعات"),
    ("Global","ur","site:t.me جنوبی ایشیا جنگی صورتحال دفاع جیوپولیٹکس خبر"),
    ("Global","bn","site:t.me আন্তর্জাতিক সংঘাত ভূরাজনীতি সামরিক বিশ্লেষণ স্বাধীন সংবাদ"),
    ("Global","bn","site:t.me গুজব অপতথ্য ফ্যাক্টচেক যাচাই সংবাদ"),
    ("Global","en","site:t.me diaspora community news South Asian communities abroad"),
    ("Global","en","site:t.me election observer civic integrity political violence monitoring"),

]


DIRECTORY_SOURCES = [
{"url":"https://tgmarket.io/countries/bd/news","region":"Bangladesh","language":"bn","provider":"tgmarket"},
{"url":"https://tgmarket.io/countries/bd/politics","region":"Bangladesh","language":"bn","provider":"tgmarket"},
{"url":"https://tgmarket.io/countries/in/news","region":"India","language":"hi","provider":"tgmarket"},
{"url":"https://tgmarket.io/countries/in/politics","region":"India","language":"hi","provider":"tgmarket"},
{"url":"https://tgmarket.io/countries/mm/news","region":"Myanmar","language":"my","provider":"tgmarket"},
{"url":"https://tgmarket.io/countries/mm/politics","region":"Myanmar","language":"my","provider":"tgmarket"},
{"url":"https://tgmarket.io/countries/pk/news","region":"Pakistan","language":"ur","provider":"tgmarket"},
{"url":"https://tgmarket.io/countries/lk/news","region":"Sri Lanka","language":"si","provider":"tgmarket"},
{"url":"https://tgmarket.io/countries/np/news","region":"Nepal","language":"ne","provider":"tgmarket"},
{"url":"https://tgmarket.io/countries/af/news","region":"Afghanistan","language":"fa","provider":"tgmarket"},
{"url":"https://tgmarket.io/countries/ua/news","region":"Ukraine","language":"uk","provider":"tgmarket"},
{"url":"https://tgmarket.io/countries/ps/news","region":"Palestine","language":"ar","provider":"tgmarket"},
{"url":"https://tgmarket.io/countries/sd/news","region":"Sudan","language":"ar","provider":"tgmarket"},
{"url":"https://tgmarket.io/countries/et/news","region":"Ethiopia","language":"am","provider":"tgmarket"},
{"url":"https://tgmarket.io/countries/lb/news","region":"Lebanon","language":"ar","provider":"tgmarket"},
{"url":"https://tgmarket.io/countries/sy/news","region":"Syria","language":"ar","provider":"tgmarket"},
{"url":"https://tgmarket.io/countries/ye/news","region":"Yemen","language":"ar","provider":"tgmarket"},
{"url":"https://tgmarket.io/countries/ng/news","region":"Nigeria","language":"en","provider":"tgmarket"},
{"url":"https://tgmarket.io/countries/ke/news","region":"Kenya","language":"en","provider":"tgmarket"},
{"url":"https://tgmarket.io/countries/za/news","region":"South Africa","language":"en","provider":"tgmarket"},
{"url":"https://tgmarket.io/countries/id/news","region":"Indonesia","language":"id","provider":"tgmarket"},
{"url":"https://tgmarket.io/countries/th/news","region":"Thailand","language":"th","provider":"tgmarket"},
{"url":"https://tgmarket.io/countries/ve/news","region":"Venezuela","language":"es","provider":"tgmarket"},
{"url":"https://tgmarket.io/countries/ht/news","region":"Haiti","language":"fr","provider":"tgmarket"},
{"url":"https://tgscope.io/telegram-channels-by-country/bangladesh","region":"Bangladesh","language":"bn","provider":"tgscope"},
{"url":"https://tgscope.io/telegram-channels-by-country/india","region":"India","language":"hi","provider":"tgscope"},
{"url":"https://tgscope.io/telegram-channels-by-country/myanmar","region":"Myanmar","language":"my","provider":"tgscope"},
{"url":"https://tgscope.io/telegram-channels-by-country/ukraine","region":"Ukraine","language":"uk","provider":"tgscope"},
{"url":"https://tgscope.io/telegram-channels-by-country/palestine","region":"Palestine","language":"ar","provider":"tgscope"},
{"url":"https://telemetr.io/en/catalog/india/politics","region":"India","language":"hi","provider":"telemetrio"},
{"url":"https://telemetr.io/en/catalog/bangladesh/politics","region":"Bangladesh","language":"bn","provider":"telemetrio"},
{"url":"https://tgmarket.io/countries/in/news","region":"India","language":"hi","provider":"tgmarket"},
{"url":"https://tgmarket.io/countries/pk/news","region":"Pakistan","language":"ur","provider":"tgmarket"},
{"url":"https://tgmarket.io/countries/af/news","region":"Afghanistan","language":"fa","provider":"tgmarket"},
{"url":"https://tgmarket.io/countries/np/news","region":"Nepal","language":"ne","provider":"tgmarket"},
{"url":"https://tgmarket.io/countries/lk/news","region":"Sri Lanka","language":"si","provider":"tgmarket"},
{"url":"https://tgmarket.io/countries/bd/politics","region":"Bangladesh","language":"bn","provider":"tgmarket"},
{"url":"https://tgmarket.io/countries/ps/news","region":"Palestine","language":"ar","provider":"tgmarket"},
{"url":"https://tgmarket.io/countries/lb/news","region":"Lebanon","language":"ar","provider":"tgmarket"},
{"url":"https://tgmarket.io/countries/sy/news","region":"Syria","language":"ar","provider":"tgmarket"},
{"url":"https://tgmarket.io/countries/ye/news","region":"Yemen","language":"ar","provider":"tgmarket"},
{"url":"https://tgmarket.io/countries/ir/news","region":"Iran","language":"fa","provider":"tgmarket"},
{"url":"https://tgmarket.io/countries/ua/news","region":"Ukraine","language":"uk","provider":"tgmarket"}
]

class AnchorParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
    def handle_starttag(self, tag, attrs):
        if tag == "a":
            values = dict(attrs)
            href = values.get("href")
            if href:
                self.links.append(href)

class MetaParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.meta = {}
    def handle_starttag(self, tag, attrs):
        if tag == "meta":
            values = dict(attrs)
            key = values.get("property") or values.get("name")
            if key and values.get("content"):
                self.meta[key] = values["content"]

def get(url, timeout=20):
    request = Request(url, headers={"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9"})
    with urlopen(request, timeout=timeout) as response:
        body = response.read(3_000_000)
        return body.decode(response.headers.get_content_charset() or "utf-8", "replace")

def unwrap(href):
    href = html.unescape(href)
    if href.startswith("//"):
        href = "https:" + href
    parsed = urlparse(href)
    host = (parsed.netloc or "").lower().split(":")[0]
    if host.endswith("duckduckgo.com"):
        href = parse_qs(parsed.query).get("uddg", [href])[0]
    elif host.endswith("google.com") and parsed.path == "/url":
        href = parse_qs(parsed.query).get("q", [href])[0]
    elif host.endswith("bing.com") and parsed.path == "/ck/a":
        href = parse_qs(parsed.query).get("u", [href])[0]
        if href.startswith("a1"):
            import base64
            try:
                href = base64.urlsafe_b64decode(href[2:] + "==").decode("utf-8", "ignore")
            except Exception:
                pass
    return unquote(href)

def channel_username(href):
    try:
        parsed = urlparse(unwrap(href))
        host = (parsed.netloc or "").lower().split(":")[0]
        if host not in ("t.me", "www.t.me", "telegram.me", "www.telegram.me"):
            return None
        bits = [part for part in parsed.path.split("/") if part]
        if bits and bits[0] == "s":
            bits = bits[1:]
        if not bits or bits[0] in ("joinchat","addstickers","proxy","iv","share","c","faq","blog"):
            return None
        name = bits[0].lstrip("@")
        return name if re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{3,31}", name) else None
    except Exception:
        return None

def extract_candidates(page_html):
    """Extract Telegram handles from anchors and encoded/raw search-result URLs."""
    parser = AnchorParser()
    parser.feed(page_html)
    found = set()
    candidates = list(parser.links)
    decoded = html.unescape(page_html)
    # Search providers often embed destination URLs in redirect parameters or
    # script/JSON fragments rather than ordinary anchor href attributes.
    candidates.extend(re.findall(
        r"https?%3A%2F%2F(?:www\\.)?(?:t\\.me|telegram\\.me)%2F[A-Za-z0-9_/%?=&.-]+",
        decoded, flags=re.I))
    candidates.extend(re.findall(
        r"https?://(?:www\\.)?(?:t\\.me|telegram\\.me)/[A-Za-z0-9_/?=&.-]+",
        decoded, flags=re.I))
    for href in candidates:
        username = channel_username(unquote(href))
        if username and not is_obvious_non_source(username):
            found.add(username)
    return found


def is_obvious_non_source(username):
    """Reject clear Telegram utility/service bots, not human-run public sources."""
    name = username.lower()
    exact = {
        "telemetr_io_bot", "telemetrio_api_bot", "telemetrio_news",
        "telemetrionalertbot", "tgstat", "telegram", "telegramtips",
        "botfather", "spambot", "userinfobot", "getidsbot",
    }
    return name in exact or name.endswith("bot") or name.startswith("bot_")


def directory_username(href):
    target = unwrap(href)
    direct = channel_username(target)
    if direct:
        return direct
    try:
        parsed = urlparse(target)
        host = (parsed.netloc or "").lower().split(":")[0]
        bits = [part for part in parsed.path.split("/") if part]
        if host.endswith("tgmarket.io") and len(bits) >= 2 and bits[0] == "c":
            name = bits[1].lstrip("@")
            return name if re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{3,31}", name) else None
        if host.endswith("telemetr.io") and "channels" in bits:
            match = re.search(r"\d+-([A-Za-z][A-Za-z0-9_]{3,31})$", bits[-1])
            return match.group(1) if match else None
    except Exception:
        return None
    return None

def extract_directory_candidates(page_html, base_url='https://tgmarket.io'):
    parser = AnchorParser()
    parser.feed(page_html)
    found = set()
    for href in parser.links:
        name = directory_username(urljoin(base_url, href))
        if name:
            found.add(name)
    return found

def search_url(provider, query):
    if provider == "duckduckgo":
        return "https://html.duckduckgo.com/html/?" + urlencode({"q": query})
    if provider == "bing":
        return "https://www.bing.com/search?" + urlencode({"q": query, "count": "30"})
    if provider == "google":
        return "https://www.google.com/search?" + urlencode({"q": query, "num": "30"})
    raise ValueError(provider)

def search_page(provider, query):
    page = get(search_url(provider, query), timeout=12)
    lowered = page.lower()
    blocked_markers = {
        "duckduckgo": ("anomaly-modal", "bots use duckduckgo", "select all squares"),
        "bing": ("verify you are human", "captcha", "unusual traffic"),
        "google": ("our systems have detected unusual traffic", "/sorry/"),
    }
    if any(marker in lowered for marker in blocked_markers[provider]):
        raise RuntimeError(provider + "_blocked_or_challenged")
    links = extract_candidates(page)
    # An empty result is not automatically an HTTP error, but it must be visible.
    return links, len(page), ("no_telegram_links" if not links else "ok")

def inspect_preview(username):
    try:
        page = get("https://t.me/s/" + username, timeout=15)
        meta = MetaParser()
        meta.feed(page)
        title = meta.meta.get("og:title") or meta.meta.get("twitter:title") or ""
        description = meta.meta.get("og:description") or ""
        accessible = bool(title or "tgme_page" in page)
        return {"accessible": accessible, "title": title[:300], "description": description[:500]}
    except Exception as exc:
        return {"accessible": False, "title": "", "description": "", "preview_error": type(exc).__name__}

def self_test():
    cases = {
        "https://t.me/example_channel": "example_channel",
        "https://t.me/s/example_channel/123": "example_channel",
        "https://duckduckgo.com/l/?uddg=https%3A%2F%2Ft.me%2Fexample_channel": "example_channel",
        "https://example.com/not-telegram": None,
        "https://t.me/joinchat/abcdef": None,
    }
    for url, expected in cases.items():
        actual = channel_username(url)
        assert actual == expected, (url, actual, expected)
    assert extract_candidates('<a href="https://t.me/example_channel">x</a>') == {"example_channel"}
    assert extract_candidates('<a href="https://www.google.com/url?q=https%3A%2F%2Ft.me%2Fencoded_source">x</a>') == {"encoded_source"}
    assert extract_candidates('<a href="https://t.me/telemetr_io_bot">x</a>') == set()
    assert directory_username("https://tgmarket.io/c/example_channel") == "example_channel"
    assert directory_username("https://telemetr.io/en/channels/12345-example_channel") == "example_channel"
    assert extract_directory_candidates('<a href="https://tgmarket.io/c/example_channel">x</a>') == {"example_channel"}
    assert extract_directory_candidates('<a href="/c/example_channel">x</a>', "https://tgmarket.io/countries/mm/news") == {"example_channel"}
    print("Discovery parser self-tests passed.")

def main():
    OUT.mkdir(exist_ok=True)
    found = {}
    seed_path = OUT / "seed_candidates.json"
    seed_candidates = []
    seed_keys = set()
    if seed_path.exists():
        try:
            seed_candidates = json.loads(seed_path.read_text(encoding="utf-8")).get("candidates", [])
        except Exception:
            seed_candidates = []
    for seed in seed_candidates:
        username = str(seed.get("username", "")).strip().lstrip("@")
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{3,31}", username):
            continue
        key = username.lower()
        seed_keys.add(key)
        row = found.setdefault(key, {
            "username": username,
            "candidate_url": "https://t.me/" + username,
            "discovery_regions": [],
            "discovery_languages": [],
            "discovery_queries": [],
            "discovery_providers": [],
        })
        for field, value in (("discovery_regions", seed.get("region", "Bangladesh")),
                             ("discovery_languages", seed.get("language", "bn")),
                             ("discovery_queries", "TG Market public Bangladesh news directory"),
                             ("discovery_providers", "tgmarket_public_directory")):
            if value and value not in row[field]:
                row[field].append(value)
        row["candidate_category"] = seed.get("candidate_category", "unclassified_candidate")
        row["source_class"] = seed.get("source_class", "unknown")
        row["source_affiliation"] = seed.get("source_affiliation", "unassessed")
        row["source_identity_status"] = seed.get("source_identity_status", "unassessed")
        row["discovery_notes"] = seed.get("discovery_notes", "Directory listing only; identity, role and reliability unverified.")
        row["seed_source_url"] = seed.get("seed_source_url", "https://tgmarket.io/countries/bd/news")

    directory_candidate_keys = set()
    search_candidate_keys = set()
    directory_stats = {"pages_attempted": 0, "pages_with_candidates": 0,
                       "candidate_links_found": 0, "errors": []}
    for source in DIRECTORY_SOURCES:
        directory_stats["pages_attempted"] += 1
        try:
            page = get(source["url"], timeout=10)
            usernames = extract_directory_candidates(page, source["url"])
            if usernames:
                directory_stats["pages_with_candidates"] += 1
                directory_stats["candidate_links_found"] += len(usernames)
            for username in usernames:
                key = username.lower()
                directory_candidate_keys.add(key)
                row = found.setdefault(key, {
                    "username": username,
                    "candidate_url": "https://t.me/" + username,
                    "discovery_regions": [],
                    "discovery_languages": [],
                    "discovery_queries": [],
                    "discovery_providers": [],
                })
                for field, value in (
                    ("discovery_regions", source["region"]),
                    ("discovery_languages", source["language"]),
                    ("discovery_queries", "directory:" + source["url"]),
                    ("discovery_providers", source["provider"] + "_public_directory"),
                ):
                    if value not in row[field]:
                        row[field].append(value)
                row.setdefault("directory_source_urls", [])
                if source["url"] not in row["directory_source_urls"]:
                    row["directory_source_urls"].append(source["url"])
        except Exception as exc:
            directory_stats["errors"].append({
                "url": source["url"], "error": type(exc).__name__,
                "detail": str(exc)[:180]
            })
        time.sleep(0.25)

    active_keys = set()
    active_path = Path("config/channels.json")
    if active_path.exists():
        try:
            active_config = json.loads(active_path.read_text(encoding="utf-8"))
            active_keys = {str(item.get("username", "")).lower()
                           for item in active_config.get("channels", [])}
        except Exception:
            active_keys = set()

    provider_stats = {name: {"queries_attempted": 0, "queries_with_links": 0,
                             "links_found": 0, "errors": []}
                      for name in ("duckduckgo", "bing", "google")}
    for region, language, query in QUERIES:
        for provider in ("duckduckgo", "bing", "google"):
            stats = provider_stats[provider]
            # Empty result pages are not provider failures; only repeated errors trip the breaker.
            if len(stats["errors"]) >= 3:
                stats["skipped_after_circuit_breaker"] = stats.get("skipped_after_circuit_breaker", 0) + 1
                continue
            stats["queries_attempted"] += 1
            try:
                usernames, page_bytes, status = search_page(provider, query)
                if usernames:
                    stats["queries_with_links"] += 1
                    stats["links_found"] += len(usernames)
                for username in usernames:
                    key = username.lower()
                    search_candidate_keys.add(key)
                    row = found.setdefault(key, {
                        "username": username,
                        "candidate_url": "https://t.me/" + username,
                        "discovery_regions": [],
                        "discovery_languages": [],
                        "discovery_queries": [],
                        "discovery_providers": [],
                    })
                    for field, value in (("discovery_regions", region),
                                         ("discovery_languages", language),
                                         ("discovery_queries", query),
                                         ("discovery_providers", provider)):
                        if value not in row[field]:
                            row[field].append(value)
                if status == "no_telegram_links":
                    stats.setdefault("empty_query_count", 0)
                    stats["empty_query_count"] += 1
            except Exception as exc:
                stats["errors"].append({"query": query, "error": type(exc).__name__,
                                        "detail": str(exc)[:180]})
            time.sleep(0.45)

    registry_path = OUT / "telegram_channel_candidates.json"
    prior = {}
    if registry_path.exists():
        try:
            old = json.loads(registry_path.read_text(encoding="utf-8"))
            for item in old.get("candidates", []):
                prior[item["username"].lower()] = item
        except Exception:
            prior = {}

    prior_keys = set(prior)
    new_registry_records = set(found) - prior_keys
    new_search_candidates = search_candidate_keys - prior_keys
    new_directory_candidates = directory_candidate_keys - prior_keys
    now = datetime.now(timezone.utc).isoformat()
    for key, row in found.items():
        previous = prior.get(key, {})
        row["first_seen_utc"] = previous.get("first_seen_utc", now)
        row["last_seen_utc"] = now
        for field in ("discovery_regions", "discovery_languages", "discovery_queries", "discovery_providers", "directory_source_urls"):
            row[field] = sorted(set(previous.get(field, [])) | set(row.get(field, [])))
        for field in ("title", "description", "accessible", "last_preview_check_utc", "preview_error", "source_class", "source_affiliation", "candidate_category", "source_identity_status", "discovery_notes", "seed_source_url", "directory_source_urls"):
            if field in previous:
                row[field] = previous[field]
        prior[key] = row

    candidates = sorted(prior.values(), key=lambda item: (
        -len(item.get("discovery_queries", [])), item["username"].lower()))
    preview_checks_this_run = 0
    preview_now = datetime.now(timezone.utc)
    preview_max_age_seconds = 7 * 24 * 60 * 60
    for row in candidates:
        last_check = row.get("last_preview_check_utc")
        due = not last_check
        if last_check:
            try:
                checked_at = datetime.fromisoformat(str(last_check).replace("Z", "+00:00"))
                due = (preview_now - checked_at).total_seconds() >= preview_max_age_seconds
            except (TypeError, ValueError):
                due = True
        if due and preview_checks_this_run < MAX_PREVIEW_CHECKS:
            row.update(inspect_preview(row["username"]))
            row["last_preview_check_utc"] = preview_now.isoformat()
            preview_checks_this_run += 1
        row.setdefault("accessible", None)
        row.setdefault("title", "")
        row.setdefault("description", "")
        row["source_class"] = row.get("source_class") or "unknown"
        row["source_affiliation"] = row.get("source_affiliation") or "unassessed"
        is_active = row["username"].lower() in active_keys
        row["review_status"] = "ALREADY_CONFIGURED" if is_active else "UNREVIEWED_CANDIDATE"
        row["collection_status"] = "ACTIVE_ALLOWLIST" if is_active else "NOT_ENABLED"
        row["enabled_for_collection"] = is_active

    already_configured_count = sum(1 for row in candidates if row.get("collection_status") == "ACTIVE_ALLOWLIST")
    unreviewed_candidate_count = sum(1 for row in candidates if row.get("collection_status") == "NOT_ENABLED")
    search_candidates_found_this_run = len(search_candidate_keys)
    directory_candidates_found_this_run = len(directory_candidate_keys)
    providers_with_success = sum(1 for stats in provider_stats.values()
                                 if stats["queries_with_links"] > 0)
    total_query_errors = sum(len(stats["errors"]) for stats in provider_stats.values())
    stamp = datetime.now(timezone.utc).isoformat()
    limitations = [
        "Public search-engine indexes are incomplete, ranking-biased and may block automated requests.",
        "This does not access Telegram global search or private channels.",
        "Discovery does not establish source identity, independence, reliability or current activity.",
        f"Only the first {MAX_PREVIEW_CHECKS} candidates receive public preview checks per run.",
        "No candidate is automatically enabled in the active monitoring registry.",
    ]
    payload = {
        "generated_at_utc": stamp,
        "discovery_method": "Public web-index search plus public Telegram directory pages (TG Market, TGScope, Telemetrio) and unreviewed seed leads",
        "queries_attempted_per_provider": len(QUERIES),
        "directory_diagnostics": directory_stats,
        "directory_sources_configured": len(DIRECTORY_SOURCES),
        "provider_diagnostics": provider_stats,
        "providers_returning_telegram_links": providers_with_success,
        "total_query_errors": total_query_errors,
        "new_candidates_this_run": len(new_registry_records),  # Backward-compatible: now means genuinely new registry usernames.
        "new_registry_records_this_run": len(new_registry_records),
        "search_candidates_found_this_run": search_candidates_found_this_run,
        "new_search_candidates_this_run": len(new_search_candidates),
        "directory_candidates_found_this_run": directory_candidates_found_this_run,
        "new_directory_candidates_this_run": len(new_directory_candidates),
        "directory_seed_candidates_loaded": len(seed_keys),
        "candidate_leads_loaded_this_run": len(found),
        "unique_candidates": len(candidates),
        "already_configured_channels": already_configured_count,
        "unreviewed_not_enabled_candidates": unreviewed_candidate_count,
        "previews_checked_this_run": preview_checks_this_run,
        "limitations": limitations + ["Public directory pages expose only their public sample/top listings; full exports may be unavailable or paid.", "Directory country/category labels are approximate and must be checked against each channel profile.", "Directory route failures are retained in directory_diagnostics."],
        "candidates": candidates,
    }
    (OUT / "telegram_channel_candidates.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    fields = ["username", "candidate_url", "title", "description", "accessible",
              "source_class", "source_affiliation", "candidate_category", "source_identity_status", "review_status", "collection_status", "enabled_for_collection",
              "discovery_regions", "discovery_languages", "discovery_queries", "discovery_providers", "discovery_notes", "seed_source_url", "directory_source_urls"]
    with (OUT / "telegram_channel_candidates.csv").open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in candidates:
            writer.writerow({**row,
                "discovery_regions": ";".join(row.get("discovery_regions", [])),
                "discovery_languages": ";".join(row.get("discovery_languages", [])),
                "discovery_queries": " | ".join(row.get("discovery_queries", [])),
                "discovery_providers": ";".join(row.get("discovery_providers", [])),
                "directory_source_urls": ";".join(row.get("directory_source_urls", []))})
    summary = {key: value for key, value in payload.items() if key != "candidates"}
    (OUT / "discovery_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "new_registry_records": len(new_registry_records),
        "search_candidates_found": search_candidates_found_this_run,
        "new_search_candidates": len(new_search_candidates),
        "directory_candidates_found": directory_candidates_found_this_run,
        "new_directory_candidates": len(new_directory_candidates),
        "directory_seed_candidates": len(seed_keys),
        "cumulative_candidates": len(candidates),
        "already_configured_channels": already_configured_count,
        "unreviewed_not_enabled_candidates": unreviewed_candidate_count,
        "preview_checks": preview_checks_this_run,
        "providers_returning_links": providers_with_success,
        "directory_pages_returning_candidates": directory_stats["pages_with_candidates"],
        "directory_candidate_links_found": directory_stats["candidate_links_found"],
        "query_errors": total_query_errors,
        "provider_diagnostics": provider_stats,
    }, ensure_ascii=False))
    # Fail loudly if all providers return zero links and no existing registry exists.
    if providers_with_success == 0 and not candidates:
        raise RuntimeError("No Telegram candidates found: all providers returned zero links. Inspect provider diagnostics; registry not considered successful.")

if __name__ == "__main__":
    self_test()
    main()
