# claude-shopify-geo-skills

![Shopify articles AI answers can quote](assets/hero.png)

**Two Claude skills that plan, build, check and publish Shopify blog content that ChatGPT, Google
AI Overviews, Gemini, Claude and Perplexity can quote.** They give each article:
- answer-first writing;
- interactive widgets with no JavaScript;
- honest product cards;
- both SEO fields set on every publish;
- a check of the live page afterwards.

They work in claude.ai with no terminal, and in Claude Code.

They're free and MIT licensed. Built from the process Marketing Maniacs uses for Shopify content,
with store names and data removed.

---

## What's inside

| Skill | What it does | Scripts |
|---|---|---|
| [`ecommerce-content-engine`](skills/ecommerce-content-engine/SKILL.md) | Turns keywords into the right post style, researches with real sources, runs two approval gates, builds structured data only for facts visible on the page, and plans refreshes from a post's own Search Console queries | `style_picker.py`, `schema_build.py`, `refresh_finder.py` |
| [`shopify-geo-article`](skills/shopify-geo-article/SKILL.md) | Writes and builds one article: answer-first sections, 2 to 4 no-JavaScript widgets, product cards with zero-JavaScript add to cart, then lints it, builds the Admin GraphQL payload and verifies the live page | `widgets.py`, `geo_lint.py`, `publish_payload.py`, `verify_live.py` |

Use them together: the engine picks the topic and style, and the article skill builds and
publishes it. Both run on the Python standard library alone.

## Why these rules

The main rules trace to a study or a platform document, listed with its limits in
[`evidence.md`](skills/shopify-geo-article/references/evidence.md). Four of them shape the most:

- **AI crawlers don't run JavaScript.** Vercel's crawl logs found GPTBot, ClaudeBot and others
  fetching scripts but never executing them. So every widget here is HTML and CSS, with all of
  its text in the source.
- **Ranking isn't required to be cited.** In Ahrefs' March 2026 data, 36.7% of pages cited in
  AI Overviews didn't rank in the top 100 for the query. Answering one specific question
  completely beats chasing the head term.
- **Schema isn't a citation lever.** Ahrefs tracked 1,885 pages that added JSON-LD against 4,000
  controls and saw no meaningful lift. Google stopped showing FAQ rich results on 7 May 2026. So
  nothing lives only in markup, and FAQPage markup is optional.
- **Quotes, numbers and named sources get lifted.** The Princeton GEO study measured
  quotations +40.9%, statistics +30.6% and cited sources +27.5%.

Building this repo also corrected one widely repeated claim. Semrush did **not** find
promotional tone to be the biggest penalty for AI citations. Its study found that
*non-promotional* tone correlated negatively, and Semrush suspects a confound. The skills still
ban hype, for honest reasons: hype wastes the sentence an AI would quote, and it breaks
advertising rules.

## What the scripts catch

**`geo_lint.py`** on a typical first draft ([`examples/body-before.html`](examples/body-before.html)),
excerpt:
```
FAIL article: TikTok embed: it is a blockquote plus a script, so a crawler sees an empty quote. Screenshot it, write the claim as text and link out
FAIL article: structured data says 'Is it safe to use soap on cast iron?' but the visible page does not. Nothing may live only in JSON-LD
FAIL article: 0 interactive components (need 2): accordion, decision tree, tabs, quiz, comparison table or steps, placed where the reader has to choose
FAIL line 2: body opens with <nav>, not a prose paragraph. With no SEO description or summary set, many themes build the meta description from the start of the body, and AI answers lift the first sentence. Open with the direct answer in a <p>.
FAIL line 6: Liquid '{{ shop.name }}' in the body. Shopify does not render Liquid in article bodies, so readers see the code
FAIL line 8: back-reference 'As mentioned above': each section must make sense if an AI quotes it alone; name the thing again instead
FAIL line 9: video has no visible text summary after it. Crawlers cannot watch video; add 3 to 5 standalone bullet points naming the expert
...
17 FAIL, 24 WARN. Fix the FAILs and run again.
```
The rebuilt article ([`examples/body.html`](examples/body.html), made by `widgets.py` from
[`examples/article.json`](examples/article.json)) passes with one warning to read: it has no
video. Full output: [`examples/lint-before.txt`](examples/lint-before.txt).

**`verify_live.py`** on a published page where the SEO description didn't save and the editor
escaped a widget, excerpt (full output: [`examples/verify-bad.txt`](examples/verify-bad.txt)):
```
FAIL meta description is 'Yes, you can use soap on cast iron: a few drops of ordinary dish soap and warm water will not strip a seasoned pan. Lodg', not the description_tag you set. The theme may be falling back to the summary or body text; check the metafield saved
FAIL escaped widget markup (&lt;details ...) on the page: the body was saved as text
```

**`refresh_finder.py`** on a live post's own Search Console queries (excerpt from
[`examples/refresh-plan.md`](examples/refresh-plan.md)):
```
## ADD: new sections or answers (1)
- **how to clean cast iron after cooking steak** (240 impressions, position 16.2, CTR 0.8%). Missing: steak. Suggested heading: "How do you clean cast iron after cooking steak?"
## SLIPPING: position worse by 3 or more (1)
- **can you put cast iron in the dishwasher**: 5.2 to 8.9 (1,240 impressions, position 8.9, CTR 0.7%)
```

