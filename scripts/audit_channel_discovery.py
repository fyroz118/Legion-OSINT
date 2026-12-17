#!/usr/bin/env python3
"""Discovery yield/quality audit. Read-only: never edits the active channel allowlist."""
import csv, json
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
DISC=ROOT/"discovery"
REG=DISC/"telegram_channel_candidates.json"
ACTIVE=ROOT/"config"/"channels.json"

def dt(value):
    try: return datetime.fromisoformat(str(value).replace("Z","+00:00")).astimezone(timezone.utc)
    except (TypeError,ValueError): return None

def counts(rows,key,multi=False):
    c=Counter()
    for row in rows:
        values=row.get(key,[]) if multi else [row.get(key,"unknown")]
        if not isinstance(values,list): values=[values]
        c.update(str(x or "unknown") for x in values)
    return dict(c.most_common(15))

def build(reg,active,now=None):
    now=now or datetime.now(timezone.utc)
    rows=reg.get("candidates",[])
    active_names={str(x.get("username","")).strip().lstrip("@").casefold()
                  for x in active.get("channels",[]) if x.get("enabled",True)}
    candidate_names={str(x.get("username","")).strip().lstrip("@").casefold() for x in rows}
    active_missing_from_registry=sorted(n for n in active_names if n and n not in candidate_names)
    candidates_not_in_active=sorted(n for n in candidate_names if n and n not in active_names)
    names=[str(x.get("username","")).strip().lstrip("@").casefold() for x in rows]
    dup=sorted(k for k,n in Counter(names).items() if k and n>1)
    checked=[x for x in rows if x.get("last_preview_check_utc")]
    never=[x for x in rows if not x.get("last_preview_check_utc")]
    stale=[x for x in checked if (dt(x.get("last_preview_check_utc")) or now)<now-timedelta(days=7)]
    recent=sum(1 for x in rows if (dt(x.get("first_seen_utc")) or datetime.min.replace(tzinfo=timezone.utc))>=now-timedelta(hours=24))
    unreviewed=[x for x in rows if str(x.get("username","")).strip().lstrip("@").casefold() not in active_names and not x.get("enabled_for_collection",False)]
    return {
      "generated_at_utc":now.isoformat(),
      "scope":"Diagnostics only. Does not verify, enable, disable or modify channels.",
      "pipeline":{
        "discovery_snapshot_utc":reg.get("generated_at_utc"),
        "candidate_records":len(rows),
        "new_registry_records_this_run":reg.get("new_registry_records_this_run",reg.get("new_candidates_this_run",0)),
        "search_candidates_found_this_run":reg.get("search_candidates_found_this_run",0),
        "directory_candidates_found_this_run":reg.get("directory_candidates_found_this_run",0),
        "first_seen_within_24h":recent,
        "active_allowlist_enabled":len(active_names),
        "candidate_matches_active_allowlist":sum(1 for n in names if n in active_names),
        "active_allowlist_missing_from_registry":len(active_missing_from_registry),
        "active_allowlist_missing_usernames":active_missing_from_registry,
        "registry_candidates_not_in_active_allowlist":len(candidates_not_in_active),
        "unreviewed_not_enabled":len(unreviewed),
        "preview_checks_this_run":reg.get("previews_checked_this_run",0),
        "preview_checked_total":len(checked),
        "preview_accessible_historical":sum(1 for x in checked if x.get("accessible") is True),
        "preview_inaccessible_historical":sum(1 for x in checked if x.get("accessible") is False),
        "preview_never_checked":len(never),
        "preview_stale_over_7_days":len(stale),
        "duplicate_username_records":len(dup),
        "duplicate_usernames":dup
      },
      "distribution":{
        "regions":counts(rows,"discovery_regions",True),
        "languages":counts(rows,"discovery_languages",True),
        "providers":counts(rows,"discovery_providers",True),
        "candidate_categories":counts(rows,"candidate_category"),
        "source_classes":counts(rows,"source_class"),
        "review_statuses":counts(rows,"review_status")
      },
      "provider_diagnostics":reg.get("provider_diagnostics",{}),
      "directory_diagnostics":reg.get("directory_diagnostics",{}),
      "limitations":reg.get("limitations",[]),
      "interpretation":[
        "Candidate volume is not useful-source yield.",
        "Historical preview accessibility is not a current-run check and does not verify ownership, independence, accuracy or current activity.",
        "Configured channels absent from the candidate registry may still be actively collected; reconciliation is informational only.",
        "Zero-result searches and provider errors indicate discovery coverage limitations, not absence of channels.",
        "All candidates remain disabled until analyst review."
      ]
    }

