# Evidence behind the rules

Every rule in this skill traces to a published measurement or a platform document. They're
recorded here with their limits, so each rule can be re-checked, challenged or retired when
better data lands. Sources were last checked in December 2026. Re-check anything you quote to a
client, because this field moves monthly.

## What the studies measured

### Princeton GEO study (Aggarwal et al., arXiv 2311.09735, KDD 2024)
The researchers rewrote web sources and measured how visible each source became in generative
engine answers. Changes in the position-adjusted word count metric:

| Change made to the page | Visibility change |
|---|---|
| Add quotations from credible sources | +40.9% |
| Add statistics in place of vague claims | +30.6% |
| Improve fluency | +28.0% |
| Cite sources | +27.5% |
| Keyword stuffing | about -8% |

A source ranked fifth gained about 115% visibility from citing sources, while the top-ranked
source lost ground. This is the case for small stores: evidence-rich pages from smaller sites gain
the most.

**Limits:** the work dates from 2023-2024, it used its own test engine and benchmark, and it
measured a proxy for visibility. Trust the direction of these results more than the exact sizes.
Most vendor claims of "+40% from GEO" trace back to this one paper.

### Semrush content study (AI search content optimisation)
This study correlated text features with AI citations. Features that correlated positively:
- clear answers near the top
- visible expertise (E-E-A-T)
- question-and-answer format
- clear section structure, at +22.91%
- structured data elements, at +21.60%

**Correction to an earlier version of this skill:** it said "promotional tone: -26.19%, the
biggest penalty". That misreads the study. Semrush reported that *non-promotional* tone
correlated **negatively** (-26.19%). Its data scientist suggests a confound: well-made
professional pages often have a commercial tone. So this study does not show that promotional
tone is punished.

The skill still bans hype, for three other reasons:
- It wastes the sentence an AI would quote.
- It breaks advertising rules.
- Semrush's separate AI visibility research advises replacing promotional claims with specific,
  checkable facts.

### Ahrefs: AI Overview citations and organic rank
- In July 2025, 76% of pages cited in Google AI Overviews also ranked in the top 10 for the same
  query.
- In the March 2026 update (863,000 keywords, 4 million cited URLs), the share was about 38%.
  Ahrefs notes its method changed between the two studies, so treat the drop as indicative, not
  a like-for-like comparison.
- In the organic-only view of the March 2026 data:
  - 37.1% of cited pages ranked in the top 10.
  - 26.2% ranked 11 to 100.
  - 36.7% did not rank in the top 100 at all.
- YouTube was 5.6% of all AI Overview citations.
- YouTube was 18.2% of the citations that came from outside the top 100.

**Consequence:** a page can be cited without ranking for the head term. Own one specific
sub-question completely rather than chasing the broad keyword.

### Ahrefs: brand mentions and AI visibility (75,000 brands)
This study used Spearman correlations, so it shows correlation, not cause.
- **May 2025, AI Overviews only:** branded web mentions 0.664, backlinks 0.218.
- **December 2025 update, across ChatGPT, AI Mode and AI Overviews:** YouTube mentions were the
  strongest factor, at about 0.737, and branded web mentions scored 0.66 to 0.71.

**Consequence:** being talked about, including on YouTube, matters more than links. That is why
the skill makes room for an independent expert video and treats outside mentions as real work.

### Ahrefs: adding schema did not raise AI citations (May 2026)
Ahrefs tracked 1,885 pages that added JSON-LD between August 2025 and March 2026, against 4,000
matched control pages, and measured citations 30 days before and after:
- **AI Overview citations:** fell 4.6% relative to the controls. The fall was statistically
  significant but small.
- **AI Mode and ChatGPT:** rose slightly, within noise.

Pages with schema are cited more often, but the controlled test points to correlation: well-run
sites both add schema and do everything else well.

**Consequence:** schema is for Google's own features and for entity clarity, not a citation lever.
Nothing may exist only in JSON-LD.

### Google: FAQ and HowTo rich results are gone
- **HowTo rich results:** removed in 2023.
- **FAQ rich results:** limited to government and health sites in August 2023, then stopped
  appearing in Google Search for every site on 7 May 2026.
- **What is on record about the markup:** FAQPage stays a valid schema.org type. Google's John
  Mueller said sites can keep or remove it. Google's Search Central changelog recorded the FAQ
  rich result documentation being removed in June 2026.

