#!/usr/bin/env python3
"""publish_payload.py: build and check the Shopify Admin GraphQL payload for an article.

Usage:
  python3 publish_payload.py build --meta article-meta.json --body body.html --out payload.json
          [--update gid://shopify/Article/123] [--publish] [--allow-handle-change]
  python3 publish_payload.py cart-link gid://shopify/ProductVariant/4567 [--qty 2] [--buy-now]

build writes {"query": ..., "variables": ...} for articleCreate (or articleUpdate with
--update), always including the SEO title and description metafields (global.title_tag and
global.description_tag). Without them many themes fall back to the opening body text for the
meta description. New articles are drafts unless you pass --publish.

The script never calls Shopify. Run the payload through the Shopify connector, the Admin API
or the GraphiQL app yourself, one mutation at a time, and read userErrors in the response.
Exit codes: 0 = payload written, 2 = the meta or body breaks a rule, 1 = bad input.
"""
import argparse
import io
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo_html  # noqa: E402

CREATE = """mutation ArticleCreate($article: ArticleCreateInput!) {
  articleCreate(article: $article) {
    article { id handle title isPublished publishedAt }
    userErrors { field message code }
  }
}"""

UPDATE = """mutation ArticleUpdate($id: ID!, $article: ArticleUpdateInput!) {
  articleUpdate(id: $id, article: $article) {
    article { id handle title isPublished publishedAt }
    userErrors { field message code }
  }
}"""

GID = re.compile(r"gid://shopify/(\w+)/(\d+)\Z")
HANDLE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")
DASHES = re.compile("[\u2014\u2013]|(?<!-)--(?!-)")


def check_meta(meta, body, update):
    """Return (fails, warns) lists of strings."""
    fails, warns = [], []
    title = str(meta.get("title", "")).strip()
    if not title and not update:
        fails.append("title is required")
    if not update:
        m = GID.match(str(meta.get("blog_id", "")))
        if not m or m.group(1) != "Blog":
            fails.append("blog_id must look like gid://shopify/Blog/123456")
        if not str(meta.get("author", "")).strip():
            fails.append("author is required by articleCreate; use the real person or team name")
    handle = meta.get("handle")
    if handle is not None and not HANDLE.match(str(handle)):
        fails.append("handle %r: use lowercase words joined by single hyphens" % handle)
    elif handle and len(str(handle)) > 80:
        warns.append("handle is %d characters; shorter URLs read better" % len(str(handle)))
    st = str(meta.get("seo_title", "")).strip()
    sd = str(meta.get("seo_description", "")).strip()
    if not st:
        fails.append("seo_title is required (it becomes global.title_tag)")
    elif len(st) > 70:
        fails.append("seo_title is %d characters; Google cuts titles around 60" % len(st))
    elif len(st) > 60:
        warns.append("seo_title is %d characters; aim for 60 or fewer" % len(st))
    if not sd:
        fails.append("seo_description is required (it becomes global.description_tag)")
    elif len(sd) > 170:
        fails.append("seo_description is %d characters; keep it to about 150 to 160" % len(sd))
    elif len(sd) < 110:
        warns.append("seo_description is %d characters; 140 to 160 gives a full snippet" % len(sd))
    if sd.endswith("?"):
        warns.append("seo_description ends in a question; write it as the direct answer")
    for k in ("title", "seo_title", "seo_description", "summary", "image_alt"):
        if DASHES.search(str(meta.get(k, ""))):
            fails.append("%s contains a dash character; rewrite with a comma, colon or full stop" % k)
    if meta.get("image_url") and not str(meta["image_url"]).startswith("https://"):
        fails.append("image_url must be https")
    if meta.get("image_url") and not str(meta.get("image_alt", "")).strip():
        fails.append("image_alt is required when image_url is set")
    tags = meta.get("tags", [])
    if not isinstance(tags, list) or not all(isinstance(t, str) for t in tags):
        fails.append("tags must be a list of strings")
    if body is not None:
        doc = geo_html.parse(body)
        order = [t for t, _, _ in doc.order if t not in ("style", "script", "link", "meta")]
        if not order or order[0] != "p":
            fails.append("body must open with a <p> holding the direct answer")
        size = len(body.encode("utf-8"))
        if size > 40 * 1024:
            warns.append("body is %.1f KB; keep it under about 40 KB" % (size / 1024.0))
        if re.search(r"\{\{|\{%", body):
            fails.append("body contains Liquid ({{ or {%), which Shopify prints as text in articles")
    return fails, warns


