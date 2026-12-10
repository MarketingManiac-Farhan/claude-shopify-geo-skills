#!/usr/bin/env python3
"""Tests for the scripts in this repo. Run: python3 tests/test_scripts.py"""
import filecmp
import io
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = os.path.join(ROOT, "skills")
A = os.path.join(S, "shopify-geo-article", "scripts")
E = os.path.join(S, "ecommerce-content-engine", "scripts")
EX = os.path.join(ROOT, "examples")
LINT = os.path.join(A, "geo_lint.py")
WID = os.path.join(A, "widgets.py")
PUB = os.path.join(A, "publish_payload.py")
VER = os.path.join(A, "verify_live.py")
PICK = os.path.join(E, "style_picker.py")
SCH = os.path.join(E, "schema_build.py")
REF = os.path.join(E, "refresh_finder.py")
PROFILE = os.path.join(EX, "store-profile.json")
sys.path.insert(0, A)
import geo_lint  # noqa: E402
import widgets  # noqa: E402
import publish_payload  # noqa: E402


def run(*args):
    p = subprocess.run([sys.executable] + list(args), stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE, universal_newlines=True)
    return p.returncode, p.stdout + p.stderr


def tmp(text, suffix=".html"):
    f = tempfile.NamedTemporaryFile("w", suffix=suffix, delete=False, encoding="utf-8")
    f.write(text)
    f.close()
    return f.name


GOOD_OPEN = ("<p>Yes, you can use soap on cast iron: a few drops of dish soap will not strip a "
             "seasoned pan, and drying it at once matters more.</p>\n")


def lint(html, **kw):
    prof = {"store_domains": ["shop.example"]}
    prof.update(kw.pop("profile", {}))
    return geo_lint.lint(html, prof, kw.pop("mode", "article"),
                         json.load(open(geo_lint.DEFAULT_PHRASES)), kw.pop("allow", ()))


def msgs(rep, level="FAIL"):
    return "\n".join(m for l, _, m in rep.items if l == level)


# --- geo_lint -------------------------------------------------------------

def test_example_article_passes():
    code, out = run(LINT, os.path.join(EX, "body.html"), "--profile", PROFILE)
    assert code == 0 and "PASS" in out, out


def test_before_draft_fails_on_key_rules():
    code, out = run(LINT, os.path.join(EX, "body-before.html"), "--profile", PROFILE)
    assert code == 2, out
    for needle in ("body opens with <nav>", "em dash", "'delve'", "Liquid", "TikTok",
                   "only in JSON-LD", "no visible text summary", "back-reference",
                   "image without alt", "0 interactive components"):
        assert needle in out, needle + "\n" + out


def test_widget_first_body_fails_and_style_first_is_fine():
    r = lint('<div data-geo="accordion"><details><summary>x</summary><p>y</p></details></div>' + GOOD_OPEN)
    assert "body opens with <div>" in msgs(r)
    r = lint("<style>.a{color:red}</style>\n" + GOOD_OPEN)
    assert "body opens" not in msgs(r)


def test_loose_text_is_checked():
    r = lint(GOOD_OPEN + "<div>Soap is fine \u2014 mostly!</div>")
    assert "em dash" in msgs(r) and "exclamation" in msgs(r, "WARN")


def test_backref_and_allow():
    html = GOOD_OPEN + "<h2>Why?</h2><p>As mentioned above, it is fine.</p>"
    assert "back-reference" in msgs(lint(html))
    assert "back-reference" not in msgs(lint(html, allow=["as mentioned above"]))


def test_jsonld_must_be_visible_and_faq_warns():
    ld = ('<script type="application/ld+json">{"@type":"FAQPage","mainEntity":[{"@type":"Question",'
          '"name":"Can you soak cast iron?","acceptedAnswer":{"@type":"Answer","text":"No, it rusts."}}]}</script>')
    r = lint(GOOD_OPEN + ld)
    assert "only in JSON-LD" in msgs(r) and "FAQPage" in msgs(r, "WARN")
    r = lint(GOOD_OPEN + "<p><strong>Can you soak cast iron?</strong> No, it rusts.</p>" + ld)
    assert "only in JSON-LD" not in msgs(r)
    r = lint(GOOD_OPEN + '<script type="application/ld+json">{broken</script>')
    assert "invalid JSON-LD" in msgs(r)


