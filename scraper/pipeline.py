# -*- coding: utf-8 -*-
"""خط المعالجة: من ملف أخبار إلى ملف قوافل منظم.

    python3 -m scraper.pipeline --in data/articles.json --out data/convoys.json
"""
import argparse, json, re
from datetime import date, timedelta
from .extract import extract
from .arabic import norm, find_services, GOVERNORATES

SLUG = {
    "القاهرة": "cairo", "الجيزة": "giza", "الإسكندرية": "alexandria",
    "الدقهلية": "dakahlia", "البحر الأحمر": "redsea", "البحيرة": "beheira",
    "الفيوم": "fayoum", "الغربية": "gharbia", "الإسماعيلية": "ismailia",
    "المنوفية": "menoufia", "المنيا": "minya", "القليوبية": "qalyubia",
    "الوادي الجديد": "newvalley", "السويس": "suez", "أسوان": "aswan",
    "أسيوط": "assiut", "بني سويف": "benisuef", "بورسعيد": "portsaid",
    "دمياط": "damietta", "الشرقية": "sharqia", "جنوب سيناء": "southsinai",
    "كفر الشيخ": "kafrelsheikh", "مطروح": "matrouh", "الأقصر": "luxor",
    "قنا": "qena", "شمال سيناء": "northsinai", "سوهاج": "sohag",
}


def _key(c):
    return (c["governorate"], norm(c.get("markaz") or ""), norm(c.get("village") or ""),
            norm(c.get("facility") or ""))


def merge_ranges(records):
    """دمج «6 ديسمبر» و«7 ديسمبر» لنفس المكان في نطاق واحد."""
    out = []
    for c in sorted(records, key=lambda r: (r["date_from"] or "9999", _key(r))):
        if c["date_status"] != "confirmed":
            out.append(c)
            continue
        merged = False
        for p in out:
            if p["date_status"] != "confirmed" or _key(p) != _key(c):
                continue
            end = date.fromisoformat(p["date_to"])
            start = date.fromisoformat(c["date_from"])
            if start <= end + timedelta(days=1) and start >= date.fromisoformat(p["date_from"]):
                if end < date.fromisoformat(c["date_to"]):
                    p["date_to"] = c["date_to"]
                merged = True
                break
        if not merged:
            out.append(dict(c))
    return out


def dedupe(records):
    """نفس القافلة من مصدرين: يبقى سجل واحد وكل مصادره."""
    by = {}
    for c in records:
        place_key = norm(c.get("facility") or c.get("village") or c.get("markaz") or "")
        k = (c["governorate"], c["date_from"], c["date_to"], place_key)
        if k in by:
            p = by[k]
            urls = {s["url"] for s in p["sources"]}
            if c["source"]["url"] not in urls:
                p["sources"].append(c["source"])
            if len(c["specialties"]) > len(p["specialties"]):
                p["specialties"] = c["specialties"]
            # نفضّل السجل الذي مكانه مقروء من نفس الجملة وباسم مركز واضح
            better = (not c.get("place_from_context") and c.get("markaz") and not p.get("markaz"))
            if better or (not c.get("place_from_context") and p.get("place_from_context")):
                p["markaz"] = c.get("markaz") or p.get("markaz")
                p["village"] = c.get("village") or p.get("village")
                p["place_from_context"] = c.get("place_from_context", False)
        else:
            by[k] = {"governorate": c["governorate"], "markaz": c.get("markaz"),
                     "village": c.get("village"), "facility": c.get("facility"),
                     "date_from": c["date_from"], "date_to": c["date_to"],
                     "date_status": c["date_status"], "specialties": c["specialties"],
                     "place_from_context": c.get("place_from_context", False),
                     "specialties_note": c.get("specialties_note"),
                     "place_note": c.get("place_note"),
                     "services": c.get("services", []),
                     "sources": [c["source"]]}
    return list(by.values())


def status_of(c, today):
    if not c["date_from"]:
        return "unconfirmed"
    a, b = date.fromisoformat(c["date_from"]), date.fromisoformat(c["date_to"])
    if b < today:
        return "past"
    if a <= today <= b:
        return "today"
    return "upcoming"


def build(articles, today=None):
    today = today or date.today()
    per_article = []
    for a in articles:
        recs = extract(a)
        hint = a.get("governorate_hint")
        for r in recs:
            # المحافظة اللي الخبر اتلقى بيها بتحل محل محافظة ناقصة أو مش معروفة،
            # لكن لو النص ذكر محافظة معروفة بنسيبها هي (النص أدق من التلميح)
            if hint and (not r.get("governorate") or r["governorate"] not in GOVERNORATES):
                r["governorate"] = hint
            r["services"] = find_services(a.get("text", ""))
        per_article.extend(merge_ranges(recs))
    convoys = dedupe(per_article)
    for c in convoys:
        c["status"] = status_of(c, today)
        c["id"] = "%s-%s-%s" % (SLUG.get(c["governorate"], "gov"), c["date_from"] or "na",
                                re.sub(r"\s+", "-", norm(c.get("markaz") or "x"))[:18])
    convoys.sort(key=lambda c: (c["date_from"] or "9999", c["governorate"]))
    return convoys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", default="data/articles.json")
    ap.add_argument("--out", dest="out", default="data/convoys.json")
    a = ap.parse_args()
    articles = json.load(open(a.inp, encoding="utf-8"))
    convoys = build(articles)
    doc = {"generated_at": date.today().isoformat(), "count": len(convoys),
           "governorates": sorted({c["governorate"] for c in convoys}), "convoys": convoys}
    json.dump(doc, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("قوافل:", len(convoys), "| محافظات:", ", ".join(doc["governorates"]))


if __name__ == "__main__":
    main()
