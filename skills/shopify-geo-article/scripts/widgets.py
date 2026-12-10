#!/usr/bin/env python3
"""widgets.py: build a Shopify article body with no-JavaScript interactive widgets.

Usage:
  python3 widgets.py article.json --out body.html

article.json holds an optional "theme" (colours) and a list of "blocks" in reading order.
Block types: html, jump, accordion, tree, tabs, quiz, compare, steps, product, download,
video, answers, author. Run with --list to print the fields each type takes.

Every widget is HTML and CSS only, so all of its text sits in the raw HTML whatever is
open or closed on screen. One <style> block holding only the widgets used is placed just
before the first widget, after the opening prose, so the body still starts with the answer.
Text fields are HTML-escaped. To pass markup (a link, <strong>), use the same field name
with _html on the end, for example "a_html" instead of "a".
"""
import argparse
import html as htmllib
import io
import json
import re
import sys

THEME = {
    "ink": "#1f2328",
    "muted": "#59636e",
    "line": "#d6dbe1",
    "soft": "#f5f7f9",
    "accent": "#1f6f4a",
    "on_accent": "#ffffff",
    "radius": "12px",
}

FIELDS = {
    "html": "html (raw HTML, used as given: your prose, headings, figures)",
    "jump": "title, links [{href '#id', label}]",
    "accordion": "title, items [{q, a}], open (index to start open, optional)",
    "tree": "title, question, branches [{label, answer}] (first branch shows by default)",
    "tabs": "title, tabs [{label, text}] (first tab selected)",
    "quiz": "title, items [statement, ...] (2 to 7; 5 reads best), bands [{range, verdict}], max (optional)",
    "compare": "caption, columns [first header, option A, ...], rows [[label, a, ...]], note",
    "steps": "items [{title, text}]",
    "product": "name, url '/products/handle', image, alt, text, variant_id (optional), price_note "
               "(optional, e.g. 'From $40'), note (optional), button (optional)",
    "download": "title, text, url (https), label (optional)",
    "video": "youtube_id, title, caption, summary_title (optional), summary [bullet, ...] (3 to 5)",
    "answers": "title (default 'Quick answers'), items [{q, a}] (3 to 8; 4 to 6 reads best)",
    "author": "text (who wrote it, what they do), reviewed (e.g. 'December 2026'), note (optional)",
}