def test_scripts_and_handlers_fail():
    r = lint(GOOD_OPEN + '<script>alert(1)</script><button onclick="x()">Go</button>')
    assert "<script> in the article body" in msgs(r) and "onclick" in msgs(r)


def test_video_rules():
    frame = ('<iframe src="https://www.youtube.com/embed/abcdefghijk?modestbranding=1" '
             'title="t" loading="lazy"></iframe>')
    r = lint(GOOD_OPEN + frame)
    assert "no visible text summary" in msgs(r)
    w = msgs(r, "WARN")
    assert "nocookie" in w and "modestbranding" in w
    r = lint(GOOD_OPEN + frame + "<ul><li>One claim.</li><li>Two claim.</li><li>Three claim.</li></ul>")
    assert "no visible text summary" not in msgs(r)
    r = lint(GOOD_OPEN, profile={"require_video": True})
    assert "no video" in msgs(r)


def test_links_counts_and_cart_format():
    html = (GOOD_OPEN + '<h2>How?</h2><p>See <a href="https://shop.example/products/pan">the pan</a> '
            'and <a href="/cart/abc">buy</a> and <a href="https://lodgecastiron.com/x">Lodge</a>.</p>')
    r = lint(html)
    assert "neither /cart/add" in msgs(r)
    assert "1 outside" in msgs(r, "INFO")
    r = lint(GOOD_OPEN + '<p><a href="/cart/12:1">Add to cart</a> <a href="/cart/add?id=12&amp;quantity=1">Add</a></p>')
    assert "replaces the shopper's cart" in msgs(r, "WARN") and "neither" not in msgs(r)
    r = lint(GOOD_OPEN + "<h2>How?</h2><p>No products here at all, just words.</p>")
    assert "0 product links" in msgs(r)


def test_anchor_targets_and_duplicate_ids():
    r = lint(GOOD_OPEN + '<a href="#nope">x</a><h2 id="a">A?</h2><h2 id="a">B?</h2>')
    f = msgs(r)
    assert "#nope points to no element" in f and "duplicate id 'a'" in f


def test_components_counted_from_raw_html():
    html = GOOD_OPEN + ("<details><summary>a</summary><p>b</p></details>"
                        "<details><summary>c</summary><p>d</p></details><table><tr><td>x</td></tr></table>")
    r = lint(html)
    assert "interactive components: 2" in msgs(r, "INFO")


def test_stripe_css_and_price_warn():
    r = lint('<style>.x{border-left:4px solid red}</style>' + GOOD_OPEN + "<p>It costs $89.99 today.</p>")
    w = msgs(r, "WARN")
    assert "stripe" in w and "$89.99" in w
    assert "$40" not in msgs(lint(GOOD_OPEN + "<p>From $40 at most shops.</p>"), "WARN")


def test_store_banned_phrase_fails():
    r = lint(GOOD_OPEN + "<p>Backed by a lifetime guarantee.</p>",
             profile={"banned_phrases": ["lifetime guarantee"]})
    assert "lifetime guarantee" in msgs(r)


def test_advertorial_mode():
    page = "<p>A new skillet is changing how home cooks sear steak, and here is why.</p><script>var d=new Date();d.getMonth()</script>"
    r = lint(page, mode="advertorial")
    f = msgs(r)
    assert "no 'Advertisement' label" in f and "self-updating date" in f and "disclosure" in f
    ok = ("<p>Advertisement. A new skillet is changing how home cooks sear steak at home.</p>"
          "<p>This is a paid advertisement from Ironbark Skillet Co.</p>")
    assert not lint(ok, mode="advertorial").fails


def test_lint_bad_input_exit_1():
    code, _ = run(LINT, "/no/such/file.html")
    assert code == 1
    code, _ = run(LINT, os.path.join(EX, "body.html"), "--profile", tmp("{bad", ".json"))
    assert code == 1


# --- widgets --------------------------------------------------------------

def spec(*blocks):
    return {"blocks": [{"type": "html", "html": GOOD_OPEN}] + list(blocks)}