def build(meta, body, update_id=None, publish=False, allow_handle_change=False):
    fails, warns = check_meta(meta, body, bool(update_id))
    if update_id:
        m = GID.match(update_id)
        if not m or m.group(1) != "Article":
            fails.append("--update needs an article GID like gid://shopify/Article/123")
        if meta.get("handle") and not allow_handle_change:
            fails.append("handle given on an update. Changing a live article's handle changes its "
                         "URL; drop it, or pass --allow-handle-change to change it with a redirect")
    if fails:
        return None, fails, warns
    art = {}
    if not update_id:
        art["blogId"] = meta["blog_id"]
    if meta.get("title"):
        art["title"] = str(meta["title"]).strip()
    if meta.get("handle"):
        art["handle"] = meta["handle"]
        if update_id:
            art["redirectNewHandle"] = True
    if meta.get("author"):
        art["author"] = {"name": str(meta["author"]).strip()}
    if body is not None:
        art["body"] = body
    if meta.get("summary"):
        art["summary"] = meta["summary"]
    if meta.get("tags"):
        art["tags"] = meta["tags"]
    if meta.get("image_url"):
        art["image"] = {"url": meta["image_url"], "altText": meta["image_alt"]}
    if not update_id or publish:
        art["isPublished"] = bool(publish)
    art["metafields"] = [
        {"namespace": "global", "key": "title_tag", "type": "single_line_text_field",
         "value": str(meta["seo_title"]).strip()},
        {"namespace": "global", "key": "description_tag", "type": "single_line_text_field",
         "value": str(meta["seo_description"]).strip()},
    ]
    if update_id:
        payload = {"query": UPDATE, "variables": {"id": update_id, "article": art}}
    else:
        payload = {"query": CREATE, "variables": {"article": art}}
    return payload, fails, warns


def cart_link(gid, qty=1, buy_now=False):
    """Zero-JavaScript cart link. Default: /cart/add, which adds to the shopper's existing cart
    and shows the cart. buy_now: a cart permalink, which replaces the cart and opens checkout."""
    m = GID.match(str(gid))
    if m and m.group(1) == "ProductVariant":
        vid = m.group(2)
    elif str(gid).isdigit():
        vid = str(gid)
    else:
        raise ValueError("give a variant GID like gid://shopify/ProductVariant/123 or its number")
    if int(vid) < 1:
        raise ValueError("variant id must be a positive number")
    if int(qty) < 1:
        raise ValueError("quantity must be 1 or more")
    if buy_now:
        return "/cart/%s:%d" % (vid, int(qty))
    return "/cart/add?id=%s&quantity=%d" % (vid, int(qty))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd")
    b = sub.add_parser("build", help="build the articleCreate or articleUpdate payload")
    b.add_argument("--meta", required=True)
    b.add_argument("--body", help="body HTML (optional on --update if only meta changes)")
    b.add_argument("--out", required=True)
    b.add_argument("--update", help="article GID to update instead of create")
    b.add_argument("--publish", action="store_true", help="publish now (default: draft)")
    b.add_argument("--allow-handle-change", action="store_true")
    c = sub.add_parser("cart-link", help="zero-JavaScript add-to-cart link for a variant")
    c.add_argument("variant")
    c.add_argument("--qty", type=int, default=1)
    c.add_argument("--buy-now", action="store_true",
                   help="cart permalink instead: replaces the shopper's cart and opens checkout")
    a = ap.parse_args(argv)
    if a.cmd == "cart-link":
        try:
            print(cart_link(a.variant, a.qty, a.buy_now))
            if a.buy_now:
                print("Note: this link replaces whatever is in the shopper's cart and opens "
                      "checkout. Label the button 'Buy now', not 'Add to cart'.", file=sys.stderr)
        except ValueError as e:
            print("ERROR: %s" % e, file=sys.stderr)
            return 1
        return 0
    if a.cmd != "build":
        ap.print_help()
        return 1
    try:
        with io.open(a.meta, encoding="utf-8-sig") as f:
            meta = json.load(f)
        body = None
        if a.body:
            with io.open(a.body, encoding="utf-8-sig") as f:
                body = f.read()
    except (OSError, IOError, ValueError) as e:
        print("ERROR: %s" % e, file=sys.stderr)
        return 1
    if not isinstance(meta, dict):
        print("ERROR: %s must hold a JSON object" % a.meta, file=sys.stderr)
        return 1
    if body is None and not a.update:
        print("ERROR: --body is required when creating an article", file=sys.stderr)
        return 1
    payload, fails, warns = build(meta, body, a.update, a.publish, a.allow_handle_change)
    for w in warns:
        print("WARN %s" % w)
    for f in fails:
        print("FAIL %s" % f)
    if fails:
        print("\nNo payload written. Fix the FAILs and run again.")
        return 2
    try:
        with io.open(a.out, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2, ensure_ascii=False)
    except (OSError, IOError) as e:
        print("ERROR: cannot write %s: %s" % (a.out, e), file=sys.stderr)
        return 1
    state = "update" if a.update else ("create, published" if a.publish else "create, draft")
    print("Wrote %s (%s). Send it as one mutation and check userErrors is empty." % (a.out, state))
    return 0


if __name__ == "__main__":
    sys.exit(main())
