#!/usr/bin/env python3
"""geo_lint.py: check a Shopify article body against the AI-citable article standard.

Usage:
  python3 geo_lint.py body.html [--profile store-profile.json] [--mode article|advertorial]
                                [--phrases phrases.json] [--allow "phrase" ...]

Exit codes: 0 = no FAIL findings, 2 = at least one FAIL, 1 = could not run (bad input).
FAIL findings break a rule the skill treats as non-negotiable. WARN findings need a person
to look. The script reads what a crawler that does not run JavaScript reads: the raw HTML.
It cannot tell whether a claim is true; the skill's research and review steps cover that.
"""
import argparse
import io
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo_html  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_PHRASES = os.path.join(HERE, "..", "references", "phrases.json")

DEFAULT_PROFILE = {
    "store_domains": [],
    "banned_phrases": [],
    "min_components": 2,
    "max_components": 4,
    "require_video": False,
    "min_product_links": 1,
    "min_article_links": 2,
    "min_collection_links": 1,
    "body_kb_warn": 40,
}

QUESTION_START = re.compile(
    r"^(how|what|why|when|where|which|who|whose|is|are|can|could|do|does|did|should|will|"
    r"would|was|were|has|have)\b", re.I)
CURRENCY = re.compile(r"(?<![\w])(?:[$\u00a3\u20ac]\s?\d[\d,]*(?:\.\d{2})?|\d[\d,]*(?:\.\d{2})?\s?(?:USD|GBP|EUR|AUD|CAD|PKR))")
LIQUID = re.compile(r"\{\{.*?\}\}|\{%.*?%\}")
PLACEHOLDER = re.compile(r"\b(lorem ipsum|TODO|TBD|PLACEHOLDER|XXX)\b")
DATE = re.compile(r"\b(?:\d{4}-\d{2}-\d{2}|(?:January|February|March|April|May|June|July|August|"
                  r"September|October|November|December) \d{4})\b")
STRIPE = re.compile(r"border-(left|right|top|bottom)(?:-width)?\s*:\s*(\d+(?:\.\d+)?)px", re.I)
CART_ADD = re.compile(r"^/cart/add\?(?:[\w%-]+=[\w%-]*&)*id=\d+(?:&[\w%-]+=[\w%-]*)*$")
CART_PERMALINK = re.compile(r"^/cart/\d+:\d+(?:,\d+:\d+)*(?:\?[^\s]*)?$")
VIDEO_HOSTS = ("youtube.com", "youtube-nocookie.com", "youtu.be", "vimeo.com")


class Report(object):
    def __init__(self):
        self.items = []

    def fail(self, line, msg):
        self.items.append(("FAIL", line, msg))

    def warn(self, line, msg):
        self.items.append(("WARN", line, msg))

    def info(self, msg):
        self.items.append(("INFO", None, msg))

    @property
    def fails(self):
        return [i for i in self.items if i[0] == "FAIL"]

    def render(self):
        out = []
        for level, line, msg in self.items:
            where = ("line %d: " % line) if line else "article: "
            out.append("%s %s%s" % (level, "" if level == "INFO" else where, msg))
        return "\n".join(out)


def phrase_regex(phrase):
    parts = [re.escape(p) for p in phrase.lower().split("*")]
    body = r"[\w'\-]*".join(parts)
    return re.compile(r"(?<![\w'])" + body + r"(?![\w])", re.I)


def load_json(path, what):
    try:
        with io.open(path, encoding="utf-8-sig") as f:
            return json.load(f)
    except (OSError, IOError) as e:
        raise SystemExit("ERROR: cannot read %s %s: %s" % (what, path, e))
    except ValueError as e:
        raise SystemExit("ERROR: %s %s is not valid JSON: %s" % (what, path, e))


def is_internal(href, domains):
    if href.startswith("/") and not href.startswith("//"):
        return True
    m = re.match(r"^(?:https?:)?//([^/]+)", href, re.I)
    if not m:
        return False
    host = m.group(1).lower()
    if host.startswith("www."):
        host = host[4:]
    return any(host == d.lower().lstrip(".").replace("www.", "", 1) for d in domains)


