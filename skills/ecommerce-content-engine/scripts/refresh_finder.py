#!/usr/bin/env python3
"""refresh_finder.py: find what to add to a live post from its own Search Console queries.

Usage:
  python3 refresh_finder.py --queries page-queries.csv --article body.html
                            [--brand ironbark] [--min-impressions 20] [--out refresh.md]

page-queries.csv is the Search Console Queries export for ONE page: in the Performance
report, filter Page to the post's exact URL, then export. A Compare export (two periods)
also works and adds a list of queries that slipped. body.html is the article body or the
saved live page.

For each query the script checks the post's "answer surface": the H2 and H3 headings, the
first sentence under each H2, and the questions in the Quick answers block. That is the
text an AI answer or a featured snippet lifts. Output:
  ADD       position 4 to 20, enough impressions, key words missing from the answer surface
  PROMOTE   every key word is in the body, but buried; give it a heading or an answer sentence
  TITLE     page-one query (position 10 or better), 500+ impressions, CTR under 2%
  SLIPPING  (Compare export only) average position worse by 3 or more
Exit codes: 0 = report written, 1 = bad input.
"""
import argparse
import io
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo_html  # noqa: E402
import gsc_io  # noqa: E402

STOP = set("""a an and are as at be by can could do does for from how i if in into is it its
me my of on or should so than that the their them then there these they this to too vs was
we what when where which who why will with without you your yours does did get got use
using after before about over under off out up""".split())


def stem(w):
    """Light plural and verb-ending stripper, so 'recipes' and 'recipe' match."""
    w = w.lower().strip("'")
    if w.endswith("'s"):
        w = w[:-2]
    if len(w) <= 3:
        return w
    if w.endswith("ies") and len(w) > 4:
        return w[:-3] + "y"
    if re.search(r"(x|ch|sh|ss|zz)es$", w):
        return w[:-2]
    if w.endswith("ing") and len(w) > 5:
        return w[:-3]
    if w.endswith("ed") and len(w) > 4:
        return w[:-2]
    if w.endswith("s") and not w.endswith(("ss", "us", "is")):
        return w[:-1]
    return w


def tokens(text, brand=None):
    out = []
    for w in geo_html.words(text.lower()):
        w = w.strip("-'")
        if not w or w in STOP or (brand and w == brand.lower()):
            continue
        out.append(stem(w))
    return out


def answer_surface(doc):
    parts = [b.text for b in doc.headings(("h2", "h3"))]
    for s in doc.sections():
        paras = [b for b in s["blocks"] if b.tag == "p"]
        if paras:
            parts.append(geo_html.first_sentence(paras[0].text))
    for b in doc.blocks:
        if b.tag == "p":
            m = re.match(r"^(.{5,160}?\?)\s", b.text)
            if m:
                parts.append(m.group(1))
    return " ".join(parts)


def coverage(q_tokens, pool):
    if not q_tokens:
        return 1.0, []
    missing = [t for t in q_tokens if t not in pool]
    return 1 - len(missing) / float(len(q_tokens)), missing


def as_heading(q):
    q = q.strip()
    q = re.sub(r"^how to\b", "how do you", q, flags=re.I)
    text = q[0].upper() + q[1:]
    if re.match(r"^(how|what|why|when|where|which|who|can|could|should|is|are|does|do|will)\b", q,
                re.I) and not text.endswith("?"):
        text += "?"
    return text


def analyse(rows, prev_rows, html, brand=None, min_impr=20):
    doc = geo_html.parse(geo_html.body_only(html))
    surface = set(tokens(answer_surface(doc), brand))
    body = set(tokens(doc.text, brand))
    add, promote, title, covered, slipping = [], [], [], [], []
    checked = 0
    prev = dict((gsc_io.norm_query(r["key"]), r) for r in (prev_rows or []))
    for r in sorted(rows, key=lambda x: -x["impressions"]):
        if r["impressions"] < min_impr:
            continue
        checked += 1
        q = r["key"]
        qt = tokens(q, brand)
        cov, miss = coverage(qt, surface)
        pos = r["position"]
        if pos is not None and pos <= 10 and r["impressions"] >= 500 and r["ctr"] < 0.02:
            title.append((q, r))
        if cov >= 0.75:
            covered.append((q, r))
        elif pos is not None and 4 <= pos <= 20:
            body_cov, body_miss = coverage(qt, body)
            if not body_miss:
                promote.append((q, r, miss))
            else:
                add.append((q, r, body_miss))
        p = prev.get(gsc_io.norm_query(q))
        if p and p["position"] and pos and pos - p["position"] >= 3:
            slipping.append((q, r, p))
    return {"add": add, "promote": promote, "title": title, "covered": covered,
            "slipping": slipping, "checked": checked}


