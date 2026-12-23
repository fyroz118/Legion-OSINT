"""Select a diverse, useful news digest from collected public-source posts.

This module ranks source leads for display; it does not verify claims or infer
that posts describe unique incidents.
"""
import re
from collections import Counter
from datetime import datetime

NEWS_TERMS = {
    # English
    "attack", "clash", "killed", "injured", "arrest", "detained", "protest",
    "demonstration", "strike", "explosion", "blast", "fire", "flood",
    "cyclone", "earthquake", "landslide", "outbreak", "disease", "epidemic",
    "election", "parliament", "court", "ruling", "border", "displacement",
    "refugee", "sanction", "ceasefire", "airstrike", "shelling", "violence",
    "rights", "corruption", "resignation", "minister", "policy", "budget",
    # Bengali
    "হামলা", "সংঘর্ষ", "নিহত", "আহত", "গ্রেপ্তার", "আটক", "বিক্ষোভ",
    "নির্বাচন", "সংসদ", "আদালত", "বিস্ফোরণ", "অগ্নিকাণ্ড", "বন্যা",
    "ঘূর্ণিঝড়", "ভূমিকম্প", "রোগ", "প্রাদুর্ভাব", "দুর্ঘটনা", "ধর্ষণ",
    "নির্যাতন", "উচ্ছেদ", "শ্রমিক", "ধর্মঘট", "রাজনীতি", "সরকার",
    # Hindi / Urdu common news terms
    "हमला", "हिंसा", "मौत", "घायल", "गिरफ्तार", "प्रदर्शन", "चुनाव",
    "विस्फोट", "बाढ़", "भूकंप", "आग", "مظاہرہ", "حملہ", "تشدد",
    "ہلاک", "زخمی", "گرفتار", "انتخابات", "دھماکہ",
}

REGION_QUOTAS = {
    "bangladesh": 18, "india": 10, "pakistan": 5, "myanmar": 5,
    "sri_lanka": 2, "nepal": 2, "afghanistan": 2, "global": 6,
}


def _normalise(value):
    value = (value or "").lower()
    value = re.sub(r"https?://\S+", " ", value)
    return re.sub(r"[^\w\u0980-\u09ff\u0900-\u097f\u0600-\u06ff]+", " ", value).strip()


def _timestamp(row):
    value = row.get("published_at") or ""
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()
    except (TypeError, ValueError):
        return 0


def _score(row):
    text = (row.get("text") or "").lower()
    score = sum(2 for term in NEWS_TERMS if term in text)
    region = (row.get("priority_region") or "global").lower()
    score += 5 if region == "bangladesh" else 2 if region in {
        "india", "pakistan", "myanmar", "sri_lanka", "nepal", "afghanistan"
    } else 0
    source_class = (row.get("source_class") or "unknown").lower()
    score += 3 if source_class in {"independent_media", "fact_checking"} else 1 if source_class in {
        "official_government", "intergovernmental", "official_media"
    } else 0
    score += 2 if row.get("source_type") == "public_rss_article" else 0
    weight = (row.get("monitoring_weight") or "standard").lower()
    score += 2 if weight == "high" else 1 if weight == "standard" else 0
    return score


def select_news_items(rows, limit=50):
    """Return a relevance-ranked, region/source-diverse digest."""
    ranked = sorted(
        rows,
        key=lambda row: (_score(row), _timestamp(row)),
        reverse=True,
    )
    selected, seen_urls, seen_texts = [], set(), set()
    region_counts, source_counts = Counter(), Counter()
    for row in ranked:
        region = (row.get("priority_region") or "global").lower()
        source = (row.get("source_id") or row.get("channel_username") or "unknown").lower()
        url = (row.get("source_url") or "").strip().lower()
        text_key = _normalise(row.get("text"))[:180]
        if url and url in seen_urls:
            continue
        if text_key and text_key in seen_texts:
            continue
        quota = REGION_QUOTAS.get(region, 2)
        if region_counts[region] >= quota or source_counts[source] >= 4:
            continue
        selected.append(row)
        if url:
            seen_urls.add(url)
        if text_key:
            seen_texts.add(text_key)
        region_counts[region] += 1
        source_counts[source] += 1
        if len(selected) >= limit:
            break

    # If regional quotas leave space, fill from remaining distinct recent posts.
    if len(selected) < limit:
        selected_ids = {id(row) for row in selected}
        for row in sorted(rows, key=_timestamp, reverse=True):
            if id(row) in selected_ids:
                continue
            url = (row.get("source_url") or "").strip().lower()
            text_key = _normalise(row.get("text"))[:180]
            if (url and url in seen_urls) or (text_key and text_key in seen_texts):
                continue
            selected.append(row)
            if url:
                seen_urls.add(url)
            if text_key:
                seen_texts.add(text_key)
            if len(selected) >= limit:
                break
    return selected


def render_news_digest(rows, limit=50):
    items = select_news_items(rows, limit=limit)
    lines = [
        "## News Briefs — selected public-source leads",
        "",
        "**Status: UNVERIFIED.** These are source-post summaries, not confirmed incidents. "
        "Publication time is not necessarily event time; repeated posts are not independent corroboration.",
        "",
    ]
    if not items:
        lines.append("No source items were collected for this reporting date. This is a collection gap, not evidence that no events occurred.")
        return "\n".join(lines)
    for index, row in enumerate(items, 1):
        source = row.get("publisher_name") or row.get("channel_username") or "Unknown source"
        region = row.get("priority_region") or "region not established"
        stamp = row.get("published_at") or "publication time unavailable"
        body = re.sub(r"\s+", " ", row.get("text") or "").strip()
        if len(body) > 650:
            body = body[:647].rsplit(" ", 1)[0] + "..."
        url = row.get("source_url") or ""
        lines.append(f"{index}. **{source} — {region} — {stamp}**")
        lines.append(f"   {body or 'No text extract available.'}")
        if url:
            lines.append(f"   Source: {url}")
        lines.append("")
    return "\n".join(lines)


def compact_coverage(rows, channels, rss_sources, rss_diagnostics):
    regions = Counter((row.get("priority_region") or "global") for row in rows)
    platforms = Counter((row.get("platform") or "unknown") for row in rows)
    errors = sorted(
        source_id for source_id, item in rss_diagnostics.items()
        if item.get("status") == "error"
    )
    return {
        "report_date_source_posts": len(rows),
        "telegram_channels_configured": len(channels),
        "rss_publishers_configured": len(rss_sources),
        "source_posts_by_region": dict(sorted(regions.items())),
        "source_posts_by_platform": dict(sorted(platforms.items())),
        "rss_sources_with_errors": errors,
    }