def path_of(href):
    m = re.match(r"^(?:https?:)?//[^/]+(/.*)?$", href, re.I)
    return (m.group(1) or "/") if m else href


def count_components(doc):
    """Interactive widgets: data-geo markers, plus hand-written tables, forms and details runs."""
    kinds = [k for k, _ in doc.data_geo if k in ("accordion", "tree", "tabs", "quiz", "compare",
                                                 "steps")]
    n = len(kinds)
    raw = doc.raw_counts
    if "compare" not in kinds:
        n += raw.get("table", 0)
    if "accordion" not in kinds:
        n += raw.get("details-group", 0)
    if "quiz" not in kinds:
        n += raw.get("form", 0)
    return n, kinds


class Counter(geo_html.Doc):
    """Doc that also counts raw tables, forms and runs of <details>."""

    def __init__(self):
        geo_html.Doc.__init__(self)
        self.raw_counts = {}
        self._prev_sibling = {}   # depth -> tag of the last element closed at that depth

    def handle_starttag(self, tag, attrs):
        depth = len(self.stack)
        for d in [d for d in self._prev_sibling if d > depth]:
            del self._prev_sibling[d]
        if tag in ("table", "form"):
            self.raw_counts[tag] = self.raw_counts.get(tag, 0) + 1
        if tag == "details" and self._prev_sibling.get(depth) != "details":
            self.raw_counts["details-group"] = self.raw_counts.get("details-group", 0) + 1
        if tag in geo_html.VOID or tag == "br":
            self._prev_sibling[depth] = tag
        geo_html.Doc.handle_starttag(self, tag, attrs)

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                self._prev_sibling[i] = tag
                break
        geo_html.Doc.handle_endtag(self, tag)


def parse(html):
    d = Counter()
    d.feed(html)
    d.close()
    return d


def check_phrases(doc, rep, lists, extra, allow):
    allow_re = [phrase_regex(a) for a in allow]
    rules = []
    for cat, items in sorted(lists.get("fail", {}).items()):
        rules += [("FAIL", cat, p) for p in items]
    for cat, items in sorted(lists.get("warn", {}).items()):
        rules += [("WARN", cat, p) for p in items]
    rules += [("FAIL", "store", p) for p in extra]
    rules += [("FAIL", "back-reference", p) for p in lists.get("backref", [])]
    seen = set()
    for b in doc.runs():
        text = b.text
        if not text:
            continue
        for level, cat, phrase in rules:
            rx = phrase_regex(phrase)
            for m in rx.finditer(text):
                hit = m.group(0)
                if any(a.fullmatch(hit) for a in allow_re):
                    continue
                key = (b.line, phrase)
                if key in seen:
                    continue
                seen.add(key)
                if cat == "back-reference":
                    msg = ("back-reference %r: each section must make sense if an AI quotes it "
                           "alone; name the thing again instead" % hit)
                else:
                    msg = "%s phrase (%s): %r" % ("banned" if level == "FAIL" else "check",
                                                   cat, hit)
                (rep.fail if level == "FAIL" else rep.warn)(b.line, msg)


def check_dashes(doc, rep):
    bangs = 0
    for b in doc.runs():
        if "!" in b.text and b.tag not in ("pre",) and bangs < 3:
            bangs += 1
            rep.warn(b.line, "exclamation mark; state the fact plainly")
        if b.inside("pre") or b.tag == "pre":
            continue
        t = b.prose
        if "\u2014" in t:
            rep.fail(b.line, "em dash in text; use a comma, colon, full stop or brackets")
        if re.search(r"(?<!-)--(?!-)", t):
            rep.fail(b.line, "double hyphen used as a dash")
        if re.search(r"\s\u2013\s", t):
            rep.fail(b.line, "spaced en dash used as a dash")
        elif re.search(r"\d\u2013\d", t):
            rep.warn(b.line, "en dash in a number range; write '5 to 10' or '5-10'")


