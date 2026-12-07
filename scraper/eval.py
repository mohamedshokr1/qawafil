# -*- coding: utf-8 -*-
"""قياس دقة الاستخراج على مجموعة أخبار مُعلَّمة يدويًا.

    python3 -m scraper.eval
"""
import json, sys
from .extract import extract
from .arabic import norm


def eq(a, b):
    return norm(a or "") == norm(b or "")


def in_list(value, options):
    if not options:
        return value in (None, "")
    return any(eq(value, o) for o in options)


def main():
    articles = json.load(open("data/articles.json", encoding="utf-8"))
    gold = json.load(open("tests/gold.json", encoding="utf-8"))
    rows, tp = [], 0
    fp = fn = 0
    fields_ok = fields_all = 0
    for a in articles:
        g = gold.get(a["id"], {"convoys": []})["convoys"]
        got = extract(a)
        used = set()
        art_tp = 0
        for gc in g:
            match = None
            for i, c in enumerate(got):
                if i in used:
                    continue
                if c["date_from"] == gc["date_from"] and c["date_to"] == gc["date_to"]:
                    match = (i, c)
                    break
            if not match:
                fn += 1
                continue
            used.add(match[0])
            art_tp += 1
            tp += 1
            c = match[1]
            checks = [
                in_list(c.get("markaz"), gc["markaz"]),
                in_list(c.get("village"), gc["village"]),
                sorted(norm(x) for x in c["specialties"]) == sorted(norm(x) for x in gc["specialties"]),
            ]
            fields_ok += sum(checks)
            fields_all += 3
        art_fp = len(got) - len(used)
        fp += art_fp
        rows.append((a["id"], len(g), art_tp, art_fp, len(g) - art_tp))

    total_gold = tp + fn
    prec = tp / (tp + fp) if tp + fp else 0
    rec = tp / total_gold if total_gold else 0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0
    acc = fields_ok / fields_all if fields_all else 0

    print("%-20s %6s %6s %6s %6s" % ("الخبر", "ذهبي", "صح", "زائد", "ناقص"))
    for r in rows:
        print("%-20s %6d %6d %6d %6d" % r)
    print()
    print("القوافل الصحيحة: %d | زائدة: %d | ناقصة: %d" % (tp, fp, fn))
    print("الدقة (precision): %.0f%%  |  الاستدعاء (recall): %.0f%%  |  F1: %.0f%%"
          % (prec * 100, rec * 100, f1 * 100))
    print("دقة الحقول (المكان، القرية، التخصصات): %.0f%% (%d/%d)"
          % (acc * 100, fields_ok, fields_all))
    return 0 if acc > 0.8 else 1


if __name__ == "__main__":
    sys.exit(main())
