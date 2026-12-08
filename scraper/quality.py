# -*- coding: utf-8 -*-
"""بوابة الجودة: اللي بيتنشر على الموقع لازم يكون مكانه مفهوم وتاريخه في النطاق.

الاستخراج من نص خبر عربي بيسيب أحيانًا مكان زي «والقرى» أو «الأول». القوافل دي
بتتجاهل بدل ما تظهر على الموقع، وبتتسجل في لوج التشغيل عشان تتراجع.
"""
import re
from datetime import date, timedelta

from .arabic import norm, GOVERNORATES as ALL_GOVERNORATES

GOVERNORATES = tuple(ALL_GOVERNORATES)
MAX_AHEAD_DAYS = 90

NOISE = {
    "القرى", "والقرى", "ومدن", "ومراكز", "الاول", "الاثنين", "الثلاثاء", "اليوم",
    "يرافقها", "بحضور", "وسط", "ضمن", "فريق", "العمل", "المواطنين", "اهالي",
    "لاهالي", "التابعة", "التابع", "المجاورة", "بالتنسيق", "بالتعاون", "الطبية",
    "المجانية", "القافلة", "الخدمات", "الصحية",
}
NOISE_N = {norm(w) for w in NOISE}


def clean_place(value):
    """ينضّف اسم المكان، وبيرجع None لو مش مكان مفهوم."""
    if not value:
        return None
    s = re.sub(r"\s+", " ", str(value)).strip(" .،,-–")
    if s.startswith("و") and len(s) > 4:
        s = s[1:].strip()
    words = []
    for w in s.split():
        if norm(w) in NOISE_N:
            break
        words.append(w)
        if len(words) >= 3:
            break
    s = " ".join(words).strip(" .،,-–")
    if len(s) < 3 or norm(s) in NOISE_N:
        return None
    return s


def check(c, today=None, allow_past=False):
    """(مقبول؟، سبب الرفض)."""
    today = today or date.today()
    if c.get("governorate") not in GOVERNORATES:
        return False, "محافظة بره النطاق: %s" % c.get("governorate")
    if not c.get("date_from") or not c.get("date_to"):
        return False, "تاريخ غير مكتمل"
    start = date.fromisoformat(c["date_from"])
    end = date.fromisoformat(c["date_to"])
    if end < today and not allow_past:
        return False, "قافلة خلصت (%s)" % c["date_to"]
    if start > today + timedelta(days=MAX_AHEAD_DAYS):
        return False, "تاريخ بعيد أوي (%s)" % c["date_from"]
    if end < start:
        return False, "تاريخ مقلوب"

    cleaned = {k: clean_place(c.get(k)) for k in ("markaz", "village", "facility")}
    if not any(cleaned.values()):
        return False, "مفيش مكان مفهوم"
    c.update(cleaned)
    if not (c.get("sources") or []):
        return False, "مفيش مصدر منشور"
    return True, ""


def gate(convoys, today=None, allow_past=False):
    """يرجّع (المقبول، [(قافلة، سبب الرفض)])."""
    ok, rejected = [], []
    for c in convoys:
        good, why = check(c, today, allow_past)
        (ok if good else rejected).append(c if good else (c, why))
    return ok, rejected
