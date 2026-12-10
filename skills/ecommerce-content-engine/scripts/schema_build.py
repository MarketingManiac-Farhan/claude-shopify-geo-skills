#!/usr/bin/env python3
"""schema_build.py: build JSON-LD for a post and check every claim in it is visible on the page.

Usage:
  python3 schema_build.py --post post.json --body body.html [--out schema.html] [--include-faq]

post.json fields:
  url, headline, description, image, date_published, date_modified (ISO dates),
  author {name, url (optional), job_title (optional)}, publisher {name, url, logo},
  breadcrumbs [{name, url}, ...]            optional, for pillar and cluster pages
  item_list [{name, url}, ...]              optional, for listicles of products or pages
  product {name, url, image, brand, price, currency, availability,
           rating {value, count, source}}    optional, single-product reviews only
  faq [{q, a}, ...]                          used only with --include-faq

The output is one <script type="application/ld+json"> with an @graph. Where it goes:
Shopify themes already print Article or BlogPosting markup on article pages, so check the
live page first (verify_live.py lists what is there) and add only what is missing, usually
BreadcrumbList or ItemList. Nothing may live only in markup: the script fails if a name,
question, answer or author in the schema is not in the visible body.
Exit codes: 0 = written, 2 = a rule failed, 1 = bad input.
"""
import argparse
import io
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo_html  # noqa: E402

ISO = re.compile(r"\d{4}-\d{2}-\d{2}(T\d{2}:\d{2}(:\d{2})?([+-]\d{2}:\d{2}|Z)?)?\Z")
AVAIL = ("InStock", "OutOfStock", "PreOrder", "BackOrder", "Discontinued", "LimitedAvailability")


def _url(v):
    return isinstance(v, str) and v.startswith("https://")


SHAPES = {"author": dict, "publisher": dict, "product": dict, "breadcrumbs": list,
          "item_list": list, "faq": list}


def check_shape(post):
    """Raise ValueError when post.json has the wrong JSON types."""
    if not isinstance(post, dict):
        raise ValueError("post.json must hold a JSON object")
    for k, t in SHAPES.items():
        if k in post and post[k] is not None and not isinstance(post[k], t):
            raise ValueError("post.%s must be a JSON %s" % (k, "object" if t is dict else "list"))
    for k in ("breadcrumbs", "item_list", "faq"):
        if not all(isinstance(x, dict) for x in post.get(k) or []):
            raise ValueError("every item in post.%s must be an object" % k)
    r = (post.get("product") or {}).get("rating")
    if r is not None and not isinstance(r, dict):
        raise ValueError("post.product.rating must be an object")