def test_widgets_all_types_render_and_lint_clean_structure():
    s = spec(
        {"type": "jump", "links": [{"href": "#q1", "label": "One"}, {"href": "#quick-answers", "label": "Two"}]},
        {"type": "html", "html": '<h2 id="q1">What is it?</h2><p>' + "word " * 45 + "</p>"},
        {"type": "tabs", "title": "T", "tabs": [{"label": "A", "text": "a"}, {"label": "B", "text": "b"}]},
        {"type": "quiz", "title": "Q", "items": ["one", "two", "three"],
         "bands": [{"range": "0 to 1", "verdict": "fine"}, {"range": "2 to 3", "verdict": "act"}]},
        {"type": "video", "youtube_id": "abcdefghijk", "title": "Expert", "caption": "c",
         "summary": ["Claim one.", "Claim two.", "Claim three."]},
        {"type": "download", "title": "Chart", "text": "t", "url": "https://cdn.shopify.com/x-v1.pdf"},
        {"type": "product", "name": "Pan", "url": "/products/pan", "image": "https://cdn.shopify.com/p.jpg",
         "alt": "pan", "text": "Good pan. Not a non-stick pan.", "variant_id": "gid://shopify/ProductVariant/12"},
        {"type": "answers", "items": [{"q": "A?", "a": "a"}, {"q": "B?", "a": "b"}, {"q": "C?", "a": "c"}]},
        {"type": "author", "text": "Written by Maya.", "reviewed": "December 2026"})
    html, kinds = widgets.render(s)
    assert html.index("<p>Yes") < html.index("<style>") < html.index('data-geo="jump"')
    assert "/cart/add?id=12&amp;quantity=1" in html and "width=400" in html and "youtube-nocookie.com/embed/abcdefghijk" in html
    assert '#q1-tabs' not in html and 'id="quick-answers"' in html
    r = lint(html)
    f = msgs(r)
    assert "body opens" not in f and "points to no element" not in f and "summary" not in f, f
    assert "radio inputs hidden" not in msgs(r, "WARN")


def test_widgets_inner_parts_are_not_boxed_inside_cards():
    # A bordered, rounded box inside a bordered card reads as a templated, AI-made layout.
    # Inside a card, accordion rows and tree answers are divided by hairlines only.
    import re
    for key, sel in (("accordion", ".geo-acc details{"), ("tree", ".geo-br{"),
                     ("quiz", ".geo-quiz label{"), ("quiz", ".geo-bands li{")):
        css = widgets.CSS[key]
        rule = css[css.index(sel):css.index("}", css.index(sel))]
        # Resets (border:0, radius 0, background none) are allowed and needed against theme styles.
        assert not re.search(r"background:(?!none|transparent)", rule), rule
        assert not re.search(r"border-radius:(?!0)", rule), rule
        assert not re.search(r"(?<![-\w])border:\s*(?!0)", rule), rule
    assert "details+details{border-top" in widgets.CSS["accordion"]
    assert "@supports not selector(:has(*)){.geo-br:not(:target){display:block}}" in widgets.CSS["tree"]


def test_widgets_escape_text_but_allow_html_fields():
    html, _ = widgets.render(spec({"type": "accordion", "title": "<b>T</b>", "items": [
        {"q": "a<b", "a": "x"}, {"q": "c", "a_html": "<a href=\"/x\">y</a>"}]}))
    assert "a&lt;b" in html and "&lt;b&gt;T" in html and '<a href="/x">y</a>' in html


def test_widgets_reject_bad_specs():
    bad = [
        {"blocks": [{"type": "accordion", "title": "t", "items": [{"q": "a", "a": "b"}, {"q": "c", "a": "d"}]}]},
        spec({"type": "nope"}),
        spec({"type": "video", "youtube_id": "short", "title": "t", "caption": "c", "summary": ["a", "b", "c"]}),
        spec({"type": "product", "name": "p", "url": "javascript:alert(1)", "text": "t"}),
        spec({"type": "jump", "links": [{"href": "/x", "label": "a"}, {"href": "#b", "label": "b"}]}),
        spec({"type": "compare", "caption": "c", "columns": ["a", "b"], "rows": [["only one"]]}),
        {"theme": {"accent": "red;}</style><script>"}, "blocks": [{"type": "html", "html": GOOD_OPEN}]},
    ]
    for s in bad:
        try:
            widgets.render(s)
        except widgets.SpecError:
            continue
        raise AssertionError("accepted bad spec: %r" % s)


def test_widgets_cli():
    out = tmp("", ".html")
    code, msg = run(WID, os.path.join(EX, "article.json"), "--out", out)
    assert code == 0 and "widgets:" in msg
    assert open(out, encoding="utf-8").read() == open(os.path.join(EX, "body.html"), encoding="utf-8").read()
    code, _ = run(WID, "--list")
    assert code == 0


# --- publish_payload / verify_live ----------------------------------------