CSS = {
    "base": """.geo{--geo-ink:%(ink)s;--geo-mut:%(muted)s;--geo-line:%(line)s;--geo-soft:%(soft)s;--geo-acc:%(accent)s;--geo-on:%(on_accent)s;--geo-r:%(radius)s;color:var(--geo-ink);margin:1.8rem 0;font:inherit}
.geo *{box-sizing:border-box}
.geo-card{border:1px solid var(--geo-line);border-radius:var(--geo-r);background:#fff;overflow:hidden}
.geo-head{margin:0;padding:.85rem 1.1rem;background:var(--geo-soft);border-bottom:1px solid var(--geo-line);font-weight:700;font-size:1rem;line-height:1.35}
.geo-body{padding:1rem 1.1rem}
.geo-note{font-size:.88rem;color:var(--geo-mut);margin:.6rem 0 0;line-height:1.55}
.geo-btn{display:inline-block;padding:.55rem 1rem;border-radius:999px;text-decoration:none;font-size:.92rem;font-weight:600;border:1px solid var(--geo-acc);color:var(--geo-acc);background:#fff}
.geo-btn-2{background:var(--geo-acc);color:var(--geo-on)}
.geo a:focus-visible,.geo summary:focus-visible{outline:2px solid var(--geo-acc);outline-offset:2px}""",
    "jump": """.geo-jump{padding:.9rem 1.1rem;border:1px solid var(--geo-line);border-radius:var(--geo-r);background:var(--geo-soft)}
.geo-jump p{margin:0 0 .55rem;font-weight:700;font-size:.95rem}
.geo-jump ul{margin:0;padding:0;list-style:none;display:flex;flex-wrap:wrap;gap:.45rem}
.geo-jump a{display:inline-block;padding:.4rem .85rem;background:#fff;border:1px solid var(--geo-line);border-radius:999px;font-size:.9rem;text-decoration:none;color:var(--geo-ink)}""",
    "accordion": """.geo-body.geo-acc{padding-top:.2rem;padding-bottom:.2rem}
.geo-acc details{margin:0;padding:0;border:0;border-radius:0;background:none}
.geo-acc details+details{border-top:1px solid var(--geo-line)}
.geo-acc summary{cursor:pointer;padding:.8rem .6rem;margin:0 -.6rem;border:0;border-radius:6px;background:none;font-weight:600;list-style:none;display:flex;justify-content:space-between;gap:.75rem;line-height:1.4}
.geo-acc summary::-webkit-details-marker{display:none}
.geo .geo-acc summary:focus-visible{outline-offset:-2px}
.geo-acc summary::after{content:"+";font-weight:700;color:var(--geo-acc)}
.geo-acc details[open] summary::after{content:"\\2212"}
.geo-acc details p{margin:0;padding:0 0 .9rem;line-height:1.6}""",
    "tree": """.geo-q{font-weight:600;margin:0 0 .7rem}
.geo-opts{display:flex;flex-wrap:wrap;gap:.5rem;margin:0 0 .9rem}
.geo-opts a{display:inline-block;padding:.55rem .95rem;border:1px solid var(--geo-line);border-radius:999px;text-decoration:none;color:var(--geo-ink);background:var(--geo-soft);font-size:.92rem}
.geo-br{padding:.9rem 0 0;border:0;border-top:1px solid var(--geo-line);border-radius:0;background:none;line-height:1.6;margin:.2rem 0 0}
.geo-br:not(:target){display:none}
.geo-branches:not(:has(.geo-br:target)) .geo-br:first-child{display:block}
@supports not selector(:has(*)){.geo-br:not(:target){display:block}}""",
    "tabs": """.geo-tabs input{position:absolute;opacity:0;width:1px;height:1px}
.geo-tabs label{display:inline-block;padding:.5rem .95rem;margin:0 .35rem .7rem 0;border:1px solid var(--geo-line);border-radius:999px;cursor:pointer;font-size:.92rem;background:var(--geo-soft)}
.geo-tabs input:checked+label{background:var(--geo-acc);border-color:var(--geo-acc);color:var(--geo-on);font-weight:600}
.geo-tabs input:focus-visible+label{outline:2px solid var(--geo-acc);outline-offset:2px}
.geo-panel{display:none;line-height:1.6}
.geo-panel p{margin:0}""",
    "quiz": """.geo-quiz{counter-reset:geoscore}
.geo-quiz label{display:flex;gap:.65rem;align-items:flex-start;padding:.7rem 0;margin:0;border:0;border-radius:0;background:none;cursor:pointer;line-height:1.5}
.geo-quiz label+label{border-top:1px solid var(--geo-line)}
.geo-quiz input{margin-top:.25rem;accent-color:var(--geo-acc);flex:0 0 auto}
.geo-quiz input:checked{counter-increment:geoscore}
.geo-score{font-weight:700;margin:.4rem 0 .5rem;padding-top:.9rem;border-top:1px solid var(--geo-line)}
.geo-out::after{content:counter(geoscore)}
.geo-bands{margin:0;padding:0;list-style:none}
.geo-bands li{padding:.55rem 0;margin:0;border:0;border-radius:0;background:none;line-height:1.55}
.geo-bands li+li{border-top:1px solid var(--geo-line)}
.geo-reset{margin-top:.6rem;padding:.45rem .9rem;border:1px solid var(--geo-line);background:#fff;border-radius:999px;cursor:pointer;font-size:.86rem;color:var(--geo-mut)}""",
    "compare": """.geo-tablewrap{overflow:auto;border:1px solid var(--geo-line);border-radius:var(--geo-r)}
.geo-table{border-collapse:collapse;width:100%;min-width:520px;font-size:.94rem}
.geo-table caption{caption-side:top;text-align:left;padding:.85rem 1rem;font-weight:700;background:var(--geo-soft)}
.geo-table th,.geo-table td{padding:.7rem .85rem;border-top:1px solid var(--geo-line);text-align:left;vertical-align:top;line-height:1.5}
.geo-table thead th{background:#fff}
.geo-table tbody th{font-weight:600}""",
    "steps": """.geo-steps{counter-reset:geostep;list-style:none;padding:0}
.geo-steps li{counter-increment:geostep;position:relative;padding:.75rem .95rem .75rem 3.1rem;border:1px solid var(--geo-line);border-radius:10px;margin:0 0 .5rem;line-height:1.6}
.geo-steps li::before{content:counter(geostep);position:absolute;left:.85rem;top:.75rem;width:1.65rem;height:1.65rem;border-radius:50%;background:var(--geo-acc);color:var(--geo-on);font-weight:700;font-size:.85rem;display:flex;align-items:center;justify-content:center}""",
    "product": """.geo-prod{display:flex;gap:1rem;flex-wrap:wrap;padding:1rem;border:1px solid var(--geo-line);border-radius:var(--geo-r);background:#fff}
.geo-prod img{width:140px;height:140px;object-fit:cover;border-radius:10px;flex:0 0 auto}
.geo-prod-b{flex:1 1 260px}
.geo-prod-t{margin:0 0 .35rem;font-weight:700;font-size:1.05rem}
.geo-prod-d{margin:0 0 .75rem;line-height:1.6;color:var(--geo-mut)}
.geo-prod-a{margin:0;display:flex;gap:.5rem;flex-wrap:wrap;align-items:center}""",
    "download": """.geo-dl{display:flex;gap:1rem;flex-wrap:wrap;align-items:flex-start;padding:1rem;border:1px dashed var(--geo-acc);border-radius:var(--geo-r);background:var(--geo-soft)}
.geo-dl-i{flex:0 0 auto;width:52px;height:52px;border-radius:10px;background:var(--geo-acc);color:var(--geo-on);font-weight:700;font-size:.8rem;display:flex;align-items:center;justify-content:center}
.geo-dl-t{margin:0 0 .3rem;font-weight:700}
.geo-dl-d{margin:0 0 .7rem;line-height:1.6;color:var(--geo-mut)}""",
    "video": """.geo-video .geo-frame{aspect-ratio:16/9;width:100%;border-radius:var(--geo-r);overflow:hidden;background:#000}
.geo-video iframe{width:100%;height:100%;border:0;display:block}
.geo-video figcaption{margin-top:.55rem;font-size:.88rem;color:var(--geo-mut)}
.geo-vsum{padding:1rem 1.1rem;border:1px solid var(--geo-line);border-radius:var(--geo-r);background:var(--geo-soft)}
.geo-vsum p{margin:0 0 .5rem;font-weight:700}
.geo-vsum ul{margin:0;padding-left:1.2rem;line-height:1.7}""",
    "author": """.geo-author{border-top:1px solid var(--geo-line);padding-top:1rem;font-size:.94rem;line-height:1.7;color:var(--geo-mut)}
.geo-author p{margin:0 0 .4rem}""",
}


