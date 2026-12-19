# Legion-OSINT channel discovery quality report

Generated UTC: 2026-12-19T18:27:59.163263+00:00
Discovery snapshot UTC: 2026-12-19T18:27:58.762479+00:00

## Yield and review queue
- candidate_records: 340
- new_registry_records_this_run: 0
- search_candidates_found_this_run: 0
- directory_candidates_found_this_run: 0
- first_seen_within_24h: 0
- active_allowlist_enabled: 239
- candidate_matches_active_allowlist: 152
- active_allowlist_missing_from_registry: 87
- registry_candidates_not_in_active_allowlist: 188
- unreviewed_not_enabled: 188

## Preview coverage
- preview_checks_this_run: 0
- preview_checked_total: 340
- preview_accessible_historical: 340
- preview_inaccessible_historical: 0
- preview_never_checked: 0
- preview_stale_over_7_days: 0

## Registry integrity
- Duplicate username records: 0
- Duplicate usernames: None

## Regions
- Bangladesh: 137
- India: 118
- Myanmar: 31
- Global: 16
- Ukraine: 11
- Palestine: 5
- MENA/global: 5
- MENA: 3
- Global/Eurasia: 3
- South Asia: 2
- Bangladesh/global: 2
- North America: 1
- Europe/MENA: 1
- Global/MENA: 1
- North Africa: 1

## Languages
- bn: 141
- hi: 108
- en: 47
- my: 32
- uk: 10
- ar: 5
- ml: 2
- gu: 1
- ta: 1
- te: 1
- und: 1
- kn: 1
- ur: 1
- ru: 1

## Providers
- telemetrio_public_directory: 215
- tgmarket_public_directory: 146

## Candidate Categories
- unknown: 194
- media_candidate: 28
- political_actor_candidate: 15
- local_news_candidate: 12
- conflict_news_aggregator_candidate: 7
- political_movement_candidate: 6
- political_commentary_candidate: 5
- political_party_actor_candidate: 4
- conflict_commentary_candidate: 3
- commentary_candidate: 3
- bangladesh_news_candidate: 3
- geopolitical_commentary_candidate: 3
- civil_society_candidate: 2
- conflict_osint_aggregator_candidate: 2
- regional_defence_osint_candidate: 2

## Source Classes
- unknown: 204
- media_candidate: 27
- political_actor_candidate: 13
- local_news_candidate: 12
- conflict_news_aggregator_candidate: 7
- political_commentary_candidate: 5
- political_party_actor_candidate: 4
- commentary_candidate: 3
- bangladesh_news_candidate: 3
- independent_media_candidate: 3
- official_government_candidate: 3
- geopolitical_commentary_candidate: 3
- regional_defence_osint_candidate: 2
- bangladesh_commentary_candidate: 2
- news_commentary_candidate: 2

## Review Statuses
- UNREVIEWED_CANDIDATE: 188
- ALREADY_CONFIGURED: 152

## Allowlist reconciliation
- Missing from discovery registry means configured channels not represented in this candidate registry; it does not mean collection is failing.
- Usernames missing from registry: adaderananews, ajanews, ajenglishnews, akhandbharat_first, aljazeerabangla, altnewsin, anadoluagency_en, avapress, azadirdak, bangladeshcyberdefense, bangladeshislamichhatras, bangladeshshikkhabarta, bbc_news_bangla, bbcnewsburmese, bbcworld, bdnews24telegram, bellingcat_en, bjiofficial, bnonews, boomfactcheck, clashreport, cnalatest, conflict_watch_bangla, deepstateua, delhipoliceofficial, developmentnewsindia, dwnewsenglish, faytuks_network, france24_ar, france24_en, genzofficialbd, geosight, global_news_bd, hindu, hindustan, hindutvawatchin, ilhamintnews, indianexpress, indianhindus, irna_en, jamunatelevisionofficial, kyivindependent_official, middle_east_spectator, msuddinofficial, muslimatrix, mygovcoronanewsdesk, mygovhindi, newsboxbangla, newsoranews, ocha_ukraine, osintdefender, osintlive, osintwarfare, prothomaloonline, pusabofficial, qatarnewsagency, qudsnen, quickupdateindia, risegs, rudawarabic, rumorscanner, rusembbd, sanataniindian, sanatanishaktii, skybluewarriors, somoynews_tv, sorwaralam, tassagency_en, team_charlie9, telesureng, thedailystar, theirrawaddy, thenewsminuteofficial, thepakistannews, thesignalwire, thetimesofbd, tikvahethiopia, tolo_news, trtarabi, ukrainenow, united24media, wamnews_en, warnewsbysakib, warupdaters, we_are_bangladesh_0, wearebangladesh1, yourantifakenews