META = {"blog_id": "gid://shopify/Blog/1", "title": "Can you use soap on cast iron?",
        "author": "Maya Okafor", "seo_title": "Can You Use Soap on Cast Iron?",
        "seo_description": "Yes. A few drops of dish soap will not strip seasoning on cast iron. "
                           "Soaking and drip-drying cause the rust. Here is how to wash it."}


def test_payload_create_is_draft_with_metafields():
    p, fails, _ = publish_payload.build(dict(META), GOOD_OPEN)
    assert not fails
    art = p["variables"]["article"]
    assert art["isPublished"] is False and art["author"] == {"name": "Maya Okafor"}
    keys = sorted(m["key"] for m in art["metafields"])
    assert keys == ["description_tag", "title_tag"] and "articleCreate" in p["query"]


def test_payload_rules():
    m = dict(META, seo_description="", handle="Bad Handle")
    _, fails, _ = publish_payload.build(m, "<div>x</div>")
    j = " ".join(fails)
    assert "seo_description is required" in j and "handle" in j and "open with a <p>" in j
    _, fails, _ = publish_payload.build(dict(META, title="Soap \u2014 yes"), GOOD_OPEN)
    assert any("dash" in f for f in fails)
    _, fails, _ = publish_payload.build(dict(META, handle="new-handle"), GOOD_OPEN,
                                        "gid://shopify/Article/5")
    assert any("changes its URL" in f for f in fails)
    p, fails, _ = publish_payload.build(dict(META, handle="new-handle"), GOOD_OPEN,
                                        "gid://shopify/Article/5", allow_handle_change=True)
    assert not fails and p["variables"]["article"]["redirectNewHandle"] is True
    assert "isPublished" not in p["variables"]["article"]


def test_cart_link():
    assert publish_payload.cart_link("gid://shopify/ProductVariant/99", 2) == "/cart/add?id=99&quantity=2"
    assert publish_payload.cart_link("99", 2, buy_now=True) == "/cart/99:2"
    for bad in ("gid://shopify/Product/99", "abc"):
        try:
            publish_payload.cart_link(bad)
        except ValueError:
            continue
        raise AssertionError(bad)


def test_verify_live_examples():
    pay = os.path.join(EX, "payload.json")
    code, out = run(VER, "--live", os.path.join(EX, "live", "page-good.html"), "--payload", pay)
    assert code == 0 and "matches the payload" in out, out
    code, out = run(VER, "--live", os.path.join(EX, "live", "page-bad.html"), "--payload", pay)
    assert code == 2 and "not the description_tag" in out and "escaped widget markup" in out, out
    code, _ = run(VER, "--live", os.path.join(EX, "body.html"), "--payload", pay)
    assert code == 1


# --- ecommerce-content-engine ---------------------------------------------

def test_style_picker():
    sys.path.insert(0, E)
    import style_picker
    p = style_picker.pick
    assert p("buy cast iron skillet")["intent"] == "transactional"
    assert p("cast iron vs carbon steel")["style"] == "4. Comparison"
    assert p("best cast iron skillet")["style"] == "4. Comparison"
    assert p("best ways to clean cast iron")["style"] == "1. Listicle"
    assert p("how to season cast iron")["style"] == "2. How-to"
    assert p("how to season cast iron on gas or electric")["style"] == "2. How-to"
    assert p("why is my cast iron sticky")["style"].startswith("7.")
    assert p("can you use soap on cast iron")["style"] == "5. Question / answer"
    assert p("ironbark skillet care", brand="Ironbark")["intent"].startswith("navigational")
    assert p("kenji method", experts=["Kenji"])["style"] == "3. Authority"
    code, out = run(PICK, "complete guide to cast iron care")
    assert code == 0 and "6. Pillar guide" in out