def self_test():
    now=datetime(2026,12,17,tzinfo=timezone.utc)
    sample={"candidates":[
      {"username":"Alpha","discovery_regions":["Bangladesh"],"first_seen_utc":now.isoformat(),"last_preview_check_utc":now.isoformat(),"accessible":True},
      {"username":"Beta","discovery_regions":["India"],"first_seen_utc":now.isoformat()}
    ]}
    r=build(sample,{"channels":[]},now)
    assert r["pipeline"]["candidate_records"]==2
    assert r["pipeline"]["preview_accessible_historical"]==1
    assert r["pipeline"]["active_allowlist_missing_from_registry"]==0
    assert r["pipeline"]["preview_never_checked"]==1
    assert r["distribution"]["regions"]["Bangladesh"]==1
    print("Discovery quality audit self-tests passed.")

def main():
    if not REG.exists(): raise SystemExit(f"Missing {REG}")
    reg=json.loads(REG.read_text(encoding="utf-8"))
    active=json.loads(ACTIVE.read_text(encoding="utf-8"))
    report=build(reg,active)
    (DISC/"quality_report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    p=report["pipeline"]
    lines=["# Legion-OSINT channel discovery quality report","",f"Generated UTC: {report['generated_at_utc']}",
      f"Discovery snapshot UTC: {p['discovery_snapshot_utc']}","","## Yield and review queue"]
    for k in ["candidate_records","new_registry_records_this_run","search_candidates_found_this_run","directory_candidates_found_this_run","first_seen_within_24h","active_allowlist_enabled","candidate_matches_active_allowlist","active_allowlist_missing_from_registry","registry_candidates_not_in_active_allowlist","unreviewed_not_enabled"]:
        lines.append(f"- {k}: {p[k]}")
    lines += ["","## Preview coverage"]
    for k in ["preview_checks_this_run","preview_checked_total","preview_accessible_historical","preview_inaccessible_historical","preview_never_checked","preview_stale_over_7_days"]:
        lines.append(f"- {k}: {p[k]}")
    lines += ["","## Registry integrity",f"- Duplicate username records: {p['duplicate_username_records']}",f"- Duplicate usernames: {', '.join(p['duplicate_usernames']) or 'None'}",""]
    for group,values in report["distribution"].items():
        lines.append(f"## {group.replace('_',' ').title()}")
        lines += [f"- {k}: {v}" for k,v in values.items()] or ["- No data"]
        lines.append("")
    lines += ["## Allowlist reconciliation", "- Missing from discovery registry means configured channels not represented in this candidate registry; it does not mean collection is failing.", "- Usernames missing from registry: " + (", ".join(p["active_allowlist_missing_usernames"]) or "None"), "", "## Provider diagnostics","~~~json",json.dumps(report["provider_diagnostics"],ensure_ascii=False,indent=2),"~~~","","## Directory diagnostics","~~~json",json.dumps(report["directory_diagnostics"],ensure_ascii=False,indent=2),"~~~","","## Interpretation"]
    lines += [f"- {x}" for x in report["interpretation"]]
    (DISC/"quality_report.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
    fields=["username","candidate_url","title","discovery_regions","discovery_languages","discovery_providers","candidate_category","source_class","source_affiliation","source_identity_status","accessible","last_preview_check_utc","first_seen_utc","last_seen_utc","review_status","enabled_for_collection","discovery_notes"]
    with (DISC/"review_queue.csv").open("w",newline="",encoding="utf-8-sig") as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction="ignore"); w.writeheader()
        for row in reg.get("candidates",[]):
            if row.get("enabled_for_collection"): continue
            clean=dict(row)
            for key in ("discovery_regions","discovery_languages","discovery_providers"):
                clean[key]="; ".join(row.get(key,[]))
            w.writerow(clean)
    print(json.dumps({k:p[k] for k in ["candidate_records","new_registry_records_this_run","search_candidates_found_this_run","directory_candidates_found_this_run","active_allowlist_missing_from_registry","unreviewed_not_enabled","preview_checks_this_run","preview_accessible_historical","preview_never_checked","duplicate_username_records"]}))

if __name__=="__main__": main()