def check_opening(doc, rep, mode):
    order = [(t, l, a) for t, l, a in doc.order if t not in ("style", "script", "link", "meta")]
    if not order:
        rep.fail(1, "body is empty")
        return
    tag, line, attrs = order[0]
    first_block = None
    for b in doc.blocks:
        if b.line >= line and not b.inside("style"):
            first_block = b
            break
    if tag != "p" or attrs.get("data-geo") or not first_block or len(geo_html.words(first_block.text)) < 8:
        rep.fail(line, "body opens with <%s>, not a prose paragraph. With no SEO description or "
                 "summary set, many themes build the meta description from the start of the body, "
                 "and AI answers lift the first sentence. Open with the direct answer in a <p>." % tag)
        return
    if mode == "advertorial":
        return
    first = geo_html.first_sentence(first_block.text)
    n = len(geo_html.words(first))
    if n > 35:
        rep.warn(line, "first sentence is %d words; the direct answer should fit in about 30" % n)
    if first.endswith("?"):
        rep.fail(line, "article opens with a question; open with the answer")


def check_headings(doc, rep, mode):
    hs = doc.headings(("h1", "h2", "h3", "h4", "h5", "h6"))
    if any(h.tag == "h1" for h in hs):
        h = [h for h in hs if h.tag == "h1"][0]
        rep.warn(h.line, "H1 in the body; Shopify themes print the article title as the H1")
    prev = 1
    for h in hs:
        lvl = int(h.tag[1])
        if lvl > prev + 1:
            rep.warn(h.line, "heading jumps from H%d to H%d" % (prev, lvl))
        prev = lvl
    h2 = doc.headings(("h2",))
    if mode == "advertorial":
        return
    if not h2:
        rep.fail(None, "no H2 headings; split the article into sections that each answer one question")
        return
    content = [h for h in h2 if not re.search(r"quick answers|faq|frequently asked|sources|"
                                               r"further reading|keep reading", h.text, re.I)]
    q = [h for h in content if h.text.endswith("?") or QUESTION_START.match(h.text)]
    if content and len(q) < max(1, int(round(len(content) * 0.6))):
        rep.warn(None, "%d of %d section H2s are questions; phrase most H2s the way a person "
                 "asks them" % (len(q), len(content)))
    for s in doc.sections():
        h = s["heading"]
        if not re.search(r"\w", h.text):
            rep.fail(h.line, "empty H2")
            continue
        if re.match(r"^(introduction|intro|overview|conclusion|final thoughts|summary|wrapping up|"
                    r"the bottom line)$", h.text.strip().rstrip(":"), re.I):
            rep.warn(h.line, "H2 %r labels the section instead of asking or answering something" % h.text)
        if h in content:
            paras = [b for b in s["blocks"] if b.tag == "p"]
            if not paras:
                rep.warn(h.line, "H2 %r has no paragraph under it; answer it in prose before any "
                         "widget" % h.text[:60])
                continue
            n = len(geo_html.words(paras[0].text))
            if n < 25:
                rep.warn(paras[0].line, "opening passage under %r is %d words; 40 to 120 words "
                         "quotes cleanly on its own" % (h.text[:50], n))
            elif n > 150:
                rep.warn(paras[0].line, "opening passage under %r is %d words; split it so the "
                         "answer comes first in 40 to 120 words" % (h.text[:50], n))


def check_scripts(doc, rep, mode):
    for s in doc.scripts:
        if s["type"] == "application/ld+json":
            continue
        if "tiktok.com" in s["src"]:
            continue  # reported by check_embeds
        if mode == "advertorial" and re.search(r"Date\(|getMonth|getFullYear", s["text"]):
            rep.fail(s["line"], "script rewrites a date on page load; a self-updating date makes an "
                     "ad look like today's news. Print the real publish date instead")
            continue
        rep.fail(s["line"], "<script> in the article body. AI crawlers fetch JavaScript and do not "
                 "run it, so anything it builds is invisible to them; use the no-JS widgets")
    for attr, tag, line in doc.events:
        rep.fail(line, "inline %s handler on <%s>; JavaScript in the body is not run by AI "
                 "crawlers" % (attr, tag))


