# -*- coding: utf-8 -*-
"""بناء مجلد النشر: dist/index.html + dist/convoys.json.

الصفحة قالب ثابت، والبيانات ملف JSON منفصل بتقراه الصفحة عند الفتح.
الشكل والألوان والفوتر ما بيتغيروش هنا خالص؛ التغيير الوحيد إن تاريخ
«آخر تحديث» بيتكتب من تاريخ آخر تحديث للبيانات.

    python3 site/build.py
"""
import json
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE = os.path.join(ROOT, "site", "index.html")
DATA = os.path.join(ROOT, "data", "convoys.json")
DIST = os.path.join(ROOT, "dist")

MONTHS_AR = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو",
             "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]


def fmt_ar(iso):
    y, m, d = (int(x) for x in iso.split("-"))
    return "%d %s %d" % (d, MONTHS_AR[m - 1], y)


def main():
    doc = json.load(open(DATA, encoding="utf-8"))
    html = open(TEMPLATE, encoding="utf-8").read()

    if "const DATA={" in html:
        sys.exit("✗ القالب فيه بيانات جوّه (const DATA). البيانات لازم تفضل في convoys.json.")
    if "{{UPDATED}}" not in html:
        sys.exit("✗ القالب مش فيه {{UPDATED}} — تاريخ آخر تحديث مش هيتكتب.")
    if "convoys.json" not in html:
        sys.exit("✗ القالب مش بيقرأ convoys.json.")

    html = html.replace("{{UPDATED}}", fmt_ar(doc["generated_at"]))

    os.makedirs(DIST, exist_ok=True)
    with open(os.path.join(DIST, "index.html"), "w", encoding="utf-8") as f:
        f.write(html)
    shutil.copyfile(DATA, os.path.join(DIST, "convoys.json"))

    # خطوط محلية (مكتبة الشكل) — بتتقدّم من نفس المجلد
    fonts_src = os.path.join(ROOT, "site", "fonts")
    fonts_dst = os.path.join(DIST, "fonts")
    os.makedirs(fonts_dst, exist_ok=True)
    for name in sorted(os.listdir(fonts_src)):
        if name.endswith(".woff2"):
            shutil.copyfile(os.path.join(fonts_src, name), os.path.join(fonts_dst, name))

    print("dist/index.html (%d بايت) + dist/convoys.json | %d قافلة | آخر تحديث %s"
          % (len(html), doc["count"], fmt_ar(doc["generated_at"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