def fmt(r):
    pos = "%.1f" % r["position"] if r["position"] is not None else "-"
    return "%s impressions, position %s, CTR %.1f%%" % ("{:,}".format(int(r["impressions"])), pos,
                                                       r["ctr"] * 100)


def report(res, label, min_impr, n_rows):
    out = ["# Refresh plan: %s" % label, "",
           "%d queries read, %d at or above %d impressions checked. Positions are Search Console "
           "averages for this page only." % (n_rows, res["checked"], min_impr), ""]
    out.append("## ADD: new sections or answers (%d)" % len(res["add"]))
    if not res["add"]:
        out.append("None.")
    for q, r, miss in res["add"]:
        h = as_heading(q)
        out.append("- **%s** (%s). Missing: %s. Suggested heading: \"%s\"%s"
                   % (q, fmt(r), ", ".join(miss) or "-", h,
                      "" if h.endswith("?") else " (rephrase as the question people ask)"))
    out += ["", "## PROMOTE: in the body but buried (%d)" % len(res["promote"])]
    if not res["promote"]:
        out.append("None.")
    for q, r, miss in res["promote"]:
        out.append("- **%s** (%s). Give it a heading or a direct answer sentence; not in the answer "
                   "surface: %s" % (q, fmt(r), ", ".join(miss)))
    out += ["", "## TITLE: shown on page one but rarely clicked (%d)" % len(res["title"])]
    if not res["title"]:
        out.append("None.")
    for q, r in res["title"]:
        out.append("- **%s** (%s). Check the title tag and meta description answer this search."
                   % (q, fmt(r)))
    if res["slipping"]:
        out += ["", "## SLIPPING: position worse by 3 or more (%d)" % len(res["slipping"])]
        for q, r, p in res["slipping"]:
            out.append("- **%s**: %.1f to %.1f (%s)" % (q, p["position"], r["position"], fmt(r)))
    out += ["", "## Already answered (%d)" % len(res["covered"])]
    out.append(", ".join(q for q, _ in res["covered"][:30]) or "None.")
    out += ["", "Word matching only: check synonyms by eye before adding a section. Refresh the "
            "dateModified and the visible 'Last reviewed' date only when the content changes."]
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--queries", required=True)
    ap.add_argument("--article", required=True)
    ap.add_argument("--brand")
    ap.add_argument("--min-impressions", type=float, default=20)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    try:
        if gsc_io.is_compare(a.queries):
            rows, prev, labels = gsc_io.load_compare(a.queries)
            label = "%s vs %s" % labels
        else:
            rows, _ = gsc_io.load(a.queries)
            prev, label = None, os.path.basename(a.queries)
        n = gsc_io.row_count(a.queries)
        with io.open(a.article, encoding="utf-8-sig", errors="replace") as f:
            html = f.read()
    except (OSError, IOError, ValueError) as e:
        print("ERROR: %s" % e, file=sys.stderr)
        return 1
    res = analyse(rows, prev, html, a.brand, a.min_impressions)
    md = report(res, label, a.min_impressions, n)
    if a.out:
        try:
            with io.open(a.out, "w", encoding="utf-8") as f:
                f.write(md)
        except (OSError, IOError) as e:
            print("ERROR: cannot write %s: %s" % (a.out, e), file=sys.stderr)
            return 1
        print("Wrote %s: %d ADD, %d PROMOTE, %d TITLE, %d SLIPPING" % (
            a.out, len(res["add"]), len(res["promote"]), len(res["title"]), len(res["slipping"])))
    else:
        sys.stdout.write(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