def check_embeds(doc, html, rep, profile, mode):
    if re.search(r"tiktok\.com/embed|class=[\"'][^\"']*tiktok-embed", html, re.I):
        rep.fail(None, "TikTok embed: it is a blockquote plus a script, so a crawler sees an empty "
                 "quote. Screenshot it, write the claim as text and link out")
    videos = [f for f in doc.iframes if any(h in f.get("src", "") for h in VIDEO_HOSTS)]
    for f in doc.iframes:
        src = f.get("src", "")
        if not f.get("title"):
            rep.fail(f["line"], "iframe has no title attribute (screen readers announce it)")
        if "youtube.com/embed" in src and "nocookie" not in src:
            rep.warn(f["line"], "use youtube-nocookie.com/embed/ for YouTube embeds")
        if "modestbranding" in src:
            rep.warn(f["line"], "modestbranding is deprecated by YouTube and does nothing; remove it")
        if re.search(r"[?&]autoplay=1", src):
            rep.warn(f["line"], "autoplay on an article video; let the reader choose")
        if f.get("loading") != "lazy":
            rep.warn(f["line"], "iframe without loading=\"lazy\"")
    for f in videos:
        after = []
        for b in doc.blocks[f["block_index"]:f["block_index"] + 12]:
            if b.tag in ("h2", "h3"):
                break
            after.append(b)
        lis = [b for b in after if b.tag == "li"]
        words_after = sum(len(geo_html.words(b.text)) for b in after[:6] if b.tag in ("p", "li"))
        if len(lis) < 3 and words_after < 40:
            rep.fail(f["line"], "video has no visible text summary after it. Crawlers cannot watch "
                     "video; add 3 to 5 standalone bullet points naming the expert")
    if re.search(r"watch the video (to|and) (find out|learn|see)", geo_html.norm(doc.text)):
        rep.fail(None, "'watch the video to find out': put the answer in text")
    if mode == "article" and not videos:
        level = rep.fail if profile.get("require_video") else rep.warn
        level(None, "no video. If an independent expert has a good video on this question, embed "
              "it with a visible text summary")


def check_images(doc, rep):
    for im in doc.images:
        if "alt" not in im:
            rep.fail(im["line"], "image without alt text: %s" % im.get("src", "")[:70])
        elif not im["alt"].strip() and im.get("role") != "presentation":
            rep.warn(im["line"], "empty alt text; fine only for decoration")
        if not (im.get("width") and im.get("height")):
            rep.warn(im["line"], "image without width and height (causes layout shift)")
        if im.get("loading") != "lazy":
            rep.warn(im["line"], "image without loading=\"lazy\"")


