"""geo_html.py: read an article body (HTML fragment or full page) into plain Python data.

Standard library only (Python 3.8+). Used by geo_lint.py, verify_live.py, schema_build.py and
refresh_finder.py, so every script sees the same text a crawler that does not run JavaScript
would see: everything in the raw HTML except <script>, <style>, <template> and comments.
Text inside closed <details> and hidden tab panels counts as visible, because it is in the
source whatever the visual state.
"""
import json
import re
from html.parser import HTMLParser

SKIP_TEXT = ("script", "style", "template", "noscript", "head", "title")
BLOCKS = ("p", "li", "h1", "h2", "h3", "h4", "h5", "h6", "summary", "td", "th", "caption",
          "figcaption", "blockquote", "dt", "dd", "label", "legend", "pre")
BOUNDARY = BLOCKS + ("br", "div", "tr", "ul", "ol", "table", "details", "section", "article",
                     "nav", "figure", "aside", "header", "footer", "main", "form", "dl")
CODE = ("code", "kbd", "samp", "pre")
VOID = ("area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source",
        "track", "wbr")
WS = re.compile(r"\s+")


def clean(text):
    return WS.sub(" ", text or "").strip()


class Block(object):
    """One text-bearing element: tag, text, attrs, line, and its open ancestors."""

    def __init__(self, tag, attrs, line, ancestors):
        self.tag = tag
        self.attrs = attrs
        self.line = line
        self.ancestors = ancestors
        self.parts = []
        self.prose_parts = []

    @property
    def text(self):
        return clean("".join(self.parts))

    @property
    def prose(self):
        """Block text without inline code, kbd or samp (for punctuation checks)."""
        return clean("".join(self.prose_parts))

    def inside(self, tag):
        return tag in self.ancestors

    def __repr__(self):
        return "<%s line %d: %r>" % (self.tag, self.line, self.text[:40])


