---
name: shopify-geo-article
description: Build, check and publish Shopify blog articles that AI answer engines (ChatGPT, Google AI Overviews, Gemini, Claude, Perplexity) can quote. Answer-first writing in self-contained sections, interactive widgets that need no JavaScript (accordions, decision trees, tabs, self-scoring quizzes, comparison tables), product cards with zero-JavaScript add to cart, an optional expert video with a visible text summary, both SEO metafields set on publish, and a check of the live page afterwards. Scripts build the widgets, lint the body, build the Admin GraphQL payload and verify the published page. Use when writing, rebuilding or publishing a Shopify blog article or guide, or when asked to make store content rank in AI answers, GEO, AEO or "get cited by ChatGPT". For choosing topics and post styles first, use ecommerce-content-engine.
license: MIT
---

# Shopify GEO article

An article that is only paragraphs is dead weight. Every article this skill produces is three
things at once:
- a **direct answer** an AI can lift;
- an **interactive tool** a reader uses;
- a **shopping path** that sells honestly.

A draft missing any of the three is not finished.

## Before you start

1. **Load the store profile.** Copy `references/store-profile-template.json`, fill it in and keep
   it with the store's work. It holds the domain, blog, author, voice, promise, the claims the
   store never makes, the widget colours and the lint settings. If there isn't one, ask for the
   short list:
   - domain;
   - blog handle;
   - author and what they really do;
   - voice in three words;
   - the standing promise;
   - claims to avoid.
2. **Know the topic.** If the user hasn't picked a topic and post style, run
   `ecommerce-content-engine` first. This skill writes and publishes one article.
3. **Pick the sub-question, not the head term.** In Ahrefs' March 2026 data, more than a third of
   pages cited in AI Overviews did not rank in the top 100 for the query. A store wins by
   answering one specific question completely. Read `references/evidence.md` for the studies
   behind every rule here.

## The run

1. **Research.** Get real specifics: numbers, named organisations, the maker's own guidance,
   dates. Verify every source you'll cite with a search, and keep the URLs. Never write from
   memory.
2. **Outline as questions.** Every H2 is a question a person types, and each section stands alone
   if quoted alone. Read `references/writing-standard.md` before writing a line.
3. **Write the spec.** Put the prose in `html` blocks and add 2 to 4 widgets where the reader has
   to choose. Use `references/components.md` to pick them; `scripts/widgets.py --list` shows the
   fields. Block 1 must be prose that opens with the answer.
4. **Add the shopping path.** One product card goes after the buying criteria are set, never
   before the first H2. The card says what the product won't do. Use `From $X` or no price.
5. **Optional: add one video.** Use an independent expert, check the ID with oEmbed, and include
   the visible summary.
6. **Close the article.** Finish with Quick answers (4 to 6 pairs) and an author block that has a
   real name and the date it was last reviewed.
7. **Build the body:**
   `python3 scripts/widgets.py article.json --out body.html`
8. **Lint the body:**
   `python3 scripts/geo_lint.py body.html --profile store-profile.json`
   Fix every FAIL. Read every WARN and fix or justify it. Run it again until it passes.
9. **Gate.** Show the user the draft, the title tag, the meta description and the product links.
   Nothing is published until they approve.
10. **Publish.** Build the payload with
    `python3 scripts/publish_payload.py build --meta article-meta.json --body body.html --out payload.json`
    It creates a draft by default; add `--publish` only after approval. Send it as one mutation
    and read `userErrors`. Details are in `references/publishing.md`.
11. **Verify.** Save the live page source and run
    `python3 scripts/verify_live.py --live page.html --payload payload.json`
    Then submit the URL for indexing and link to it from a related page.

## Non-negotiables

The linter enforces most of these. A draft that breaks one is rejected.

- **Answer in the first sentence.** The body opens with a `<p>`, never a widget. With no SEO
  description or summary set, many themes build the meta description from the start of the body.
- **Use question H2s with self-contained passages.** Don't write "as mentioned above".
- **Cite outward.** Link to the maker's guidance, standards bodies or research. Name sources;
  never write "studies show".
- **Use only real facts.** Never invent a number, quote, expert, review, rating or credential. If
  you can't find a real number, drop the sentence.
- **Write no hype.** Use no superlatives about your own products, no urgency and no exclamation
  marks. Say what the product won't do.
- **Put nothing only in JSON-LD or only in a video.** Every fact a reader or AI needs is in
  visible text.
- **Ship no JavaScript.** AI crawlers fetch scripts and don't run them, so every widget is HTML
  and CSS.
- **Don't add TikTok embeds, `modestbranding`, autoplay, or `VideoObject` markup for videos you
  don't own.**
- **Write no Liquid** (`{{ }}`, `{% %}`). It prints as text in article bodies.
- **Avoid dashes and stock phrases.** Use no em dashes, no double hyphens, no banned filler
  phrases, and none of the store's banned claims.
- **Set both metafields on every publish.** `global.title_tag` is 60 characters or fewer;
  `global.description_tag` is 140 to 160 characters.
- **Never change the handle of a live article** unless the user asks. If they do, change it with a
  redirect.
- **Keep the body under about 40 KB.**
- **Make cards with a full border or a tint.** Don't use a coloured stripe down one side, and don't put boxes inside a card: split its rows with hairlines.

## Rebuilding an existing article

Treat a rebuild as surgery:
1. Keep the URL and the handle.
2. Read the live body first.
3. Map each H2 to the question it really answers.
4. Keep what already ranks.
5. Rewrite section by section, adding widgets where the old text made the reader choose without
   help.
6. Always set both metafields on the way out. Older articles often have neither, so their meta
   description is raw body text.

If Search Console data is available, run `ecommerce-content-engine`'s `refresh_finder.py` first.
It lists the questions the article already gets impressions for but doesn't answer.

## Files

| File | Use |
|---|---|
| `scripts/widgets.py` | Spec JSON to body HTML: 12 widget types plus raw `html` blocks, with one scoped style block |
| `scripts/geo_lint.py` | Checks a body: FAIL breaks a rule, WARN needs a look. Exit 0 pass, 2 fail, 1 bad input |
| `scripts/publish_payload.py` | Builds the `articleCreate`/`articleUpdate` payload with both metafields, and `cart-link` for zero-JS add to cart |
| `scripts/verify_live.py` | Compares the saved live page with the payload |
| `scripts/geo_html.py` | Shared HTML reader (what a non-JavaScript crawler sees) |
| `references/evidence.md` | The studies behind each rule, with their limits |
| `references/writing-standard.md` | Structure, passage rules, what gets lifted, E-E-A-T, voice |
| `references/components.md` | Which widget for which reader problem, placement, video and download rules |
| `references/publishing.md` | IDs, mutations, the sentinel test, files, verification |
| `references/phrases.json` | Phrase lists the linter uses |
| `references/store-profile-template.json` | Per-store settings |

## Limits

- The linter checks structure and wording, not truth. Research and the user's review check facts.
- Phrase checks are English-only pattern matches.
- Widget styling assumes a modern browser. The decision tree falls back to showing every branch
  where `:has()` isn't supported.
- Themes differ. Run the sentinel test in `references/publishing.md` once per store.
