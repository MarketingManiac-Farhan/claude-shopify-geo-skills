---
name: ecommerce-content-engine
description: Plan, write and refresh ecommerce blog content that ranks in Google and gets quoted by AI answer engines, from research to two approval gates to a published post and a quarterly refresh. Picks the post style from search intent (listicle, how-to, authority, comparison, question, pillar, myth-busting, advertorial), chooses products honestly, writes in a practitioner voice with real sources, builds JSON-LD only for facts visible on the page, and finds what to add to a live post from its own Search Console queries. Use for "what should I blog about", "write a blog post for my store", buying guides, comparisons, pillar pages, content clusters, advertorials, or refreshing a post that is slipping. Pairs with shopify-geo-article, which builds, lints and publishes the article on Shopify.
license: MIT
---

# Ecommerce content engine

Content gets found in Google and in AI answers (ChatGPT, Google AI Overviews and AI Mode, Gemini,
Claude, Perplexity), and it sends qualified readers to products. The loop always runs in this
order:

**research → Gate 1 → write → build and check → Gate 2 → publish → refresh**

## 0. The store profile

Work from a store profile: `references/store-profile-template.json`, the same file
shopify-geo-article uses. It holds:
- brand and domains;
- what the store sells and who to;
- hero products;
- market, spelling and currency;
- voice in three words;
- the standing promise, worded exactly;
- claims the store never makes;
- the author and their real facts.

If there's no profile, ask for those items in one short message. Never invent a brand voice, an
author or a promise.

## 1. Research

Follow `references/research-and-refresh.md`, Part 1:
- what ranks now and what it misses;
- People Also Ask and autocomplete;
- customer language from reviews and forums;
- what AI engines answer and cite;
- demand from a named tool, or an estimate labelled as an estimate;
- a cannibalisation check against the store's own pages.

Map keywords to styles:
`python3 scripts/style_picker.py --csv keywords.csv --brand <brand>`
Searches for buying, prices or the brand name come back as "not a blog post". Send those to
product, collection or brand pages.

## 2. Ideas, then Gate 1

Shortlist ideas. For each one give:
- the working title;
- the style;
- the keyword and intent;
- the gap it fills;
- the products it leads to, each with a one-line reason;
- the priority.

Titles carry the keyword near the front and either a number or a clear outcome. Picture each
title in the live results: would you click it over what's there?

**Gate 1: stop and get approval** for the exact title, the products, the style and any media.
For advertorials, also get the angle. If the user says "just go", put all of it in one message
and still wait for a yes.

## 3. Write

1. Read `references/writing-craft.md`, then the style's section in `references/post-styles.md`.
2. Write answer-first, with question H2s and self-contained sections.
3. Use a table wherever options are compared.
4. End with Quick answers (4 to 6 pairs) and an author block with a real name and the date it was
   last reviewed.
5. Every number, quote and named source is checked with a search and linked.
6. Product cards follow `references/merchandising-and-compliance.md`.
7. Length follows the question: most posts need 900 to 1,600 words, and pillars can be longer.
   Never pad.

## 4. Build and check

- **On Shopify, with shopify-geo-article installed:** write the article spec, build the body with
  its `widgets.py` (2 to 4 no-JavaScript widgets), and run its `geo_lint.py` until there are no
  FAILs.
- **Otherwise:** deliver clean HTML (prose, tables and `<details>` accordions work on any
  platform), plus a markdown copy. Run the QA gate below by hand.

Build the structured data for what the theme doesn't already print:
`python3 scripts/schema_build.py --post post.json --body body.html --out schema.html`
It fails if any name, answer or author in the markup isn't visible on the page. FAQPage is left
out unless asked for; see `references/schema-policy.md`.

## 5. Gate 2, then publish

**Gate 2.** Show the full draft. Flag everything a person must confirm:
- facts, numbers and prices;
- the title tag and meta description;
- the structured data;
- which products it links to.

Revise on feedback, and publish only on approval.

- **Shopify:** use shopify-geo-article's `publish_payload.py` (draft by default, both SEO
  metafields set), then `verify_live.py` on the live page.
- **Advertorials:** publish as a page (`pageCreate`), kept out of navigation. Include the metafield
  `{namespace: "seo", key: "hidden", type: "number_integer", value: "1"}` in the `pageCreate`
  input: Shopify then adds noindex and nofollow and leaves the page out of the sitemap.
- **Other platforms:** hand over the HTML with the slug, title tag, meta description, featured
  image and alt text, tags, and the internal link table.

## 6. Refresh

About six weeks after publishing, then every quarter, export the post's Queries from Search
Console (filtered to its URL, Compare on) and run:
`python3 scripts/refresh_finder.py --queries page-queries.csv --article body.html --brand <brand> --out refresh.md`
Then act on ADD, PROMOTE, TITLE and SLIPPING as `references/research-and-refresh.md` explains.

## Master QA gate (before Gate 2)

**Voice**
- [ ] Practitioner voice with a point of view. The honest limit is stated.
- [ ] The core question is answered in the first sentence. Every section's first sentence answers
      its heading.
- [ ] Average sentence under 20 words. Active voice. Specifics over adjectives.
- [ ] No banned phrases, no hype, no em dashes or double hyphens.

**Truth**
- [ ] Every number, quote, expert and source is real, checked, linked and named.
- [ ] No invented experience, reviews, ratings, awards or press.
- [ ] Product facts come from the maker's spec. No fixed prices in the HTML.
- [ ] Regulated claims are softened and flagged.

**Structure**
- [ ] Question H2s, each section self-contained. At least one table where options compare.
- [ ] Quick answers (4 to 6). Author block with a real name and a review date.
- [ ] Title tag of 60 characters or fewer. Meta description of 140 to 160 characters, written as
      the answer.
- [ ] Two links to related posts, one to a collection, one or more outbound to real authorities.
      Internal link table delivered.
- [ ] Images have descriptive alt text, width, height and a lazy load.

**Conversion**
- [ ] 1 to 4 product cards, each where the content calls for it. Each card says what the product
      won't do.
- [ ] A closing call to action with the store's promise, worded exactly.

**Data**
- [ ] Structured data built with `schema_build.py`, with no duplicate of what the theme prints.
- [ ] Advertorials only: an Advertisement label, a disclosure, no schema, no self-updating date,
      noindex.

## Files

| File | Use |
|---|---|
| `scripts/style_picker.py` | Keywords to intent, style, product approach and schema |
| `scripts/schema_build.py` | JSON-LD @graph, failing on anything not visible on the page |
| `scripts/refresh_finder.py` | A live post's own queries to ADD, PROMOTE, TITLE and SLIPPING |
| `scripts/gsc_io.py`, `scripts/geo_html.py` | Shared readers for Search Console CSVs and HTML |
| `references/post-styles.md` | The 8 styles and the advertorial rules |
| `references/research-and-refresh.md` | Research, clusters, cannibalisation, the refresh loop |
| `references/merchandising-and-compliance.md` | Product choice, placement, honesty, regulated claims |
| `references/schema-policy.md` | What structured data to add and what to leave out |
| `references/writing-craft.md` | Voice, plain style, named entities, banned phrasing |
| `references/store-profile-template.json` | Per-store settings |

## Limits

- `style_picker.py` matches words, not meaning. A person confirms every style at Gate 1.
- `refresh_finder.py` matches words, so check synonyms by eye. It reads English Search Console
  exports and API-style CSVs.
- Neither script can tell whether a claim is true. Research and Gate 2 check that.
