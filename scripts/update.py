#!/usr/bin/env python3
"""Fetch e-Gov Law API v1 daily update lists and write data/updates.json."""
import datetime as dt
import json
import os
import urllib.request
import urllib.error
import xml.etree.ElementTree as ET
from pathlib import Path

BASE="https://laws.e-gov.go.jp/api/1/updatelawlists/"
OUT=Path("data/updates.json")
TODAY=dt.date.today()
START=TODAY-dt.timedelta(days=14)
items={}
for offset in range((TODAY-START).days+1):
    day=START+dt.timedelta(days=offset)
    url=BASE+day.strftime("%Y%m%d")
    req=urllib.request.Request(url,headers={"User-Agent":"egov-law-monitor/1.0"})
    try:
        with urllib.request.urlopen(req,timeout=40) as response:
            root=ET.fromstring(response.read())
        code=root.findtext("./Result/Code")
        if code!="0":
            print("API returned nonzero code:",day,code,root.findtext("./Result/Message"))
            continue
        for node in root.findall(".//LawNameListInfo"):
            def val(tag):
                el=node.find(tag)
                return (el.text or "").strip() if el is not None else ""
            law_id=val("LawId")
            record={
                "update_date":day.strftime("%Y%m%d"),
                "law_type":val("LawTypeName"),
                "law_no":val("LawNo"),
                "law_name":val("LawName"),
                "law_name_kana":val("LawNameKana"),
                "old_law_name":val("OldLawName"),
                "promulgation_date":val("PromulgationDate"),
                "amend_name":val("AmendName"),
                "amend_no":val("AmendNo"),
                "amend_promulgation_date":val("AmendPromulgationDate"),
                "enforcement_date":val("EnforcementDate"),
                "enforcement_comment":val("EnforcementComment"),
                "law_id":law_id,
                "law_url":val("LawUrl"),
                "enforcement_flag":val("EnforcementFlg"),
                "auth_flag":val("AuthFlg"),
            }
            key=(record["update_date"],law_id or record["law_no"]+record["law_name"])
            items[key]=record
        print("Fetched",day)
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            # e-Gov returns 404 when no update record exists for the requested date.
            print("No update record", day)
            continue
        print("Fetch failed",day,repr(exc))
        raise
    except Exception as exc:
        print("Fetch failed",day,repr(exc))
        raise
OUT.parent.mkdir(parents=True,exist_ok=True)
payload={
 "fetched_at":dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
 "source":"e-Gov 法令API Version 1 更新法令一覧取得API",
 "range_start":START.strftime("%Y-%m-%d"),
 "range_end":TODAY.strftime("%Y-%m-%d"),
 "items":sorted(items.values(),key=lambda x:(x["update_date"],x["law_name"]),reverse=True)
}
OUT.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
print("Wrote",len(payload["items"]),"records to",OUT)