**Consequence:** keep the visible question-and-answer block, because it is what readers and AI
answers use. Treat FAQPage markup as optional, never as a reason to write the block.

### Vercel and MERJ: AI crawlers do not run JavaScript (December 2024)
- Crawl logs across Vercel's network showed no JavaScript execution by OpenAI's crawlers (GPTBot,
  OAI-SearchBot, ChatGPT-User), Anthropic's ClaudeBot, Meta-ExternalAgent or Bytespider.
- OpenAI's crawlers fetched JavaScript files in 11.5% of their requests but never ran them.
- Googlebot, which Gemini uses, does render JavaScript.

**Consequence:** every widget in this skill is HTML and CSS only, and all of its text is in the
raw source.

### Claude's web search and Brave
- Anthropic added Brave Search to its list of subprocessors in March 2025, when Claude's web
  search launched.
- The widely quoted "86.7% overlap" comes from Profound's test one day after launch: 3 queries,
  15 results. Xponent21's larger re-run in June 2026 (about 400 queries) reported 79.2%.

**Consequence:** check that your important pages are indexed in Brave Search as well as Google
and Bing.

## Shopify behaviour

**Documented by Shopify:**
- The Admin GraphQL `articleCreate` and `articleUpdate` mutations exist.
- The SEO title and description are stored in the `global.title_tag` and `global.description_tag`
  metafields.
- `articleUpdate` takes `redirectNewHandle` for handle changes.
- Cart permalinks take the form `/cart/<variant id>:<quantity>`. Each time one is opened, it creates
  a new cart holding only the link's items (replacing the shopper's cart) and opens checkout,
  unless `storefront=true` is added. That is a "Buy now" link, not "Add to cart".
- Online Store themes accept `/cart/add?id=<variant id>&quantity=<n>`, which adds to the existing
  cart and shows it. Check it once on your theme (the sentinel test in `publishing.md`).
- The `seo.hidden` metafield (`number_integer`, value `1`) adds noindex and nofollow to a
  resource and removes it from the sitemap.

**Seen on stores we have tested:**
- Body HTML sent through the Admin API is stored without sanitising.
- Liquid does not run inside article body HTML; `{{ shop.name }}` shows as literal text.
- When the SEO description is empty, the theme falls back to the article summary if one is set,
  and otherwise to the opening body text.
- PDFs on the Shopify CDN open in the browser rather than downloading.

**Not taken as given:** themes and editors differ. Run the sentinel test in
`references/publishing.md` on your own store.

## What this skill does not rely on

- **llms.txt files:** there is no published evidence that AI answer engines use them.
- **Speakable markup:** we know of no measured benefit.
- **VideoObject markup for videos you do not own:** it misrepresents ownership. Skip it.
- **Vendor "AI ranking factor" lists without a stated method:** if a number has no study behind
  it, it does not go into the rules.

## Sources

- Aggarwal et al., "GEO: Generative Engine Optimization", arXiv:2311.09735 (v3, June 2024)
- Semrush, "How We Built a Content Optimization Tool for AI Search [Study]"
- Ahrefs, "Update: 38% of AI Overview Citations Pull From The Top 10" (March 2026)
- Ahrefs, "An Analysis of AI Overview Brand Visibility Factors (75K Brands Studied)" (May 2025)
  and "Top Brand Visibility Factors in ChatGPT, AI Mode, and AI Overviews" (December 2025)
- Ahrefs, "We Tracked 1,885 Pages Adding Schema. AI Citations Barely Moved." (May 2026)
- Google Search Central: FAQ structured data note (7 May 2026) and the Search Central documentation
  changelog (June 2026); John Mueller's public comments on keeping or removing FAQ markup
- Vercel, "The rise of the AI crawler" (December 2024)
- TechCrunch (21 March 2025) and Simon Willison on Anthropic's Brave Search subprocessor listing
- Profound, "What is Claude web search" (March 2025); Xponent21, "Anthropic lists two web-search
  subprocessors behind Claude" (2026 re-run)
- Shopify developer documentation: "Create cart permalinks", "Create Cart and Checkout
  Permalinks" and "Optimize storefront SEO" (the `seo.hidden` metafield)
- Shopify developer documentation: Admin GraphQL `ArticleCreateInput` and `ArticleUpdateInput`