## Provider diagnostics
~~~json
{
  "duckduckgo": {
    "queries_attempted": 3,
    "queries_with_links": 0,
    "links_found": 0,
    "errors": [
      {
        "query": "site:t.me/s/ বাংলাদেশ জেলা সংবাদ সাংবাদিক",
        "error": "RuntimeError",
        "detail": "duckduckgo_blocked_or_challenged"
      },
      {
        "query": "site:t.me বাংলাদেশ স্থানীয় সংবাদ জেলা প্রতিনিধি",
        "error": "RuntimeError",
        "detail": "duckduckgo_blocked_or_challenged"
      },
      {
        "query": "site:t.me বাংলাদেশ মানবাধিকার পর্যবেক্ষক",
        "error": "RuntimeError",
        "detail": "duckduckgo_blocked_or_challenged"
      }
    ],
    "skipped_after_circuit_breaker": 113
  },
  "bing": {
    "queries_attempted": 116,
    "queries_with_links": 0,
    "links_found": 0,
    "errors": [
      {
        "query": "site:t.me বাংলাদেশ মানবাধিকার পর্যবেক্ষক শ্রমিক অধিকার",
        "error": "RuntimeError",
        "detail": "bing_blocked_or_challenged"
      }
    ],
    "empty_query_count": 115
  },
  "google": {
    "queries_attempted": 109,
    "queries_with_links": 0,
    "links_found": 0,
    "errors": [
      {
        "query": "site:t.me military analysis defence policy strategic studies geopolitics",
        "error": "HTTPError",
        "detail": "HTTP Error 429: Too Many Requests"
      },
      {
        "query": "site:t.me conflict data incident monitoring humanitarian situation reports",
        "error": "HTTPError",
        "detail": "HTTP Error 429: Too Many Requests"
      },
      {
        "query": "site:t.me disinformation influence operations propaganda fact checking",
        "error": "HTTPError",
        "detail": "HTTP Error 429: Too Many Requests"
      }
    ],
    "empty_query_count": 106,
    "skipped_after_circuit_breaker": 7
  }
}
~~~

## Directory diagnostics
~~~json
{
  "pages_attempted": 43,
  "pages_with_candidates": 0,
  "candidate_links_found": 0,
  "errors": [
    {
      "url": "https://tgscope.io/telegram-channels-by-country/bangladesh",
      "error": "HTTPError",
      "detail": "HTTP Error 403: Forbidden"
    },
    {
      "url": "https://tgscope.io/telegram-channels-by-country/india",
      "error": "HTTPError",
      "detail": "HTTP Error 403: Forbidden"
    },
    {
      "url": "https://tgscope.io/telegram-channels-by-country/myanmar",
      "error": "HTTPError",
      "detail": "HTTP Error 403: Forbidden"
    },
    {
      "url": "https://tgscope.io/telegram-channels-by-country/ukraine",
      "error": "HTTPError",
      "detail": "HTTP Error 403: Forbidden"
    },
    {
      "url": "https://tgscope.io/telegram-channels-by-country/palestine",
      "error": "HTTPError",
      "detail": "HTTP Error 403: Forbidden"
    },
    {
      "url": "https://telemetr.io/en/catalog/india/politics",
      "error": "HTTPError",
      "detail": "HTTP Error 403: Forbidden"
    },
    {
      "url": "https://telemetr.io/en/catalog/bangladesh/politics",
      "error": "HTTPError",
      "detail": "HTTP Error 403: Forbidden"
    }
  ]
}
~~~

## Interpretation
- Candidate volume is not useful-source yield.
- Historical preview accessibility is not a current-run check and does not verify ownership, independence, accuracy or current activity.
- Configured channels absent from the candidate registry may still be actively collected; reconciliation is informational only.
- Zero-result searches and provider errors indicate discovery coverage limitations, not absence of channels.
- All candidates remain disabled until analyst review.
