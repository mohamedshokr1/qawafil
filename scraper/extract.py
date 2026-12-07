# -*- coding: utf-8 -*-
"""استخراج القوافل الطبية من نص خبر عربي غير منظم.

الطريقة: تقسيم الخبر إلى جمل، والتقاط التواريخ الصريحة (أرقام أيام + شهر)
داخل كل جملة، ثم قراءة المكان من نفس الجملة. التاريخ غير الصريح
(«الأحد المقبل») يُسجَّل «غير مؤكد» ولا يُخمَّن.
"""
import re
from datetime import date
from .arabic import (MONTHS, MONTH_RE, digits, norm, find_governorate,
                     find_specialties, find_services, PAST_MARKERS)

NUM = r"[0-9]{1,2}"
DATE_RE = re.compile(
    r"(?P<d1>%s)(?:\s*(?:و|/|ـ|-)\s*(?P<d2>%s))?\s*(?:من\s+)?(?:شهر\s+)?(?P<m>%s)(?:\s*(?P<y>20[0-9]{2}))?"
    % (NUM, NUM, MONTH_RE)
)
CROSS_RE = re.compile(
    r"(?P<d1>%s)\s*(?P<m1>%s)\s*(?:و|ـ|-)\s*(?P<d2>%s)\s*(?P<m2>%s)(?:\s*(?P<y>20[0-9]{2}))?"
    % (NUM, MONTH_RE, NUM, MONTH_RE)
)
WD = r"(?:السبت|الأحد|الاثنين|الثلاثاء|الأربعاء|الخميس|الجمعة)"
DATELINE_RE = re.compile(
    WD + r"[،,]?\s*[0-9]{1,2}\s*(?:/|\s)\s*(?:%s|\d{1,2})\s*/?\s*[0-9]{4}\s*(?:-)?\s*[0-9]{1,2}:[0-9]{2}\s*[صم]?" % MONTH_RE
)
DATELINE2_RE = re.compile(r"[0-9]{1,2}/[0-9]{1,2}/[0-9]{4}\s*(?:-)?\s*[0-9]{1,2}:[0-9]{2}\s*[صم]?")

AR_WORD = r"[\u0621-\u064A]+"
STOP_MARKAZ = ["التابعة", "التابع", "بمركز", "بمحافظة", "بقرية", "مركز", "قرية", "في", "على",
        "خلال", "من", "الى", "إلى", "لتقديم", "لخدمة", "ضمن", "بالتنسيق", "ومدن",
        "بمدينة", "بحي", "بأهالي", "لأهالي", "المجاورة", "بالتعاون", "يومي",
        "الموافقين", "الموافق", "أما", "اما", "فهى", "فهي", "الجارى", "الجاري",
        "الاولى", "الأولى", "الثانية", "الثالثة", "الرابعة", "الخامسة", "السادسة",
        "السابعة", "والاخيرة", "والأخيرة", "القافلة", "الطبية", "المجانية", "تنطلق",
        "تستقبل", "المواطنين", "الطبي", "طبي", "وإتاحة", "واتاحة", "الفرصة", "الخدمات",
        "الصحية", "والجمعة", "والخميس", "والاثنين", "والأحد"]
STOP_CITY = [w for w in STOP_MARKAZ if w != "من"]
STOPN = {norm(s) for s in STOP_MARKAZ}
STOPN_CITY = {norm(s) for s in STOP_CITY}

VILLAGE_RE = re.compile(r"(?:ب)?قري[هة]\s+(?P<v>%s(?:\s+%s){0,4})" % (AR_WORD, AR_WORD))
MARKAZ_RE = re.compile(r"(?:التابع[هة]\s+ل|ب)?مركز\s+(?P<m>%s(?:\s+%s){0,4})" % (AR_WORD, AR_WORD))
CITY_RE = re.compile(r"بمدين[هة]\s+(?P<c>%s(?:\s+%s){0,3})" % (AR_WORD, AR_WORD))
FACILITY_RE = re.compile(r"مركز\s+طبي\s+(?P<f>%s(?:\s+%s){0,4})" % (AR_WORD, AR_WORD))
RELATIVE_RE = re.compile(WD + r"\s+(?:المقبل|القادم)")
CLAUSE_SPLIT = re.compile(r"(?<=[.!?])\s+|\n+|(?=\s(?:أما|اما|وفي|وفى)\s)")


NOISE = ["اقرأ أيضا", "اقرأ أيضًا", "أخبار ذات صلة", "الأكثر قراءة", "موضوعات متعلقة",
         "تابعنا على", "شاهد أيضا", "المزيد من الأخبار", "قد يهمك"]


def cut_noise(text):
    """يقص أخبار الصفحة الجانبية حتى لا تدخل تخصصاتها في الخبر."""
    cut = len(text)
    for m in NOISE:
        i = text.find(m)
        if 0 < i < cut:
            cut = i
    return text[:cut]


def strip_dateline(text):
    text = DATELINE_RE.sub(" ", text)
    text = DATELINE2_RE.sub(" ", text)
    return text


def _trim(words, stop=STOPN):
    out = []
    for w in words.split():
        if norm(w) in stop:
            break
        out.append(w)
        if len(out) >= 3:
            break
    return " ".join(out).strip(" .،,")