class SpecError(ValueError):
    pass


def esc(s):
    return htmllib.escape(str(s), quote=True)


def field(d, key, required=True, where=""):
    """Escaped text for `key`, or raw HTML from `key_html`."""
    if key + "_html" in d:
        return str(d[key + "_html"])
    if key in d and d[key] not in (None, ""):
        return esc(d[key])
    if required:
        raise SpecError("%s: missing field %r" % (where, key))
    return ""


def slug(text, used):
    s = re.sub(r"[^a-z0-9]+", "-", str(text).lower()).strip("-")[:40] or "x"
    base, n = s, 2
    while s in used:
        s = "%s-%d" % (base, n)
        n += 1
    used.add(s)
    return s


def need_list(b, key, where, minimum=1, maximum=None, dicts=True):
    """The list in b[key], checked for length and (by default) that every item is an object."""
    v = b.get(key)
    if not isinstance(v, list) or len(v) < minimum:
        raise SpecError("%s: %r needs a list of at least %d" % (where, key, minimum))
    if maximum is not None and len(v) > maximum:
        raise SpecError("%s: %r takes at most %d items" % (where, key, maximum))
    if dicts and not all(isinstance(x, dict) for x in v):
        raise SpecError("%s: every item in %r must be an object with named fields" % (where, key))
    return v


