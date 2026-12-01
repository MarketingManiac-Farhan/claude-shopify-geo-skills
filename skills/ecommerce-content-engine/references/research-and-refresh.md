# Research, clusters and the refresh loop

## Research (Phase 1)

Write about what people search for and ask, not what you assume.

1. **Read what already ranks.** Open the top 3 to 5 results for the query and note:
   - their angle;
   - their H2s (the sub-questions Google rewards);
   - their length;
   - what every one of them misses.

   The thing they all miss is your way in.
2. **Collect the real questions.** People Also Ask and autocomplete, for the topic and its
   "how / what / why / best / vs" variants. These become your H2s and your Quick answers.
3. **Borrow the customers' words.** Read the store's own reviews and support emails, Reddit and
   niche forums. Reuse the exact words customers use, and the objections they raise.
4. **Ask the answer engines.** Put the question to ChatGPT, Perplexity, Google AI Mode and
   Claude, the way a customer would. Note who they cite. Aim to be the more specific,
   better-sourced page.
5. **Check demand with a named source.** Use Google Keyword Planner, Semrush, Ahrefs or the
   store's own Search Console. Write the volume next to its source. Without a tool, mark demand
   as an estimate from autocomplete depth and People Also Ask, and say so. Never print a made-up
   volume.
6. **Check what the site already has.** This prevents cannibalisation; see below.

**Output:**
- the primary keyword;
- the intent (informational, commercial, transactional);
- the supporting questions;
- the style (`style_picker.py`);
- the sources you'll cite, with their URLs.

## Topic clusters

Single posts rank; clusters own a topic.

- **The pillar** (style 6) targets the broad subject: "cast iron care".
- **Spokes** (styles 1 to 5 and 7) each answer one narrow question: "can you use soap on cast
  iron", "why is my cast iron sticky".
- **Links:** every spoke links up to the pillar, the pillar links down to every spoke, and
  spokes link across where a reader would naturally go next.

### Cannibalisation check before writing

Search the store's blog, its sitemap and Search Console for a page already targeting the same
keyword and intent. Then decide:

- **SKIP.** It's already covered well.
- **MERGE or REFRESH.** Fold the new angle into the existing URL. A proven URL usually beats a
  new one.
- **DIFFERENTIATE.** Take a clearly different intent. Name the difference in one line.

Tell the user about any conflict before writing. For many topics at once, the
`seo-content-strategy` skill in claude-seo-content-skills has a `cannibalization_check.py` that
runs this against a sitemap and a Queries export.

### Internal link table

Deliver this with every post:

| Anchor text | Target URL | Where in the post | Provided or suggested |
|---|---|---|---|

Suggest links the user didn't give you, wherever they help a reader.

## The refresh loop (Phase 6)

A refreshed URL that has already earned trust usually beats a cold new one.

**At publish (styles 1 to 7):**
- Request indexing in Google Search Console and submit the URL in Bing Webmaster Tools.
- Link to the new post from at least one related live page.

**At about six weeks, and every quarter after:**
1. In Search Console, filter Performance to the post's exact URL. Export Queries with **Compare**
   turned on (this period against the previous one).
2. Run:
   `python3 scripts/refresh_finder.py --queries page-queries.csv --article body.html --brand <brand> --out refresh.md`
   It sorts the page's queries into:
   - **ADD:** questions the page gets impressions for but doesn't answer.
   - **PROMOTE:** answered in passing, but not in a heading or opening sentence.
   - **TITLE:** shown on page one, rarely clicked.
   - **SLIPPING:** position worse by 3 or more.
3. Act on it:
   - **ADD:** a new H2 or Quick answer, written to the same standard.
   - **PROMOTE:** give the topic its own H2, or a direct answer sentence.
   - **TITLE:** rewrite the title tag and meta description so they answer the search that's
     showing them.
   - **SLIPPING:** compare against the page that now outranks you; usually it has the more
     specific answer.
   - **Also:** swap out-of-stock products, update proof, and re-check every outbound link.
4. Update the visible "Last reviewed" date and `dateModified` only when the content really
   changed. Then request indexing again.

**Advertorials are the exception.** They're fed by ads, kept out of navigation and indexing, and
never refreshed for search.