**`style_picker.py`** sends "cast iron skillet price" and brand searches to product and brand
pages instead of the blog. **`schema_build.py`** refuses a rating without a named source, and
any name or answer that isn't visible on the page.

## The widgets

`widgets.py` builds these from a JSON spec. Each is HTML and CSS only, scoped under `.geo`, uses
the theme's font and takes its colours from the spec:

| Widget | What it is |
|---|---|
| accordion | `<details>` |
| decision tree | `:target`, with the first branch shown and its option highlighted by default |
| tabs | radio inputs, still keyboard-focusable |
| self-scoring quiz | a CSS counter, with every verdict printed as text |
| comparison table | a `<table>` with a caption and checkable cells |
| numbered steps | an ordered list, each step led by an action |
| jump nav | in-page links to each section |
| product card | add to cart with `/cart/add?id=<variant>`, no JavaScript |
| PDF card | a card linking to a PDF on an https URL |
| YouTube embed | with its required text summary |
| Quick answers | 4 to 6 short question-and-answer pairs |
| author block | a real name and the date it was last reviewed |

The outer card uses a full border and a soft tint, rows inside it are split by hairlines, and there is never a coloured stripe down one side.
`widgets.py --list` shows every field.

## Install

### claude.ai (no terminal)
1. Turn on code execution: **Create and edit files** in Settings > Capabilities.
2. Download both zips from [`dist/`](dist/) or the [latest release](../../releases/latest).
3. In Claude, go to **Customize > Skills**, click **+**, then **+ Create skill** > **Upload a
   skill**, and upload each zip. If you already have skills with the same names, delete or rename
   the old ones first.
4. On a Team or Enterprise plan, an organisation owner may need to turn on skills and code
   execution in the organisation settings first.
5. Start a chat, for example:
   - *"Here's my store profile. What should we blog about for cast iron care?"*
   - *"Write and build the article on whether you can use soap on cast iron."*

To publish straight to Shopify from Claude, connect the Shopify connector. Without it, the
skills give you the payload and the finished HTML to paste in.

### Claude Code
```bash
git clone https://github.com/MarketingManiac-Farhan/claude-shopify-geo-skills.git
mkdir -p ~/.claude/skills
cp -r claude-shopify-geo-skills/skills/* ~/.claude/skills/
```

### Just the scripts
```bash
A=skills/shopify-geo-article/scripts; E=skills/ecommerce-content-engine/scripts
python3 $E/style_picker.py --csv examples/keywords.csv --brand ironbark
python3 $A/widgets.py examples/article.json --out body.html
python3 $A/geo_lint.py body.html --profile examples/store-profile.json
python3 $A/publish_payload.py build --meta examples/article-meta.json --body body.html --out payload.json
python3 $A/publish_payload.py cart-link gid://shopify/ProductVariant/41110000000001
python3 $A/verify_live.py --live examples/live/page-good.html --payload examples/payload.json
python3 $E/schema_build.py --post examples/post.json --body body.html
python3 $E/refresh_finder.py --queries examples/gsc/page-queries-compare.csv --article body.html --brand ironbark
```
These need Python 3.8 or newer and nothing else. Tests: `python3 tests/test_scripts.py`

## Rules the skills follow

- **Nothing invented.** No made-up numbers, quotes, experts, reviews, ratings or search volumes.
  Each source is checked with a search and linked.
- **Answer first, and honest.** Every card says what the product won't do. Hype, urgency and
  fixed prices stay out of the HTML.
- **People decide.** Gate 1 approves the topic, products and style. Gate 2 approves the draft.
  New articles are created as drafts.
- **Add to cart means add to cart.** Buttons use `/cart/add`, which keeps the shopper's cart.
  Cart permalinks, which replace the cart and open checkout, are only for "Buy now".
- **Live URLs are kept.** A handle change on a live article is refused unless asked for, and then
  it's made with a redirect.
- **Advertorials are labelled as ads.** They carry no schema, aren't indexed, and never show a
  date that rewrites itself.
- **Store rules live in a profile file,** not in the skill, so one install serves every store.

## Limits

- `geo_lint.py` checks structure and wording, not truth. Its phrase lists are English.
- Themes and editors differ. Run the sentinel test in
  [`publishing.md`](skills/shopify-geo-article/references/publishing.md) once per store before
  trusting every widget.
- `style_picker.py` and `refresh_finder.py` match words, not meaning. A person confirms styles
  and checks synonyms.
- The decision tree highlights the chosen branch with `:has()`. Browsers without it show every
  branch instead.

## More from the same set

- [claude-design-director](https://github.com/MarketingManiac-Farhan/claude-design-director): website design direction where every choice cites a source, with offline checks for the look of AI-made sites
- [claude-seo-content-skills](https://github.com/MarketingManiac-Farhan/claude-seo-content-skills): monthly SEO content strategy, writing and client reports from Search Console data
- [claude-authority-stack](https://github.com/MarketingManiac-Farhan/claude-authority-stack): off-page SEO trackers and schema templates
- [claude-job-kit](https://github.com/MarketingManiac-Farhan/claude-job-kit): job posting triage and an ATS-safe CV checker

## Credits

See [NOTICE.md](NOTICE.md). The example store is fictional. Not affiliated with Shopify, Google,
OpenAI, Anthropic or Lodge.

## Licence

MIT. See [LICENSE](LICENSE).
