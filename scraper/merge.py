# -*- coding: utf-8 -*-
"""دمج القوافل الجديدة مع الموجود من غير تكرار ومن غير ما نمسح حاجة لسه جاية.

قواعد الدمج:
  - القافلة من غير مصدر منشور ما بتتحفظش خالص.
  - المطابقة: نفس المعرّف، أو نفس (المحافظة + تاريخ البداية + تاريخ النهاية + المكان).
  - لو اتطابقت: المصادر بتتضم (من غير تكرار)، والفراغات بتتملى من الجديد،
    والتخصصات الأطول هي اللي تفضل.
  - القوافل اللي تاريخها جه وخلصت بتتشال بعد keep_past_days يوم (افتراضي 180)،
    والقوافل النهاردة أو الجاية ما بتتشالش أبدًا.
"""
from datetime import date, timedelta

from .arabic import norm

DEFAULT_KEEP_PAST_DAYS = 180


def place_key(c):
    return norm(c.get("markaz") or c.get("facility") or c.get("village") or "")


def day_key(c):
    return (c.get("governorate"), c.get("date_from"), c.get("date_to"))


def match_key(c):
    return day_key(c) + (place_key(c),)


def status_of(c, today):
    if not c.get("date_from"):
        return "unconfirmed"
    a = date.fromisoformat(c["date_from"])
    b = date.fromisoformat(c.get("date_to") or c["date_from"])
    if b < today:
        return "past"
    if a <= today <= b:
        return "today"
    return "upcoming"


def _union_sources(old, new):
    seen = {s.get("url") for s in old}
    for s in new:
        if s.get("url") and s["url"] not in seen:
            old.append(s)
            seen.add(s["url"])
    return old


def _fill(old, new):
    for k in ("markaz", "village", "facility", "date_status", "specialties_note", "place_note"):
        if not old.get(k) and new.get(k):
            old[k] = new[k]
    if len(new.get("specialties") or []) > len(old.get("specialties") or []):
        old["specialties"] = new["specialties"]
    if len(new.get("services") or []) > len(old.get("services") or []):
        old["services"] = new["services"]
    if new.get("place_from_context") is False and old.get("place_from_context"):
        old["place_from_context"] = False


def merge(existing_doc, new_convoys, today=None, keep_past_days=DEFAULT_KEEP_PAST_DAYS):
    """يرجّع (مستند جديد، إحصائيات)."""
    today = today or date.today()
    items = [dict(c) for c in (existing_doc or {}).get("convoys", [])]
    by_id = {c.get("id"): c for c in items}
    by_key = {match_key(c): c for c in items}
    by_day = {}
    for c in items:
        by_day.setdefault(day_key(c), []).append(c)

    def find(c):
        hit = by_id.get(c.get("id")) or by_key.get(match_key(c))
        if hit is not None:
            return hit
        # نفس المحافظة ونفس المدى بالظبط، والمكان فاضي في واحد منهم → نفس القافلة
        for cand in by_day.get(day_key(c), []):
            if not place_key(cand) or not place_key(c):
                return cand
        return None

    added = updated = skipped = 0
    for c in new_convoys:
        if not (c.get("sources") or []):
            skipped += 1
            continue
        hit = find(c)
        if hit is not None:
            before = (len(hit.get("sources") or []), json_sig(hit))
            _union_sources(hit.setdefault("sources", []), c.get("sources") or [])
            _fill(hit, c)
            if json_sig(hit) != before[1] or len(hit["sources"]) != before[0]:
                updated += 1
            continue
        items.append(dict(c))
        by_id[c.get("id")] = items[-1]
        by_key[match_key(c)] = items[-1]
        by_day.setdefault(day_key(c), []).append(items[-1])
        added += 1

    kept, dropped = [], 0
    cutoff = today - timedelta(days=keep_past_days)
    for c in items:
        st = status_of(c, today)
        if st == "past" and c.get("date_to") and date.fromisoformat(c["date_to"]) < cutoff:
            dropped += 1
            continue
        c["status"] = st
        kept.append(c)

    kept.sort(key=lambda c: (c.get("date_from") or "9999", c.get("governorate") or ""))
    doc = {
        "generated_at": today.isoformat(),
        "count": len(kept),
        "governorates": sorted({c["governorate"] for c in kept if c.get("governorate")}),
        "convoys": kept,
    }
    stats = {"added": added, "updated": updated, "dropped_past": dropped,
             "skipped_no_source": skipped,
             "upcoming": sum(1 for c in kept if c["status"] in ("today", "upcoming"))}
    return doc, stats


def json_sig(c):
    import json
    return json.dumps(c, ensure_ascii=False, sort_keys=True)