class Context(set):
    """Ids used so far, plus widget-specific CSS rules collected while rendering."""

    def __init__(self):
        set.__init__(self)
        self.css = []


def render(spec):
    """Return (html, used_kinds). Raises SpecError on a bad spec."""
    if not isinstance(spec, dict) or not isinstance(spec.get("blocks"), list) or not spec["blocks"]:
        raise SpecError("spec needs a non-empty 'blocks' list")
    theme = dict(THEME)
    user_theme = spec.get("theme") or {}
    if not isinstance(user_theme, dict):
        raise SpecError("theme must be an object of colour names to values")
    theme.update(user_theme)
    for k, v in theme.items():
        if not isinstance(v, (str, int, float)) or not re.match(r"[#\w.%(), -]+\Z", str(v)):
            raise SpecError("theme value for %r looks unsafe: %r" % (k, v))
    used_ids = Context()
    out, kinds, style_at = [], [], None
    for i, b in enumerate(spec["blocks"]):
        if not isinstance(b, dict) or "type" not in b:
            raise SpecError("block %d has no type" % (i + 1))
        t = b["type"]
        where = "block %d (%s)" % (i + 1, t)
        fn = RENDER.get(t)
        if fn is None:
            raise SpecError("%s: unknown type; use one of %s" % (where, ", ".join(sorted(RENDER))))
        html = fn(b, where, used_ids)
        if t != "html":
            if style_at is None:
                style_at = len(out)
            if t not in kinds:
                kinds.append(t)
        out.append(html)
    if out and spec["blocks"][0]["type"] != "html":
        raise SpecError("block 1 must be an html block that opens with the answer in a <p>")
    if style_at is not None:
        css = [CSS["base"] % theme] + [CSS[k] for k in kinds if k in CSS]
        css += used_ids.css
        out.insert(style_at, "<style>\n" + "\n".join(css) + "\n</style>")
    return "\n\n".join(out) + "\n", kinds


def r_html(b, where, ids):
    if "html" not in b:
        raise SpecError("%s: missing field 'html'" % where)
    return str(b["html"]).strip()


def r_jump(b, where, ids):
    links = need_list(b, "links", where, 2)
    lis = []
    for l in links:
        href = str(l.get("href", ""))
        if not href.startswith("#"):
            raise SpecError("%s: jump links must be in-page (#id), got %r" % (where, href))
        lis.append('<li><a href="%s">%s</a></li>' % (esc(href), field(l, "label", where=where)))
    title = field(b, "title", False) or "Jump to your situation"
    label = esc(htmllib.unescape(re.sub(r"<[^>]+>", "", title)))
    return ('<nav class="geo geo-jump" data-geo="jump" aria-label="%s">\n<p>%s</p>\n<ul>\n%s\n</ul>\n</nav>'
            % (label, title, "\n".join(lis)))


