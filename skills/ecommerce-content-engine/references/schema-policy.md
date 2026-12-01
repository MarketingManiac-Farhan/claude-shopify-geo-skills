# Structured data policy

Structured data helps Google's own features and helps search engines understand entities. A
controlled Ahrefs study (May 2026, 1,885 pages against 4,000 controls) found that adding it did
not raise AI citations. So:

- **Nothing lives only in markup.** Every name, question, answer and author in the JSON-LD must
  be in the visible text. `schema_build.py` fails if it isn't.
- **Markup matches the page.** No ratings without real reviews, and no claims the page doesn't
  make.
- **Check what the theme already prints.** Most Shopify themes output Article or BlogPosting
  markup on article pages, and Organization markup site-wide. Add only what's missing, so the
  page doesn't carry two conflicting Article blocks. `verify_live.py` (shopify-geo-article) lists
  the types already on the live page.

## By post style

| Style | Add | Notes |
|---|---|---|
| All organic posts | BlogPosting or Article (if the theme doesn't print it) | Use a real author name and real dates. Change `dateModified` only when the content changes. |
| 6. Pillar, and posts in a cluster | BreadcrumbList | Use the same names as the visible breadcrumb, or as the blog and post titles. |
| 1. Listicle of products or pages | ItemList | Item names must appear in the post. |
| 4. Single-product review | Product | Add `aggregateRating` only with real ratings and a named source. Offers usually belong on the product page. |
| 8. Advertorial | None | Ads get no structured data. |

## Not added by default

- **FAQPage.** Google stopped showing FAQ rich results on 7 May 2026. The markup is still valid
  and harmless, so add it only if the user asks, with `--include-faq`. The visible Quick answers
  block is what matters.
- **HowTo.** It has had no Google rich result since 2023. Write the visible steps.
- **Speakable.** There's no measured benefit.
- **VideoObject for videos you don't own.** It misrepresents ownership.

## Validate

Before publishing:
1. Run `schema_build.py`.
2. Paste the output into the Schema Markup Validator (validator.schema.org) or Google's Rich
   Results Test.
3. After publishing, check the live page has one coherent set of types.