class Doc(HTMLParser):
    def __init__(self):
        HTMLParser.__init__(self, convert_charrefs=True)
        self.stack = []          # (tag, attrs)
        self.blocks = []         # Block objects in document order
        self.open_blocks = []
        self.links = []          # dicts: href, text, line, rel, target
        self._link = None
        self.images = []         # dicts: attrs + line
        self.iframes = []
        self.scripts = []        # dicts: type, src, text, line
        self.styles = []         # css text
        self.events = []         # (attr, tag, line) for on* handlers
        self.ids = {}            # id -> line
        self.dup_ids = []
        self.inputs = []
        self.data_geo = []       # (kind, line)
        self.order = []          # first-level content order: (tag, line, attrs)
        self.visible = []        # visible text fragments in order
        self.loose = []          # Block-like runs of visible text outside any text block
        self.meta = {}           # name/property -> content (full pages)
        self.title = ""
        self.canonical = ""
        self._script = None
        self._title = None

    # parser hooks
    def handle_starttag(self, tag, attrs):
        a = dict((k, v if v is not None else "") for k, v in attrs)
        line = self.getpos()[0]
        if tag in BOUNDARY:
            self.visible.append(" ")
        for k in a:
            if k.startswith("on"):
                self.events.append((k, tag, line))
        if "id" in a and a["id"]:
            if a["id"] in self.ids:
                self.dup_ids.append((a["id"], line))
            else:
                self.ids[a["id"]] = line
        if a.get("data-geo"):
            self.data_geo.append((a["data-geo"], line))
        depth = len([t for t, _ in self.stack if t not in ("html", "body")])
        if depth == 0 and tag not in ("html", "body", "head"):
            self.order.append((tag, line, a))
        if tag == "meta":
            key = a.get("name") or a.get("property")
            if key:
                self.meta[key.lower()] = a.get("content", "")
        elif tag == "link" and "canonical" in a.get("rel", "").lower().split():
            self.canonical = a.get("href", "")
        elif tag == "title" and not self.title and self._title is None and \
                "svg" not in [t for t, _ in self.stack]:
            self._title = []
        elif tag == "a":
            self._link = {"href": a.get("href", ""), "text": [], "line": line,
                          "rel": a.get("rel", ""), "target": a.get("target", "")}
        elif tag == "img":
            d = dict(a)
            d["line"] = line
            self.images.append(d)
        elif tag == "iframe":
            d = dict(a)
            d["line"] = line
            d["block_index"] = len(self.blocks)
            self.iframes.append(d)
        elif tag == "input":
            d = dict(a)
            d["line"] = line
            self.inputs.append(d)
        elif tag == "script":
            self._script = {"type": a.get("type", "").lower(), "src": a.get("src", ""),
                            "text": [], "line": line}
        if tag in BLOCKS:
            b = Block(tag, a, line, [t for t, _ in self.stack])
            self.blocks.append(b)
            self.open_blocks.append(b)
        if tag not in VOID:
            self.stack.append((tag, a))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID and self.stack and self.stack[-1][0] == tag:
            self.stack.pop()
            if self.open_blocks and self.open_blocks[-1].tag == tag:
                self.open_blocks.pop()

    def handle_endtag(self, tag):
        if tag in BOUNDARY:
            self.visible.append(" ")
        if tag == "a" and self._link is not None:
            self._link["text"] = clean("".join(self._link["text"]))
            self.links.append(self._link)
            self._link = None
        elif tag == "script" and self._script is not None:
            self._script["text"] = "".join(self._script["text"])
            self.scripts.append(self._script)
            self._script = None
        elif tag == "title" and self._title is not None:
            self.title = clean("".join(self._title))
            self._title = None
        if tag in BLOCKS:
            for i in range(len(self.open_blocks) - 1, -1, -1):
                if self.open_blocks[i].tag == tag:
                    del self.open_blocks[i:]
                    break
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                break

    def handle_data(self, data):
        tags = [t for t, _ in self.stack]
        if self._script is not None:
            self._script["text"].append(data)
            return
        if self._title is not None:
            self._title.append(data)
            return
        if tags and tags[-1] == "style":
            self.styles.append(data)
            return
        if any(t in SKIP_TEXT for t in tags):
            return
        self.visible.append(data)
        if self._link is not None:
            self._link["text"].append(data)
        in_code = any(t in CODE for t in tags)
        for b in self.open_blocks:
            b.parts.append(data)
            if not in_code:
                b.prose_parts.append(data)
        if not self.open_blocks and data.strip():
            run = Block("text", {}, self.getpos()[0], tags)
            run.parts.append(data)
            if not in_code:
                run.prose_parts.append(data)
            self.loose.append(run)

    # derived views
    @property
    def text(self):
        return clean("".join(self.visible))

    def runs(self):
        """Every piece of visible text to check for wording: text blocks plus loose text."""
        return sorted(self.blocks + self.loose, key=lambda b: b.line)

    def headings(self, levels=("h2",)):
        return [b for b in self.blocks if b.tag in levels]

    def jsonld(self):
        """Parsed JSON-LD objects (flattened @graph), with parse errors as strings."""
        out = []
        for s in self.scripts:
            if s["type"] != "application/ld+json":
                continue
            try:
                data = json.loads(s["text"])
            except ValueError as e:
                out.append("line %d: invalid JSON-LD (%s)" % (s["line"], e))
                continue
            stack = data if isinstance(data, list) else [data]
            for item in stack:
                if not isinstance(item, dict):
                    continue
                if "@graph" in item:
                    graph = item["@graph"]
                    if isinstance(graph, list):
                        out.extend(i for i in graph if isinstance(i, dict))
                    else:
                        out.append("line %d: @graph is not a list" % s["line"])
                else:
                    out.append(item)
        return out

    def sections(self):
        """H2 sections: list of dicts {heading Block, blocks [Block...]} in order."""
        out = []
        cur = None
        for b in self.blocks:
            if b.tag == "h2":
                cur = {"heading": b, "blocks": []}
                out.append(cur)
            elif cur is not None:
                cur["blocks"].append(b)
        return out


def parse(html):
    d = Doc()
    d.feed(html)
    d.close()
    return d


def body_only(html):
    """Return the inner HTML of <body> for full pages, else the input unchanged."""
    m = re.search(r"<body[^>]*>(.*)</body>", html, re.S | re.I)
    return m.group(1) if m else html


def norm(text):
    """Lowercase, straight quotes, single spaces: for 'is this text on the page' checks."""
    t = (text or "").replace("\u2019", "'").replace("\u2018", "'")
    t = t.replace("\u201c", '"').replace("\u201d", '"').replace("\u00a0", " ")
    return clean(t).lower()


SENT_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(])")


def first_sentence(text):
    text = clean(text)
    parts = SENT_END.split(text, maxsplit=1)
    return parts[0] if parts else ""


def words(text):
    return re.findall(r"[A-Za-z0-9][A-Za-z0-9'\-]*", text or "")


def as_list(v):
    """Schema.org allows one object or a list; always return a list."""
    if v is None:
        return []
    return v if isinstance(v, list) else [v]