def r_accordion(b, where, ids):
    items = need_list(b, "items", where, 2)
    open_i = b.get("open")
    rows = []
    for n, it in enumerate(items):
        rows.append('<details%s>\n<summary>%s</summary>\n<p>%s</p>\n</details>' % (
            " open" if open_i == n else "", field(it, "q", where=where), field(it, "a", where=where)))
    return ('<div class="geo geo-card" data-geo="accordion">\n<p class="geo-head">%s</p>\n'
            '<div class="geo-body geo-acc">\n%s\n</div>\n</div>'
            % (field(b, "title", where=where), "\n".join(rows)))


def r_tree(b, where, ids):
    br = need_list(b, "branches", where, 2)
    base = slug(b.get("id") or b.get("title", "tree"), ids)
    opts, panes, rules = [], [], []
    for it in br:
        bid = slug(base + "-" + str(it.get("label", "")), ids)
        rules.append('#%s:has(#%s:target) a[href="#%s"]' % (base, bid, bid))
        opts.append('<a href="#%s">%s</a>' % (bid, field(it, "label", where=where)))
        panes.append('<div class="geo-br" id="%s"><strong>%s.</strong> %s</div>' % (
            bid, field(it, "label", where=where), field(it, "answer", where=where)))
    rules.append('#%s:not(:has(.geo-br:target)) .geo-opts a:first-child' % base)
    ids.css.append(",".join(rules) + "{background:var(--geo-acc);color:var(--geo-on);"
                   "border-color:var(--geo-acc)}")
    return ('<div class="geo geo-card" data-geo="tree" id="%s">\n<p class="geo-head">%s</p>\n'
            '<div class="geo-body">\n<p class="geo-q">%s</p>\n<div class="geo-opts">\n%s\n</div>\n'
            '<div class="geo-branches">\n%s\n</div>\n</div>\n</div>'
            % (base, field(b, "title", where=where), field(b, "question", where=where),
               "\n".join(opts), "\n".join(panes)))


def r_tabs(b, where, ids):
    tabs = need_list(b, "tabs", where, 2)
    name = slug(b.get("name") or b.get("title", "tabs"), ids)
    parts, panels, rules = [], [], []
    for n, tb in enumerate(tabs):
        tid = "%s-%d" % (name, n + 1)
        ids.add(tid)
        parts.append('<input type="radio" name="%s" id="%s"%s><label for="%s">%s</label>' % (
            name, tid, " checked" if n == 0 else "", tid, field(tb, "label", where=where)))
        panels.append('<div class="geo-panel"><p>%s</p></div>' % field(tb, "text", where=where))
        rules.append("#%s:checked~.geo-panels .geo-panel:nth-child(%d)" % (tid, n + 1))
    ids.css.append(",".join(rules) + "{display:block}")
    return ('<div class="geo geo-card geo-tabs" data-geo="tabs">\n<p class="geo-head">%s</p>\n'
            '<div class="geo-body">\n%s\n<div class="geo-panels">\n%s\n</div>\n</div>\n</div>'
            % (field(b, "title", where=where), "\n".join(parts), "\n".join(panels)))


def r_quiz(b, where, ids):
    items = need_list(b, "items", where, 2, 7, dicts=False)
    if not all(isinstance(x, (str, dict)) for x in items):
        raise SpecError("%s: quiz items are statements (text) or objects with 'text'" % where)
    bands = need_list(b, "bands", where, 2)
    mx = b.get("max", len(items))
    if isinstance(mx, bool) or not isinstance(mx, int) or mx < 1:
        raise SpecError("%s: max must be a whole number" % where)
    labels = []
    for it in items:
        text = it if isinstance(it, str) else field(it, "text", where=where)
        labels.append('<label><input type="checkbox"><span>%s</span></label>'
                      % (esc(text) if isinstance(it, str) else text))
    key = "\n".join('<li><strong>%s:</strong> %s</li>' % (field(x, "range", where=where),
                                                          field(x, "verdict", where=where))
                    for x in bands)
    return ('<form class="geo geo-card geo-quiz" data-geo="quiz">\n<p class="geo-head">%s</p>\n'
            '<div class="geo-body">\n%s\n<p class="geo-score">Your score: <output class="geo-out"></output>'
            ' of %d</p>\n<ul class="geo-bands">\n%s\n</ul>\n'
            '<button type="reset" class="geo-reset">Clear answers</button>\n</div>\n</form>'
            % (field(b, "title", where=where), "\n".join(labels), mx, key))


