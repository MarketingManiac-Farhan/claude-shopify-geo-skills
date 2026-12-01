#!/usr/bin/env python3
"""verify_live.py: check the published page against the payload you sent.

Usage:
  python3 verify_live.py --live page.html --payload payload.json

page.html is the storefront page source as a visitor gets it: save it from the browser
(View source, then save) or fetch it with curl. Do not use a rendered or "reader view" copy.

Checks: the meta description is the one you set (not a fallback built from body text), the
<title> carries the SEO title, the opening sentence and every widget arrived as markup rather
than escaped text, the video iframe and its summary are present, and in-page links resolve.
Exit codes: 0 = all checks pass, 2 = a check failed, 1 = bad input.
"""
import argparse
import io
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo_html  # noqa: E402


def metafield(article, key):
    for m in geo_html.as_list(article.get("metafields")):
        if isinstance(m, dict) and m.get("namespace") == "global" and m.get("key") == key:
            return str(m.get("value", ""))
    return ""


def verify(page, payload):
    """Return (fails, notes). Raises ValueError if the payload is not a publish_payload.py payload."""
    fails, notes = [], []
    variables = payload.get("variables") if isinstance(payload, dict) else None
    art = variables.get("article") if isinstance(variables, dict) else None
    if not isinstance(art, dict):
        raise ValueError("the payload has no variables.article object; use the file "
                         "publish_payload.py wrote")
    want_desc = metafield(art, "description_tag")
    want_title = metafield(art, "title_tag")
    doc = geo_html.parse(page)
    got_desc = doc.meta.get("description", "")
    if not want_desc:
        fails.append("the payload has no description_tag metafield, so there is nothing to compare")
    elif not got_desc:
        fails.append("no <meta name=\"description\"> on the page")
    elif want_desc and geo_html.norm(got_desc) != geo_html.norm(want_desc):
        fails.append("meta description is %r, not the description_tag you set. The theme may be "
                     "falling back to the summary or body text; check the metafield saved" % got_desc[:120])
    else:
        notes.append("meta description matches description_tag")
    if want_title and geo_html.norm(want_title) not in geo_html.norm(doc.title):
        fails.append("<title> is %r and does not contain the title_tag %r" % (doc.title, want_title))
    elif want_title:
        notes.append("<title> carries the title_tag")
    og = doc.meta.get("og:description", "")
    if og and want_desc and geo_html.norm(og) != geo_html.norm(want_desc):
        notes.append("NOTE og:description differs from description_tag (a theme choice; check it reads well)")
    if re.search(r"&lt;(details|table|div|summary|iframe|form|nav)\b", page):
        fails.append("escaped widget markup (&lt;details ...) on the page: the body was saved as text")
    body = art.get("body")
    if isinstance(body, str) and body:
        sent = geo_html.first_sentence(geo_html.parse(body).text)
        if sent and geo_html.norm(sent) not in geo_html.norm(doc.text):
            fails.append("the opening sentence of the body is not on the live page")
        else:
            notes.append("opening sentence is on the page")
        src = geo_html.parse(body)
        for f in src.iframes:
            if f.get("src") and f["src"] not in page:
                fails.append("iframe %s is missing from the live page" % f["src"][:80])
        for kind, _ in src.data_geo:
            if 'data-geo="%s"' % kind not in page and "data-geo=%s" % kind not in page:
                fails.append("widget %r is missing from the live page" % kind)
        missing = [l["href"] for l in doc.links if l["href"].startswith("#") and len(l["href"]) > 1
                   and l["href"][1:] not in doc.ids]
        if missing:
            fails.append("in-page links with no target: %s" % ", ".join(sorted(set(missing))[:6]))
    if doc.canonical:
        notes.append("canonical: %s" % doc.canonical)
    types = []
    for it in doc.jsonld():
        if isinstance(it, dict):
            t = it.get("@type")
            types += t if isinstance(t, list) else [t]
    if types:
        notes.append("structured data on page: %s" % ", ".join(sorted(set(str(t) for t in types))))
    return fails, notes


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--live", required=True)
    ap.add_argument("--payload", required=True)
    a = ap.parse_args(argv)
    try:
        with io.open(a.live, encoding="utf-8-sig", errors="replace") as f:
            page = f.read()
        with io.open(a.payload, encoding="utf-8-sig") as f:
            payload = json.load(f)
    except (OSError, IOError, ValueError) as e:
        print("ERROR: %s" % e, file=sys.stderr)
        return 1
    if "<html" not in page.lower():
        print("ERROR: %s does not look like a full page source (no <html>)" % a.live, file=sys.stderr)
        return 1
    try:
        fails, notes = verify(page, payload)
    except ValueError as e:
        print("ERROR: %s" % e, file=sys.stderr)
        return 1
    for n in notes:
        print(n if n.startswith("NOTE ") else "OK   %s" % n)
    for f in fails:
        print("FAIL %s" % f)
    print("\n%s" % ("%d check(s) failed." % len(fails) if fails else "Live page matches the payload."))
    return 2 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