def test_schema_build():
    code, out = run(SCH, "--post", os.path.join(EX, "post.json"), "--body", os.path.join(EX, "body.html"))
    assert code == 0 and "BreadcrumbList" in out and '"@type": "FAQPage"' not in out and '"@graph"' in out, out
    p = subprocess.run([sys.executable, SCH, "--post", os.path.join(EX, "post.json"), "--body", os.path.join(EX, "body.html")],
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
    assert p.stdout == io.open(os.path.join(EX, "schema.html"), encoding="utf-8").read(), "schema.html is stale"
    assert "WARN" in p.stderr and "WARN" not in p.stdout
    sys.path.insert(0, E)
    import schema_build
    body = open(os.path.join(EX, "body.html"), encoding="utf-8").read()
    post = json.load(open(os.path.join(EX, "post.json")))
    out, fails, _ = schema_build.build(dict(post, author={"name": "Nobody Here"}), body)
    assert any("author" in f for f in fails)
    prod = {"name": "Ironbark Chainmail Scrubber", "rating": {"value": 4.8, "count": 10}}
    _, fails, _ = schema_build.build(dict(post, product=prod), body)
    assert any("source" in f for f in fails)
    out, fails, warns = schema_build.build(post, body, include_faq=True)
    assert not fails and any(g["@type"] == "FAQPage" for g in out["@graph"])
    _, fails, _ = schema_build.build(dict(post, date_modified="2026-01-01"), body)
    assert any("earlier" in f for f in fails)


def test_refresh_finder():
    out = tmp("", ".md")
    code, msg = run(REF, "--queries", os.path.join(EX, "gsc", "page-queries-compare.csv"),
                    "--article", os.path.join(EX, "body.html"), "--brand", "ironbark", "--out", out)
    assert code == 0, msg
    md = open(out, encoding="utf-8").read()
    assert "**how to clean cast iron after cooking steak**" in md and "Missing: steak" in md
    assert "SLIPPING" in md and "5.2 to 8.9" in md
    assert "can you put cast iron in the dishwasher** (1,240" in md
    single = tmp("Top queries,Clicks,Impressions,CTR,Position\nsteel wool on cast iron,1,300,0.3%,9.0\n", ".csv")
    code, msg = run(REF, "--queries", single, "--article", os.path.join(EX, "body.html"))
    assert code == 0 and "PROMOTE" in msg and "SLIPPING" not in msg, msg


def test_shared_modules_identical():
    assert filecmp.cmp(os.path.join(A, "geo_html.py"), os.path.join(E, "geo_html.py"), shallow=False)
    assert filecmp.cmp(os.path.join(S, "shopify-geo-article", "references", "store-profile-template.json"),
                       os.path.join(S, "ecommerce-content-engine", "references", "store-profile-template.json"),
                       shallow=False)


def test_no_literal_dashes_in_shipped_text():
    for root, _, files in os.walk(ROOT):
        if ".git" in root or "dist" in root:
            continue
        for f in files:
            if f.endswith((".py", ".md", ".json")) and f != "body-before.html":
                text = open(os.path.join(root, f), encoding="utf-8").read()
                assert "\u2014" not in text, os.path.join(root, f)


# --- regressions from the review panel ------------------------------------

def test_svg_title_does_not_replace_page_title():
    import geo_html
    d = geo_html.parse("<html><head><title>Real</title></head><body><svg><title>Visa</title></svg></body></html>")
    assert d.title == "Real"


def test_inline_markup_keeps_text_together():
    import geo_html
    d = geo_html.parse("<p><strong>Yes</strong>, soap is fine.</p><p>Next</p>")
    assert d.text == "Yes, soap is fine. Next"
    ld = ('<script type="application/ld+json">{"@type":"FAQPage","mainEntity":{"@type":"Question",'
          '"name":"Is soap fine?","acceptedAnswer":{"@type":"Answer","text":"Yes, soap is fine."}}}</script>')
    f = msgs(lint(GOOD_OPEN + "<p><strong>Is soap fine?</strong> <em>Yes</em>, soap is fine.</p>" + ld))
    assert "only in JSON-LD" not in f, f
    f = msgs(lint(GOOD_OPEN + ld))
    assert "Is soap fine?" in f, f
    r = lint(GOOD_OPEN + '<script type="application/ld+json">{"@type":["FAQPage",3],"mainEntity":[]}</script>')
    assert "FAQPage" in msgs(r, "WARN")
    assert "@graph is not a list" in msgs(lint(GOOD_OPEN + '<script type="application/ld+json">{"@graph":5}</script>'))


def test_separate_accordions_count_separately():
    acc = "<details><summary>a</summary><p>b</p></details><details><summary>c</summary><p>d</p></details>"
    r = lint(GOOD_OPEN + "<h2>One?</h2><p>x</p>" + acc + "<h2>Two?</h2><p>y</p>" + acc)
    assert "interactive components: 2" in msgs(r, "INFO"), msgs(r, "INFO")


def test_video_summary_must_be_in_same_section():
    frame = '<iframe src="https://www.youtube-nocookie.com/embed/abcdefghijk" title="t" loading="lazy"></iframe>'
    r = lint(GOOD_OPEN + frame + "<h2>Next?</h2><ul><li>a b c</li><li>d e f</li><li>g h i</li></ul>")
    assert "no visible text summary" in msgs(r)


def test_inline_code_is_exempt_from_dash_rules():
    r = lint(GOOD_OPEN + "<p>Run <code>ls --all</code> to list files.</p>")
    assert "double hyphen" not in msgs(r)
    r = lint(GOOD_OPEN + "<p>Run it -- then wait.</p>")
    assert "double hyphen" in msgs(r)


def test_widgets_ignore_injected_css_and_escape_aria():
    html, _ = widgets.render(spec({"type": "steps", "_css": "</style><script>x</script>",
                                   "items": [{"title": "a", "text": "b"}, {"title": "c", "text": "d"}]},
                                  {"type": "jump", "title_html": 'Pick "yours"',
                                   "links": [{"href": "#a", "label": "a"}, {"href": "#b", "label": "b"}]}))
    assert "<script>" not in html and 'aria-label="Pick &quot;yours&quot;"' in html
    s = spec({"type": "tree", "title": "t", "question": "q",
              "branches": [{"label": "a", "answer": "b"}, {"label": "c", "answer": "d"}]})
    widgets.render(s)
    assert "_css" not in s["blocks"][1]


def test_bad_json_types_exit_1_not_traceback():
    cases = [
        (WID, [tmp('{"blocks":[{"type":"html","html":"<p>a</p>"},{"type":"accordion","title":"t","items":["a","b"]}]}', ".json")]),
        (WID, [tmp('{"theme":5,"blocks":[{"type":"html","html":"<p>a</p>"}]}', ".json")]),
        (WID, [tmp('{"blocks":[]}', ".json")]),
        (LINT, [os.path.join(EX, "body.html"), "--profile", tmp('["x"]', ".json")]),
        (LINT, [os.path.join(EX, "body.html"), "--profile", tmp('{"min_components":"2"}', ".json")]),
        (LINT, [os.path.join(EX, "body.html"), "--phrases", tmp('{"fail":["x"]}', ".json")]),
        (VER, ["--live", os.path.join(EX, "live", "page-good.html"), "--payload", tmp("[]", ".json")]),
        (PUB, ["build", "--meta", tmp("[]", ".json"), "--body", os.path.join(EX, "body.html"), "--out", tmp("", ".json")]),
        (SCH, ["--post", tmp('{"url":"https://a.example/x","headline":"h","date_published":"2026-01-01","author":"Jane"}', ".json"),
               "--body", os.path.join(EX, "body.html")]),
        (SCH, ["--post", tmp("[]", ".json"), "--body", os.path.join(EX, "body.html")]),
        (WID, [os.path.join(EX, "article.json"), "--out", "/no/such/dir/x.html"]),
    ]
    for script, args in cases:
        code, out = run(script, *args)
        assert code == 1 and "Traceback" not in out, (script, args, out)
    p, fails, _ = publish_payload.build(dict(META, title=12345), GOOD_OPEN)
    assert not fails and p["variables"]["article"]["title"] == "12345"


def test_verify_live_without_description_tag_fails():
    pay = json.load(open(os.path.join(EX, "payload.json")))
    pay["variables"]["article"]["metafields"] = []
    code, out = run(VER, "--live", os.path.join(EX, "live", "page-good.html"), "--payload", tmp(json.dumps(pay), ".json"))
    assert code == 2 and "no description_tag" in out


def test_stemmer_and_picker_edge_cases():
    sys.path.insert(0, E)
    import refresh_finder
    import style_picker
    assert [refresh_finder.stem(w) for w in ("recipes", "cases", "sizes", "boxes", "glasses")] == \
        ["recipe", "case", "size", "box", "glass"]
    assert style_picker.pick("how to deal with rust on cast iron")["style"] == "2. How-to"
    assert style_picker.pick("is a dutch oven worth the price")["style"] == "4. Comparison"
    assert style_picker.pick("cast iron deals")["intent"] == "transactional"


if __name__ == "__main__":
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_") and callable(f)]
    failed = 0
    for name, fn in tests:
        try:
            fn()
            print("ok   %s" % name)
        except Exception as e:  # noqa: BLE001
            failed += 1
            print("FAIL %s: %s" % (name, e))
    print("\n%d passed, %d failed" % (len(tests) - failed, failed))
    sys.exit(1 if failed else 0)