def r_compare(b, where, ids):
    cols = need_list(b, "columns", where, 2, dicts=False)
    rows = need_list(b, "rows", where, 1, dicts=False)
    head = "".join('<th scope="col">%s</th>' % esc(c) for c in cols)
    body = []
    for r in rows:
        if not isinstance(r, list) or len(r) != len(cols):
            raise SpecError("%s: every row needs %d cells" % (where, len(cols)))
        body.append("<tr><th scope=\"row\">%s</th>%s</tr>" % (
            esc(r[0]), "".join("<td>%s</td>" % esc(c) for c in r[1:])))
    note = field(b, "note", False)
    return ('<div class="geo" data-geo="compare">\n<div class="geo-tablewrap">\n<table class="geo-table">\n'
            '<caption>%s</caption>\n<thead><tr>%s</tr></thead>\n<tbody>\n%s\n</tbody>\n</table>\n</div>%s\n</div>'
            % (field(b, "caption", where=where), head, "\n".join(body),
               ('\n<p class="geo-note">%s</p>' % note) if note else ""))


def r_steps(b, where, ids):
    items = need_list(b, "items", where, 2)
    lis = "\n".join("<li><strong>%s.</strong> %s</li>" % (field(i, "title", where=where),
                                                          field(i, "text", where=where))
                    for i in items)
    return '<ol class="geo geo-steps" data-geo="steps">\n%s\n</ol>' % lis


def r_product(b, where, ids):
    url = str(b.get("url", ""))
    if not re.match(r"^(/[\w/.-]+|https://[^\s\"'<>]+)$", url):
        raise SpecError("%s: url must be a site path like /products/handle or an https URL" % where)
    img = str(b.get("image", ""))
    if img and not img.startswith("https://"):
        raise SpecError("%s: image must be an https URL" % where)
    if "cdn.shopify.com" in img and "width=" not in img:
        img += ("&" if "?" in img else "?") + "width=400&height=400&crop=center"
    buttons = ['<a class="geo-btn" href="%s">%s</a>' % (esc(url), field(b, "button", False) or "See the details")]
    vid = str(b.get("variant_id", "")).split("/")[-1]
    if vid:
        if not vid.isdigit():
            raise SpecError("%s: variant_id must be the number from the variant GID" % where)
        buttons.append('<a class="geo-btn geo-btn-2" href="/cart/add?id=%s&amp;quantity=1">Add to cart</a>'
                       % vid)
    price = field(b, "price_note", False)
    if price:
        buttons.append('<span class="geo-note">%s</span>' % price)
    note = field(b, "note", False)
    pic = ('<img src="%s" alt="%s" width="400" height="400" loading="lazy">\n'
           % (esc(img), field(b, "alt", where=where))) if img else ""
    return ('<div class="geo geo-prod" data-geo="product">\n%s<div class="geo-prod-b">\n'
            '<p class="geo-prod-t">%s</p>\n<p class="geo-prod-d">%s</p>\n<p class="geo-prod-a">%s</p>%s\n'
            '</div>\n</div>' % (pic, field(b, "name", where=where), field(b, "text", where=where),
                                "\n".join(buttons), ('\n<p class="geo-note">%s</p>' % note) if note else ""))


def r_download(b, where, ids):
    url = str(b.get("url", ""))
    if not url.startswith("https://"):
        raise SpecError("%s: url must be an https link to the file" % where)
    label = field(b, "label", False) or "Open it (new tab)"
    return ('<div class="geo geo-dl" data-geo="download">\n<div class="geo-dl-i" aria-hidden="true">PDF</div>\n'
            '<div>\n<p class="geo-dl-t">%s</p>\n<p class="geo-dl-d">%s</p>\n'
            '<a class="geo-btn" href="%s" target="_blank" rel="noopener">%s</a>\n</div>\n</div>'
            % (field(b, "title", where=where), field(b, "text", where=where), esc(url), label))


