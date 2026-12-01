#!/usr/bin/env python3
"""style_picker.py: map keywords to search intent, a post style and a product approach.

Usage:
  python3 style_picker.py "can you use soap on cast iron" "best cast iron skillet" ...
  python3 style_picker.py --csv keywords.csv [--column keyword] [--experts experts.txt]
                          [--brand ironbark] [--out picks.md]

The rules are word patterns, checked in order, so treat the result as a first pass for a
person to confirm at Gate 1. Transactional and brand searches come back as "not a blog post":
those searches want a product or collection page, and a blog post would compete with it.
Exit codes: 0 = done, 1 = bad input.
"""
import argparse
import csv
import io
import re
import sys

# (style, intent, pattern) checked top to bottom; first match wins.
QUESTION = r"^(how|what|why|when|where|which|who|can|could|should|is|are|does|do|will)\b"
COMPARE = (r"\b(vs\.?|versus|compared? to|comparison|alternatives?|which is better|worth it|"
           r"reviews?)\b|^best\b(?! (ways?|ideas|tips)\b)")

# (style, intent, pattern) checked top to bottom; first match wins.
RULES = [
    ("not a blog post: product or collection page", "transactional",
     r"\b(buy|price|prices|cheap|cheapest|discount|coupon|promo code|deals|for sale|on sale|"
     r"near me|in stock)\b"),
    ("8. Advertorial", "paid traffic",
     r"\b(advertorial|press release|founder story|launch page)\b"),
    ("7. Myth-busting / problem-solver", "informational",
     r"\b(myths?|is it true|really|actually|why is my|why does my|why won'?t|not working|"
     r"mistakes?)\b"),
    ("4. Comparison", "commercial", COMPARE),
    ("1. Listicle", "informational",
     r"\b(best ways?|ways to|ideas|tips|top \d+|\d+ (ways|tips|ideas|things|reasons))\b"),
    ("2. How-to", "informational",
     r"^(how to|how do i|how do you|how can i)\b|\b(step by step|steps to)\b"),
    ("6. Pillar guide", "informational",
     r"\b(complete guide|ultimate guide|beginner'?s guide|everything about|guide to|101)\b"),
    ("5. Question / answer", "informational", QUESTION),
]

PRODUCT = {
    "informational": "one soft product card after the answer; the goal is trust and a return visit",
    "commercial": "lead with the verdict; feature the product where it honestly wins, "
                  "and say where it does not",
    "transactional": "optimise the product or collection page instead",
    "paid traffic": "landing page with an Advertisement label; no blog listing, no schema",
    "authority": "the product as one way to follow the expert's published method",
}

SCHEMA = {
    "1. Listicle": "Article (+ ItemList if the items are products or pages)",
    "2. How-to": "Article (HowTo shows no rich result since 2023)",
    "3. Authority": "Article",
    "4. Comparison": "Article (+ Product only on a single-product review with real ratings)",
    "5. Question / answer": "Article (FAQ shows no rich result since May 2026)",
    "6. Pillar guide": "Article + BreadcrumbList",
    "7. Myth-busting / problem-solver": "Article",
    "8. Advertorial": "none",
}


def pick(keyword, experts=(), brand=None):
    k = re.sub(r"\s+", " ", keyword.strip().lower())
    if brand and re.search(r"\b%s\b" % re.escape(brand.lower()), k):
        return {"keyword": keyword, "style": "not a blog post: brand page or FAQ page",
                "intent": "navigational (brand)", "product": "send brand searches to the page that "
                "answers them", "schema": "-", "rule": "brand name"}
    for name in experts:
        if name and re.search(r"\b%s\b" % re.escape(name.lower()), k):
            return {"keyword": keyword, "style": "3. Authority", "intent": "informational",
                    "product": PRODUCT["authority"], "schema": SCHEMA["3. Authority"],
                    "rule": "expert name: %s" % name}
    if re.search(r"\bworth (it|the (price|money|cost))\b", k):
        return {"keyword": keyword, "style": "4. Comparison", "intent": "commercial",
                "product": PRODUCT["commercial"], "schema": SCHEMA["4. Comparison"],
                "rule": "matched 'worth'"}
    for style, intent, pat in RULES:
        m = re.search(pat, k)
        if not m and style == "4. Comparison" and re.search(r"\w \bor\b \w", k) and \
                not re.match(QUESTION, k):
            m = re.search(r"\bor\b", k)
        if m:
            return {"keyword": keyword, "style": style, "intent": intent,
                    "product": PRODUCT.get(intent, ""), "schema": SCHEMA.get(style, "-"),
                    "rule": "matched %r" % m.group(0).strip()[:30]}
    return {"keyword": keyword, "style": "5. Question / answer (default)", "intent": "informational",
            "product": PRODUCT["informational"], "schema": SCHEMA["5. Question / answer"],
            "rule": "no pattern matched; check by hand"}


def read_keywords(path, column):
    with io.open(path, encoding="utf-8-sig", newline="") as f:
        try:
            rows = list(csv.reader(f))
        except csv.Error as e:
            raise ValueError("%s could not be read as CSV: %s" % (path, e))
    if not rows:
        raise ValueError("%s is empty" % path)
    head = [h.strip().lower() for h in rows[0]]
    names = [column.lower()] if column else ["keyword", "keywords", "query", "top queries", "topic"]
    for n in names:
        if n in head:
            i = head.index(n)
            return [r[i].strip() for r in rows[1:] if len(r) > i and r[i].strip()]
    if column:
        raise ValueError("%s has no column %r (columns: %s)" % (path, column, ", ".join(rows[0])))
    return [r[0].strip() for r in rows if r and r[0].strip()]


def table(results):
    out = ["| Keyword | Intent | Style | Product approach | Schema | Why |",
           "|---|---|---|---|---|---|"]
    for r in results:
        out.append("| %s |" % " | ".join(str(r[k]).replace("|", "/") for k in
                                         ("keyword", "intent", "style", "product", "schema", "rule")))
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("keywords", nargs="*")
    ap.add_argument("--csv")
    ap.add_argument("--column")
    ap.add_argument("--experts", help="text file, one expert or creator name per line")
    ap.add_argument("--brand", help="your brand name, so brand searches are flagged")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    try:
        kws = list(a.keywords)
        if a.csv:
            kws += read_keywords(a.csv, a.column)
        experts = []
        if a.experts:
            with io.open(a.experts, encoding="utf-8-sig") as f:
                experts = [l.strip() for l in f if l.strip()]
    except (OSError, IOError, ValueError) as e:
        print("ERROR: %s" % e, file=sys.stderr)
        return 1
    if not kws:
        print("ERROR: give keywords as arguments or with --csv", file=sys.stderr)
        return 1
    md = table([pick(k, experts, a.brand) for k in kws])
    if a.out:
        try:
            with io.open(a.out, "w", encoding="utf-8") as f:
                f.write(md + "\n")
        except (OSError, IOError) as e:
            print("ERROR: cannot write %s: %s" % (a.out, e), file=sys.stderr)
            return 1
        print("Wrote %s (%d keywords)" % (a.out, len(kws)))
    else:
        print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