def _place(clause):
    """يرجع (markaz, village, facility) من جملة واحدة."""
    markaz = village = facility = None
    v = VILLAGE_RE.search(clause)
    if v:
        cand = _trim(v.group("v"))
        if cand and norm(cand) not in STOPN:
            village = cand
    f = FACILITY_RE.search(clause)
    if f:
        name = _trim(f.group("f"))
        if name:
            facility = "مركز طبي " + name
            c = CITY_RE.search(clause)
            if c:
                markaz = _trim(c.group("c"), STOPN_CITY)
            return markaz, village, facility
    m = MARKAZ_RE.search(clause)
    if m:
        cand = _trim(m.group("m"))
        if cand and norm(cand) not in STOPN:
            markaz = cand
    if not markaz:
        c = CITY_RE.search(clause)
        if c:
            markaz = _trim(c.group("c"), STOPN_CITY)
    return markaz, village, facility


def _year(day, month, published, explicit=None):
    if explicit:
        return int(explicit)
    y = published.year
    if month < published.month - 1:
        y += 1
    return y


def _is_result_sentence(prefix):
    p = norm(prefix[-120:])
    return any(norm(m) in p for m in PAST_MARKERS)


def _mk(gov, place, start, end, status):
    markaz, village, facility = place
    return {"governorate": gov, "markaz": markaz, "village": village, "facility": facility,
            "date_from": start.isoformat() if start else None,
            "date_to": end.isoformat() if end else None,
            "date_status": status, "specialties": []}


def _records_from(chunk, place, gov, pub, context=False):
    """يستخرج سجلات القوافل من مقطع نصي واحد مع مكانه."""
    out = []
    cross = list(CROSS_RE.finditer(chunk))
    for m in cross:
        if _is_result_sentence(chunk[:m.start()]):
            continue
        m1, m2 = MONTHS.get(m.group("m1")), MONTHS.get(m.group("m2"))
        d1, d2 = int(m.group("d1")), int(m.group("d2"))
        try:
            start = date(_year(d1, m1, pub), m1, d1)
            end = date(_year(d2, m2, pub, m.group("y")), m2, d2)
            if end < start:
                end = date(end.year + 1, m2, d2)
        except ValueError:
            continue
        out.append(_mk(gov, place, start, end, "confirmed"))
    body = chunk
    for m in cross:
        body = body[:m.start()] + " " * (m.end() - m.start()) + body[m.end():]

    dates = []
    for m in DATE_RE.finditer(body):
        month = MONTHS.get(m.group("m"))
        if not month:
            continue
        d1 = int(m.group("d1"))
        d2 = int(m.group("d2")) if m.group("d2") else None
        if d2 and d2 < d1:
            d1, d2 = d2, d1
        y = _year(d1, month, pub, m.group("y"))
        try:
            dates.append((date(y, month, d1), date(y, month, d2) if d2 else date(y, month, d1)))
        except ValueError:
            continue
    if dates:
        ranges = []
        for a, b in dates:
            if ranges and a.toordinal() - ranges[-1][1].toordinal() <= 1:
                if b > ranges[-1][1]:
                    ranges[-1][1] = b
            else:
                ranges.append([a, b])
        for a, b in ranges:
            out.append(_mk(gov, place, a, b, "confirmed"))
    elif RELATIVE_RE.search(chunk):
        out.append(_mk(gov, place, None, None, "unconfirmed"))
    for r in out:
        r["place_from_context"] = context
    return out


def extract(article):
    """article: dict(url, source, title, published_at 'YYYY-MM-DD', text, governorate_hint)."""
    raw = cut_noise(strip_dateline(digits(article.get("text", ""))))
    pub = date.fromisoformat(article["published_at"][:10])
    gov = find_governorate(article.get("title", "") + " " + raw, article.get("governorate_hint"))
    if not re.search(r"قوافل|قافلة|قافله", raw):
        return []

    # تقسيم إلى جمل، ثم إلى مقاطع عند الفاصلة، ثم تجميع حتى يكتمل تاريخ + مكان
    segments = []
    for clause in CLAUSE_SPLIT.split(raw):
        segments.extend(re.split(r"[،,]", clause))

    convoys, buf, last_place = [], "", (None, None, None)
    for seg in segments:
        seg = seg.strip()
        if not seg:
            continue
        buf = (buf + " " + seg).strip()
        place = _place(buf)
        has_date = bool(DATE_RE.search(buf) or CROSS_RE.search(buf))
        if has_date and any(place):
            convoys.extend(_records_from(buf, place, gov, pub))
            last_place, buf = place, ""
        elif has_date:
            if any(last_place) and len(buf) <= 420:
                convoys.extend(_records_from(buf, last_place, gov, pub, context=True))
            buf = ""
        elif not has_date:
            if any(place):
                last_place = place
            if len(buf) > 240:
                buf = seg

    spec_text = cut_noise(raw)
    specs = find_specialties(spec_text)
    services = find_services(spec_text)
    for c in convoys:
        c["specialties"] = specs
        c["specialties_note"] = "غير مذكورة في الخبر" if not specs else None
        c["services"] = services
        c["place_note"] = None
        if c["place_from_context"]:
            c["place_note"] = "المكان مذكور في جملة سابقة للتاريخ"
        if c["village"] is None and "قرية" in raw and not c["facility"] and not c["place_note"]:
            c["place_note"] = "اسم القرية غير واضح في الخبر"
        c["source"] = {"name": article.get("source"), "url": article.get("url"),
                       "published_at": article.get("published_at")}
    # نفس التاريخ مرتين في نفس الخبر = قافلة واحدة: نُبقي أوضح مكان
    best = {}
    for c in convoys:
        if not c["governorate"]:
            continue
        score = (3 if c.get("facility") else 0) + (2 if c.get("village") else 0) + \
                (1 if c.get("markaz") else 0) - (1 if c.get("place_from_context") else 0)
        k = (c["date_from"], c["date_to"])
        if k not in best or score > best[k][0]:
            best[k] = (score, c)
    return [v[1] for v in best.values()]