def r_video(b, where, ids):
    vid = str(b.get("youtube_id", ""))
    if not re.match(r"^[\w-]{11}$", vid):
        raise SpecError("%s: youtube_id must be the 11-character video ID" % where)
    summ = need_list(b, "summary", where, 3, 5, dicts=False)
    title = field(b, "title", where=where)
    return ('<figure class="geo geo-video" data-geo="video">\n<div class="geo-frame">\n'
            '<iframe src="https://www.youtube-nocookie.com/embed/%s?rel=0" title="%s" width="560" height="315" '
            'loading="lazy" referrerpolicy="strict-origin-when-cross-origin" allow="accelerometer; '
            'clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" allowfullscreen></iframe>\n'
            '</div>\n<figcaption>%s</figcaption>\n</figure>\n\n'
            '<div class="geo geo-vsum" data-geo="summary">\n<p>%s</p>\n<ul>\n%s\n</ul>\n</div>'
            % (vid, title, field(b, "caption", where=where),
               field(b, "summary_title", False) or "What the video covers, in 30 seconds",
               "\n".join("<li>%s</li>" % esc(s) for s in summ)))


def r_answers(b, where, ids):
    items = need_list(b, "items", where, 3, 8)
    title = field(b, "title", False) or "Quick answers"
    hid = slug(b.get("id") or "quick-answers", ids)
    pairs = "\n".join("<p><strong>%s</strong> %s</p>" % (field(i, "q", where=where), field(i, "a", where=where))
                      for i in items)
    return '<h2 id="%s">%s</h2>\n%s' % (hid, title, pairs)


def r_author(b, where, ids):
    reviewed = field(b, "reviewed", where=where)
    note = field(b, "note", False)
    return ('<div class="geo geo-author" data-geo="author">\n<p>%s</p>\n<p>Last reviewed %s.%s</p>\n</div>'
            % (field(b, "text", where=where), reviewed, (" " + note) if note else ""))


RENDER = {
    "html": r_html, "jump": r_jump, "accordion": r_accordion, "tree": r_tree, "tabs": r_tabs,
    "quiz": r_quiz, "compare": r_compare, "steps": r_steps, "product": r_product,
    "download": r_download, "video": r_video, "answers": r_answers, "author": r_author,
}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("spec", nargs="?", help="article spec JSON")
    ap.add_argument("--out", help="write the body HTML here (default: print)")
    ap.add_argument("--list", action="store_true", help="list block types and their fields")
    a = ap.parse_args(argv)
    if a.list:
        for k in sorted(FIELDS):
            print("%-10s %s" % (k, FIELDS[k]))
        return 0
    if not a.spec:
        ap.error("give a spec file, or --list")
    try:
        with io.open(a.spec, encoding="utf-8-sig") as f:
            spec = json.load(f)
        html, kinds = render(spec)
    except (OSError, IOError) as e:
        print("ERROR: cannot read %s: %s" % (a.spec, e), file=sys.stderr)
        return 1
    except (ValueError, TypeError, AttributeError, KeyError) as e:
        print("ERROR: %s" % e, file=sys.stderr)
        return 1
    if a.out:
        try:
            with io.open(a.out, "w", encoding="utf-8") as f:
                f.write(html)
        except (OSError, IOError) as e:
            print("ERROR: cannot write %s: %s" % (a.out, e), file=sys.stderr)
            return 1
        print("Wrote %s (%.1f KB, widgets: %s)" % (a.out, len(html.encode("utf-8")) / 1024.0,
                                                    ", ".join(kinds) or "none"))
    else:
        sys.stdout.write(html)
    return 0


if __name__ == "__main__":
    sys.exit(main())