def check_links(doc, rep, profile, mode):
    domains = profile.get("store_domains", [])
    products = articles = collections = outbound = 0
    first_product = None
    h2 = doc.headings(("h2",))
    first_h2 = h2[0].line if h2 else None
    for l in doc.links:
        href = l["href"].strip()
        if not href or href.startswith(("#", "mailto:", "tel:")):
            continue
        txt = l["text"].lower()
        if txt in ("click here", "here", "read more", "this", "link", "this link") or \
                re.match(r"^(https?://|www\.)", txt):
            rep.warn(l["line"], "link text %r says nothing about the page; describe it" % l["text"])
        if is_internal(href, domains):
            p = path_of(href)
            if p.startswith(("/products/", "/cart/")) or "/products/" in p:
                products += 1
                if first_product is None:
                    first_product = l["line"]
            elif p.startswith("/blogs/"):
                articles += 1
            elif p.startswith("/collections/"):
                collections += 1
            if p.startswith("/cart/"):
                if CART_PERMALINK.match(p):
                    if "add to cart" in txt or "add to bag" in txt:
                        rep.warn(l["line"], "%r is a cart permalink: it replaces the shopper's cart "
                                 "and opens checkout. Label it 'Buy now', or use "
                                 "/cart/add?id=<variant id>&quantity=1 to add to the cart" % p)
                elif not CART_ADD.match(p):
                    rep.fail(l["line"], "cart link %r is neither /cart/add?id=<variant id>&quantity=<n> "
                             "nor a /cart/<variant id>:<quantity> permalink" % p)
        elif re.match(r"^(https?:)?//", href, re.I):
            outbound += 1
            if l["target"] == "_blank" and "noopener" not in l["rel"]:
                rep.warn(l["line"], "target=\"_blank\" without rel=\"noopener\"")
    if mode == "advertorial":
        return
    if products < profile["min_product_links"]:
        rep.fail(None, "%d product links (need %d). Add a product card where the article has just "
                 "told the reader what to look for" % (products, profile["min_product_links"]))
    elif first_h2 and first_product and first_product < first_h2:
        rep.warn(first_product, "product link before the first H2; sell after the reader knows "
                 "what to look for")
    if articles < profile["min_article_links"]:
        rep.warn(None, "%d links to other articles on this blog (aim for %d)"
                 % (articles, profile["min_article_links"]))
    if collections < profile["min_collection_links"]:
        rep.warn(None, "%d collection links (aim for %d)" % (collections, profile["min_collection_links"]))
    if outbound == 0:
        rep.warn(None, "no links to outside sources. Cite the maker, the standards body or the "
                 "study you rely on" + ("" if domains else
                                        " (set store_domains in the profile so your own full URLs "
                                        "are not counted as outside links)"))
    rep.info("links: %d product, %d article, %d collection, %d outside"
             % (products, articles, collections, outbound))


def check_ids(doc, rep):
    for i, line in doc.dup_ids:
        rep.fail(line, "duplicate id %r" % i)
    for l in doc.links:
        h = l["href"]
        if h.startswith("#") and len(h) > 1 and h[1:] not in doc.ids:
            rep.fail(l["line"], "in-page link %s points to no element" % h)


def check_components(doc, rep, profile):
    n, kinds = count_components(doc)
    if n < profile["min_components"]:
        rep.fail(None, "%d interactive components (need %d): accordion, decision tree, tabs, "
                 "quiz, comparison table or steps, placed where the reader has to choose"
                 % (n, profile["min_components"]))
    elif n > profile["max_components"]:
        rep.warn(None, "%d interactive components; past %d the article becomes a widget wall"
                 % (n, profile["max_components"]))
    rep.info("interactive components: %d%s" % (n, (" (" + ", ".join(kinds) + ")") if kinds else ""))
    radios = [i for i in doc.inputs if i.get("type", "").lower() == "radio"]
    css = " ".join(doc.styles)
    if radios and re.search(r"input[^{]*\{[^}]*display\s*:\s*none", css):
        rep.warn(None, "radio inputs hidden with display:none drop out of keyboard focus; use "
                 "position:absolute;opacity:0")


def check_blocks_present(doc, rep):
    text = doc.text
    if not re.search(r"(written|reviewed|tested|checked) by", text, re.I):
        rep.warn(None, "no visible author line ('Written by ...'): say who wrote it and what they "
                 "actually do")
    if not DATE.search(text):
        rep.warn(None, "no visible date (for example 'Last reviewed December 2026')")
    if not any(re.search(r"quick answers|faq|frequently asked", h.text, re.I)
               for h in doc.headings(("h2",))):
        rep.warn(None, "no Quick answers section: 4 to 6 short question-and-answer pairs near the end")


def check_prices(doc, rep):
    for b in doc.blocks:
        for m in CURRENCY.finditer(b.text):
            before = b.text[max(0, m.start() - 6):m.start()].lower()
            if "from" in before or "under" in before or "over" in before:
                continue
            rep.warn(b.line, "hard price %r in static HTML goes stale when the price changes; "
                     "write 'From %s' or leave it to the product page" % (m.group(0), m.group(0)))
            break


