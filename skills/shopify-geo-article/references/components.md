# Components: which widget for which reader problem

`scripts/widgets.py` builds every widget below from a JSON spec. Run `widgets.py --list` for the
fields each one takes. All of them are HTML and CSS only, so their full text sits in the raw
source whatever is open or closed on screen: readers get an interaction and crawlers get the
words. Widgets are scoped under the `.geo` class, use the store's own font, and take colours from
the spec's `theme`.

## Choosing

| Reader problem | Widget | Notes |
|---|---|---|
| "Which of these is me?", objections, long tails of small questions | `accordion` (`<details>`) | The workhorse. Native, keyboard-accessible, works with CSS off. Use it most. |
| "Which option fits my situation?" with 2 to 5 distinct paths | `tree` (`:target` decision tree) | Each branch is a real anchor, so branches can be linked and shared. The first branch shows by default with its option highlighted, so the reader always sees one answer. |
| Parallel options of the same kind (beginner, regular, expert) | `tabs` (radio inputs) | No URL change. Inputs stay focusable. |
| "Am I a case of X?" self-check | `quiz` (CSS counter) | Prints a live score with no JavaScript. Every band's verdict is listed as static text under the score, so each verdict is crawlable and quotable. Five statements or fewer. |
| "X vs Y" | `compare` (table) | The most-lifted block for comparison questions. Every cell must be a real, checkable specific: never "good", "better" or "best". |
| A sequence | `steps` (numbered list) | Each step starts with a bold action. |
| Navigating a long article | `jump` | Goes after the opening prose, never before it. Every link must point to a real `id` on an H2. |
| The thing to buy | `product` | See placement below. |
| A chart, checklist or printable | `download` | See downloads below. |
| Expert demonstration | `video` | Builds the embed and its required text summary. |
| Lift-ready answers at the foot | `answers` | Plain paragraphs under a "Quick answers" H2. |
| Who wrote it and when | `author` | Visible E-E-A-T. |

Use **two to four** interactive widgets per article: accordion, tree, tabs, quiz, compare or
steps. Fewer leaves a wall of text; more makes the page a widget wall. Put each one where the
reader hits a decision, never as decoration.

## Placement recipe

1. The answer paragraph, in prose, with the direct answer in sentence one.
2. The honest-limits paragraph.
3. Jump nav.
4. H2 question, then prose, then a widget where the reader has to choose.
5. The comparison table at the "which one" moment.
6. The product card, straight after the buying criteria are set.
7. The video and its summary, usually after the second or third H2.
8. The quiz or tree as the interactive centrepiece.
9. The download, if anything in the article is chart-shaped.
10. Quick answers.
11. The author block.

## Product cards

- **Liquid does not run in article bodies,** so cards are static HTML. Get the product handle,
  image URL and variant ID from the Admin API, the connector, or the product page.
- **Add to cart without JavaScript:** the card's button links to
  `/cart/add?id=<variant id>&quantity=1`, which adds to the shopper's existing cart.
  `publish_payload.py cart-link <variant GID>` prints it. Don't label a `/cart/<id>:<qty>`
  permalink "Add to cart": it replaces the cart and opens checkout, so it's a "Buy now" link.
  `geo_lint.py` warns when it sees one.
- **Don't print a fixed price.** Static HTML doesn't update when the price changes. Write
  "From $X" in `price_note`, or leave the price to the product page.
- **Say what the product won't do,** in the card text. That sentence is the trust builder.
- **Placement:** after the article has told the reader what to look for, never before the first
  H2.

## Video rules

- **YouTube only, never TikTok embeds.** A TikTok embed is a blockquote plus a script, so a
  crawler sees an empty quote. If a TikTok matters, screenshot it, write the claim as text and
  link out.
- **Check the video before you embed it.** Fetch
  `https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v=<ID>&format=json`.
  HTTP 200 means the video exists and embedding is allowed. Anything else means skip it.
  Channels turn embedding off without notice, so re-check old IDs.
- **Independent experts only:** professionals, educators, or established channels in the niche.
  Never a competitor's channel, and never affiliate content.
- **The builder uses `youtube-nocookie.com`.** It doesn't add `modestbranding` (YouTube
  deprecated it in 2023) or autoplay.
- **Never add `VideoObject` markup for a video you don't own.**
- **The text summary is required:**
  - 3 to 5 bullets, each a complete factual claim.
  - Name the expert and their credential in plain text.
  - Never write "watch the video to find out". Crawlers can't watch, and neither can a reader
    on mute.

## Downloads

Host PDFs in Shopify Files (see `publishing.md`). Shopify's CDN usually serves them to open in a
new tab rather than download, so the button says "Open it (new tab)", not "Download". Version the
file name (`care-chart-v2.pdf`) instead of replacing a file, because CDN caches hold old copies
for a long time.

## Accessibility

- **Tabs and quiz:** the inputs stay focusable. The CSS hides them with `opacity:0`, never
  `display:none`.
- **Focus outlines:** every link and summary in a widget shows one.
- **Tables:** they have a `<caption>`, plus `scope` on their header cells.
- **Iframes:** they carry a `title`.
- **Images:** they carry `alt`, `width`, `height` and `loading="lazy"`.

## Look

- **Borders and colour:** widgets use a full 1px border and a soft tint. Don't add a thick
  coloured stripe down one side or across the top of a card. It's the most recognisable template
  look, and `geo_lint.py` warns on it.
- **One level of box:** a card holds plain rows, not more boxes. Accordion rows, tree answers and quiz rows
  inside a card are split by a hairline, with no border, radius or tint of their own. A boxed
  element inside a boxed card is another recognisable template look.
- **Theme:** set `theme` in the spec from the store's real colours: `ink`, `muted`, `line`,
  `soft`, `accent`, `on_accent` and `radius`. Fonts are inherited from the theme.