def build(post, body_html, include_faq=False):
    check_shape(post)
    fails, warns = [], []
    doc = geo_html.parse(body_html)
    vis = geo_html.norm(doc.text)

    def visible(text, what):
        if geo_html.norm(text) not in vis:
            fails.append("%s %r is in the schema but not in the visible body" % (what, text[:70]))

    for k in ("url", "headline", "date_published"):
        if not post.get(k):
            fails.append("post.%s is required" % k)
    if post.get("url") and not _url(post["url"]):
        fails.append("url must be an absolute https URL")
    for k in ("date_published", "date_modified"):
        if post.get(k) and not ISO.match(str(post[k])):
            fails.append("%s must be an ISO date like 2026-12-02" % k)
    if post.get("date_modified") and post.get("date_published") and \
            str(post["date_modified"]) < str(post["date_published"]):
        fails.append("date_modified is earlier than date_published")
    if len(str(post.get("headline", ""))) > 110:
        warns.append("headline over 110 characters")
    author = post.get("author") or {}
    if not author.get("name"):
        fails.append("author.name is required: a real person or a named team")
    else:
        visible(author["name"], "author")
    graph = []
    art = {"@type": "BlogPosting", "@id": str(post.get("url", "")) + "#article",
           "headline": post.get("headline"), "mainEntityOfPage": post.get("url"),
           "datePublished": post.get("date_published"),
           "dateModified": post.get("date_modified") or post.get("date_published"),
           "author": {"@type": "Person" if not author.get("organization") else "Organization",
                      "name": author.get("name")}}
    if author.get("url"):
        art["author"]["url"] = author["url"]
    if author.get("job_title"):
        art["author"]["jobTitle"] = author["job_title"]
    if post.get("description"):
        art["description"] = post["description"]
    if post.get("image"):
        if not _url(post["image"]):
            fails.append("image must be an https URL")
        art["image"] = [post["image"]]
    pub = post.get("publisher") or {}
    if pub.get("name"):
        art["publisher"] = {"@type": "Organization", "name": pub["name"]}
        if pub.get("url"):
            art["publisher"]["url"] = pub["url"]
        if pub.get("logo"):
            art["publisher"]["logo"] = {"@type": "ImageObject", "url": pub["logo"]}
    graph.append(art)

    crumbs = post.get("breadcrumbs") or []
    if crumbs:
        items = []
        for i, c in enumerate(crumbs):
            if not c.get("name") or not _url(c.get("url", "")):
                fails.append("breadcrumb %d needs a name and an https url" % (i + 1))
            items.append({"@type": "ListItem", "position": i + 1, "name": c.get("name"),
                          "item": c.get("url")})
        graph.append({"@type": "BreadcrumbList", "itemListElement": items})

    lst = post.get("item_list") or []
    if lst:
        items = []
        for i, it in enumerate(lst):
            if not it.get("name"):
                fails.append("item_list entry %d has no name" % (i + 1))
                continue
            visible(it["name"], "list item")
            el = {"@type": "ListItem", "position": i + 1, "name": it["name"]}
            if it.get("url"):
                el["url"] = it["url"]
            items.append(el)
        graph.append({"@type": "ItemList", "itemListElement": items})

    prod = post.get("product")
    if prod:
        if not prod.get("name"):
            fails.append("product.name is required")
        else:
            visible(prod["name"], "product")
        p = {"@type": "Product", "name": prod.get("name")}
        for k, sk in (("image", "image"), ("url", "url")):
            if prod.get(k):
                p[sk] = prod[k]
        if prod.get("brand"):
            p["brand"] = {"@type": "Brand", "name": prod["brand"]}
        if prod.get("price") not in (None, ""):
            if not re.match(r"^\d+(\.\d{1,2})?$", str(prod["price"])):
                fails.append("product.price must be a plain number like 49.00")
            if not re.match(r"^[A-Z]{3}$", str(prod.get("currency", ""))):
                fails.append("product.currency must be a 3-letter code like USD")
            av = prod.get("availability", "InStock")
            if av not in AVAIL:
                fails.append("product.availability must be one of %s" % ", ".join(AVAIL))
            p["offers"] = {"@type": "Offer", "price": str(prod["price"]),
                           "priceCurrency": prod.get("currency"),
                           "availability": "https://schema.org/" + av}
            if prod.get("url"):
                p["offers"]["url"] = prod["url"]
            warns.append("a price in markup goes stale like a price in text; the product page's "
                         "own markup is the better home for offers")
        r = prod.get("rating")
        if r:
            if not r.get("source"):
                fails.append("product.rating needs a source (the review app or export it comes "
                             "from). Ratings without a source are left out")
            else:
                try:
                    val, cnt = float(r["value"]), int(r["count"])
                except (KeyError, TypeError, ValueError):
                    fails.append("product.rating needs a numeric value and count")
                else:
                    if not (0 < val <= 5) or cnt < 1:
                        fails.append("product.rating value must be above 0 and at most 5, and count at least 1")
                    p["aggregateRating"] = {"@type": "AggregateRating", "ratingValue": str(val),
                                            "reviewCount": str(cnt)}
        graph.append(p)

    faq = post.get("faq") or []
    if faq and include_faq:
        warns.append("FAQPage: Google stopped showing FAQ rich results on 7 May 2026. Valid "
                     "markup, no visible result; added because you asked")
        ents = []
        for f in faq:
            visible(f.get("q", ""), "FAQ question")
            visible(re.sub(r"<[^>]+>", "", f.get("a", "")), "FAQ answer")
            ents.append({"@type": "Question", "name": f.get("q"),
                         "acceptedAnswer": {"@type": "Answer", "text": f.get("a")}})
        graph.append({"@type": "FAQPage", "mainEntity": ents})
    elif faq:
        warns.append("faq given but not added (pass --include-faq to add FAQPage anyway)")
    out = {"@context": "https://schema.org", "@graph": graph}
    return out, fails, warns


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--post", required=True)
    ap.add_argument("--body", required=True)
    ap.add_argument("--out")
    ap.add_argument("--include-faq", action="store_true")
    a = ap.parse_args(argv)
    try:
        with io.open(a.post, encoding="utf-8-sig") as f:
            post = json.load(f)
        with io.open(a.body, encoding="utf-8-sig") as f:
            body = f.read()
    except (OSError, IOError, ValueError) as e:
        print("ERROR: %s" % e, file=sys.stderr)
        return 1
    try:
        data, fails, warns = build(post, body, a.include_faq)
    except (ValueError, TypeError, AttributeError) as e:
        print("ERROR: %s" % e, file=sys.stderr)
        return 1
    for w in warns:
        print("WARN %s" % w, file=sys.stderr)
    for f in fails:
        print("FAIL %s" % f)
    if fails:
        print("\nNo schema written. Fix the FAILs and run again.")
        return 2
    tag = ('<script type="application/ld+json">\n%s\n</script>\n'
           % json.dumps(data, indent=2, ensure_ascii=False).replace("</", "<\\/"))
    if a.out:
        try:
            with io.open(a.out, "w", encoding="utf-8") as f:
                f.write(tag)
        except (OSError, IOError) as e:
            print("ERROR: cannot write %s: %s" % (a.out, e), file=sys.stderr)
            return 1
        print("Wrote %s (%s)" % (a.out, ", ".join(g["@type"] for g in data["@graph"])))
    else:
        sys.stdout.write(tag)
    return 0


if __name__ == "__main__":
    sys.exit(main())