def check_jsonld(doc, rep, mode):
    items = doc.jsonld()
    vis = geo_html.norm(doc.text)
    for it in items:
        if isinstance(it, str):
            rep.fail(None, it)
            continue
        if mode == "advertorial":
            rep.fail(None, "structured data on an advertorial; ads get none")
            return
        t = it.get("@type")
        types = [x for x in (t if isinstance(t, list) else [t]) if isinstance(x, str)]
        if "FAQPage" in types or "HowTo" in types:
            rep.warn(None, "%s markup: Google shows no rich result for it (HowTo since 2023, FAQ "
                     "since 7 May 2026). Keep it only if you want it for other parsers" % "/".join(
                         x for x in types if x))
        for text in _claims(it):
            if geo_html.norm(text) not in vis:
                rep.fail(None, "structured data says %r but the visible page does not. Nothing "
                         "may live only in JSON-LD" % text[:80])


def _claims(item):
    """Strings that must be visible: FAQ questions and answers, HowTo steps, ItemList names."""
    out = []
    t = item.get("@type")
    types = [x for x in (t if isinstance(t, list) else [t]) if isinstance(x, str)]
    L = geo_html.as_list
    if "FAQPage" in types:
        for q in L(item.get("mainEntity")):
            if isinstance(q, dict):
                if q.get("name"):
                    out.append(str(q["name"]))
                for ans in L(q.get("acceptedAnswer")):
                    if isinstance(ans, dict) and ans.get("text"):
                        out.append(re.sub(r"<[^>]+>", "", str(ans["text"])))
    if "HowTo" in types:
        for s in L(item.get("step")):
            if isinstance(s, dict) and s.get("text"):
                out.append(str(s["text"]))
    if "ItemList" in types:
        for s in L(item.get("itemListElement")):
            if isinstance(s, dict) and s.get("name"):
                out.append(str(s["name"]))
    return out


def check_css(doc, rep):
    css = " ".join(doc.styles)
    for m in STRIPE.finditer(css):
        if float(m.group(2)) >= 2:
            rep.warn(None, "CSS draws a %spx stripe on one side (border-%s); a coloured stripe on "
                     "one edge of a card is the most common template look. Use a full border or "
                     "a tint" % (m.group(2), m.group(1)))
            break


def check_misc(doc, html, rep):
    for m in LIQUID.finditer(html):
        line = html.count("\n", 0, m.start()) + 1
        rep.fail(line, "Liquid %r in the body. Shopify does not render Liquid in article bodies, "
                 "so readers see the code" % m.group(0)[:40])
    for b in doc.blocks:
        m = PLACEHOLDER.search(b.text)
        if m:
            rep.fail(b.line, "placeholder text %r" % m.group(0))
    if re.search(r"&lt;(details|table|div|summary|iframe)", html):
        rep.fail(None, "escaped HTML (&lt;details ...) in the body: the editor saved markup as text")


def check_advertorial(doc, rep):
    text = doc.text
    if not re.search(r"\b(advertisement|advertorial|paid (post|partnership|promotion)|sponsored)\b",
                     text[:400], re.I):
        rep.fail(None, "advertorial has no 'Advertisement' label at the top")
    if not re.search(r"\badvertis", text[-1200:], re.I):
        rep.fail(None, "advertorial has no marketing disclosure near the end")
    if re.search(r"verified (buyer|purchase)", text, re.I):
        rep.warn(None, "'Verified buyer' testimonials: keep the source of each review on file")


