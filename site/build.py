# -*- coding: utf-8 -*-
"""بناء مجلد النشر: dist/index.html + dist/convoys.json.

الصفحة قالب واحد (site/index.html)، ووقت البناء بيتحط فيه:
  - الخطوط   من site/fonts.css (base64 جوّه الملف، مفيش طلبات خارجية)
  - الكود    من site/app.js
  - البيانات من data/convoys.json  ← المصدر الوحيد للقوافل

يعني تحديث البيانات اليومي بيعيد بناء نفس الصفحة بنفس الشكل ببيانات جديدة.

    python3 site/build.py
"""
import json
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE = os.path.join(ROOT, "site", "index.html")
APP = os.path.join(ROOT, "site", "app.js")
FONTS = os.path.join(ROOT, "site", "fonts.css")
DATA = os.path.join(ROOT, "data", "convoys.json")
DIST = os.path.join(ROOT, "dist")

MONTHS_AR = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو",
             "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]


def fmt_ar(iso):
    y, m, d = (int(x) for x in iso.split("-"))
    return "%d %s %d" % (d, MONTHS_AR[m - 1], y)


def main():
    doc = json.load(open(DATA, encoding="utf-8"))
    convoys = doc.get("convoys") or []
    if not convoys:
        sys.exit("✗ مفيش قوافل في data/convoys.json — مش هنبني صفحة فاضية.")

    html = open(TEMPLATE, encoding="utf-8").read()
    for marker, what in (("/*FONTS*/", "الخطوط"), ("/*DATA*/", "البيانات"), ("/*APP*/", "الكود")):
        if html.count(marker) != 1:
            sys.exit("✗ القالب مش فيه %s مرة واحدة — %s مش هيتحطوا." % (marker, what))

    html = html.replace("/*FONTS*/", open(FONTS, encoding="utf-8").read())
    html = html.replace("/*DATA*/", "const DATA=" + json.dumps(doc, ensure_ascii=False) + ";")
    html = html.replace("/*APP*/", open(APP, encoding="utf-8").read())

    os.makedirs(DIST, exist_ok=True)
    with open(os.path.join(DIST, "index.html"), "w", encoding="utf-8") as f:
        f.write(html)
    shutil.copyfile(DATA, os.path.join(DIST, "convoys.json"))

    print("dist/index.html (%d بايت) + dist/convoys.json | %d قافلة | آخر تحديث %s"
          % (len(html), len(convoys), fmt_ar(doc["generated_at"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
