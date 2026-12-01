# The 8 post styles

Pick the style that matches what the searcher wants. `scripts/style_picker.py` gives a first pass
from the keyword's wording; a person confirms it at Gate 1. Every style follows the shared rules:

- the answer comes first;
- H2s are phrased as questions;
- there's a table where options are compared;
- there's a Quick answers block;
- product cards go only where the content calls for the product;
- there's an author block with a real name and a review date.

| The search looks like | Style | Product approach |
|---|---|---|
| "best ways to", "ideas for", "tips", "10 ways" | 1. Listicle | Products appear as items only where they fit |
| "how to", "how do I" | 2. How-to | The product is what makes a step easier |
| An expert's or creator's name plus a topic | 3. Authority | The product is one way to follow the expert's published method |
| "X vs Y", "best X for Y", "review", "worth it" | 4. Comparison | The verdict comes first; the product wins only where it honestly wins |
| "what is", "why does", "can you", "how long" | 5. Question / answer | One soft card after the answer |
| "complete guide", "everything about", "guide to" | 6. Pillar guide | Links down to every narrower post |
| "myths", "is it true", "why is my X not working" | 7. Myth-busting / problem-solver | The product is part of the fix, never the whole answer |
| Paid traffic: ad landing page, launch story | 8. Advertorial | Labelled as an ad; no schema; kept out of the blog |
| "buy", "price", "discount", "near me", or the brand name | Not a blog post | Improve the product, collection or brand page instead |

## 1. Listicle
Number an H2 for each item. Each item stands alone, so an AI can quote one without the rest. The
intro says in one paragraph what the list is and who it's for. Products are items, or appear
inside items, only where they fit. Close with Quick answers.

## 2. How-to
Open with the whole method in two or three sentences, then a "what you need" list, then numbered
steps (the `steps` widget), then the common mistakes. The product is the thing that makes one
step easier. HowTo markup has had no Google rich result since 2023; the visible steps are what
count.

## 3. Authority
This style borrows demand around a known expert. Structure:
1. Who they are and why they're credible.
2. Their method, broken into numbered points.
3. Where the product fits that method.

Reference only real people and their published methods. Read or watch their own material first,
and link to it. Never invent a quote, an endorsement or a partnership. If you can't verify a
claim about them, cut it.

## 4. Comparison / "best X for Y"
This is money content. Give the verdict first. Then:
- a comparison table, mandatory, where every cell is a checkable specific;
- honest pros and cons for each option;
- a "which should you choose" section keyed to real buyer situations: budget, use, skill and
  space.

The store's product wins only on the criteria where it really wins, and the post says where a
competitor's type of product is the better choice. That honesty is what converts, and it's what
gets quoted.

## 5. Question / answer
The first 40 to 60 words are a complete standalone answer. Then come the reasons, the edge cases
and a worked example. Use one soft product card.

## 6. Pillar guide
This is the top of a cluster. It has:
- a jump nav;
- many sections that each stand alone;
- several tables or lists;
- a link down to every narrower post in the cluster, each of which links back up.

It can be longer than other posts, but not padded. Add BreadcrumbList markup if the theme
doesn't print it.

## 7. Myth-busting / problem-solver
Each section runs **myth, truth, why** or **symptom, cause, fix**. Lead with the most common myth
or symptom. These posts get linked and quoted because they correct something. The product is part
of the fix, never the whole answer.

## 8. Advertorial
An advertorial is story-led sales copy for cold paid traffic. It's built to convert from ads, not
to rank.

**Pick one angle at Gate 1:**
- **News or report.** Third person, built around a real news peg. It must not imitate a real
  outlet's name, logo or layout.
- **Founder story.** First person, built from the founder's real history, in their own words.
- **"I tried it".** Only with a real person's real experience, and only with their permission.
- **Problem or exposé.** "The real reason X won't go away."
- **List.** "5 reasons people are switching to X."

**The backbone:**
1. An **Advertisement** label at the top, and the hook headline.
2. A lead that delivers the hook in the first lines.
3. The problem, and the alternative people use now.
4. The mechanism: the reason the product works. This is the heart of the piece.
5. The product as the answer, with plain specs.
6. Proof: real reviews with their source on file, real numbers, real press. Put each review next
   to the objection it answers.
7. A comparison against the alternative on the buyer's real criteria.
8. Two to four calls to action.
9. The disclosure at the end: that this is a paid advertisement, plus any locally required
   wording.

**Rules that don't bend:**
- Advertising law applies: FTC (US), ASA (UK), ACCC (Australia) or your market's equivalent.
- No invented quotes, experts, studies, awards, press or testimonials.
- Health, efficacy and income claims carry the most risk. Soften them to honest experience
  language and flag them for the user.
- **No self-updating dates.** A script that rewrites the date to today makes an ad pass as
  today's news. Print the real publish date. `geo_lint.py --mode advertorial` fails on such a
  script.
- **No fake scarcity.** "Check availability" is fine. A countdown that resets is not.

**Distribution:** an advertorial lives as a standalone page (`pageCreate`), not a blog article.
- Keep it out of navigation and don't link to it internally.
- Don't submit it for indexing.
- Hide it from search with Shopify's own metafield, set in the `pageCreate` input:
  `{namespace: "seo", key: "hidden", type: "number_integer", value: "1"}`. Shopify then adds
  noindex and nofollow and drops the page from the sitemap. On other platforms, add a `noindex`
  robots tag through the theme or an SEO plugin.
- Add no structured data.