def check_settings(profile, phrases):
    """Raise ValueError when a profile or phrase file has the wrong shape."""
    if not isinstance(profile, dict):
        raise ValueError("the profile must be a JSON object")
    for k in ("min_components", "max_components", "min_product_links", "min_article_links",
              "min_collection_links", "body_kb_warn"):
        if k in profile and (isinstance(profile[k], bool) or not isinstance(profile[k], int)):
            raise ValueError("profile %s must be a whole number, got %r" % (k, profile[k]))
    for k in ("store_domains", "banned_phrases"):
        v = profile.get(k, [])
        if not isinstance(v, list) or not all(isinstance(x, str) for x in v):
            raise ValueError("profile %s must be a list of strings" % k)
    if not isinstance(phrases, dict):
        raise ValueError("the phrase file must be a JSON object")
    for level in ("fail", "warn"):
        groups = phrases.get(level, {})
        if not isinstance(groups, dict) or not all(
                isinstance(v, list) and all(isinstance(x, str) for x in v) for v in groups.values()):
            raise ValueError("phrase file %r must map group names to lists of strings" % level)
    br = phrases.get("backref", [])
    if not isinstance(br, list) or not all(isinstance(x, str) for x in br):
        raise ValueError("phrase file 'backref' must be a list of strings")


def lint(html, profile=None, mode="article", phrases=None, allow=()):
    prof = dict(DEFAULT_PROFILE)
    prof.update(profile or {})
    rep = Report()
    doc = parse(geo_html.body_only(html))
    check_opening(doc, rep, mode)
    check_headings(doc, rep, mode)
    check_dashes(doc, rep)
    check_phrases(doc, rep, phrases or {}, prof.get("banned_phrases", []), allow)
    check_scripts(doc, rep, mode)
    check_embeds(doc, html, rep, prof, mode)
    check_images(doc, rep)
    check_links(doc, rep, prof, mode)
    check_ids(doc, rep)
    check_jsonld(doc, rep, mode)
    check_css(doc, rep)
    check_misc(doc, html, rep)
    check_prices(doc, rep)
    if mode == "article":
        check_components(doc, rep, prof)
        check_blocks_present(doc, rep)
    else:
        check_advertorial(doc, rep)
    size = len(html.encode("utf-8"))
    if size > prof["body_kb_warn"] * 1024:
        rep.warn(None, "body is %.1f KB; keep it under about %d KB" % (size / 1024.0, prof["body_kb_warn"]))
    rep.info("body size: %.1f KB" % (size / 1024.0))
    preview = doc.text[:160]
    rep.info("meta description many themes fall back to (no SEO description or summary set): %r" % preview)
    order = {"FAIL": 0, "WARN": 1, "INFO": 2}
    rep.items.sort(key=lambda i: (order[i[0]], i[1] or 0))
    return rep


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("body", help="article body HTML file")
    ap.add_argument("--profile", help="store profile JSON (see references/store-profile-template.json)")
    ap.add_argument("--mode", choices=("article", "advertorial"), default="article")
    ap.add_argument("--phrases", default=DEFAULT_PHRASES, help="phrase lists JSON")
    ap.add_argument("--allow", nargs="*", default=[], help="phrases to accept in this article")
    a = ap.parse_args(argv)
    try:
        with io.open(a.body, encoding="utf-8-sig") as f:
            html = f.read()
    except (OSError, IOError) as e:
        print("ERROR: cannot read %s: %s" % (a.body, e), file=sys.stderr)
        return 1
    except UnicodeDecodeError:
        print("ERROR: %s is not UTF-8 text" % a.body, file=sys.stderr)
        return 1
    try:
        profile = load_json(a.profile, "profile") if a.profile else {}
        phrases = load_json(a.phrases, "phrase list")
        check_settings(profile, phrases)
    except SystemExit as e:
        print(e, file=sys.stderr)
        return 1
    except ValueError as e:
        print("ERROR: %s" % e, file=sys.stderr)
        return 1
    rep = lint(html, profile, a.mode, phrases, a.allow)
    print(rep.render())
    n = len(rep.fails)
    w = len([i for i in rep.items if i[0] == "WARN"])
    if n:
        print("\n%d FAIL, %d WARN. Fix the FAILs and run again." % (n, w))
        return 2
    print("\nPASS with %d WARN to check by eye." % w if w else "\nPASS.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
