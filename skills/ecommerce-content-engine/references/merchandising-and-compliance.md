# Merchandising and compliance

A post that ranks but doesn't sell is a hobby. A post that sells by overclaiming is a liability.

## Choosing products (recommend at Gate 1)

- **Pick for relevance.** Choose the 1 to 4 products most relevant to this exact question, not
  the highest-margin or the newest. Mismatched products get ignored and cost trust.
- **Give a one-line reason for each.** For example: "The article is about stuck food, so the
  scrubber is the natural card." The user approves, swaps or reorders.
- **Match the buyer's stage:**
  - **Informational** ("how do I", "what is"): one soft card after the answer. The goal is trust
    and a return visit.
  - **Commercial** ("best", "vs", "worth it"): verdict first, then the product where it honestly
    wins, with the proof next to it.
  - **Transactional** ("buy", "price", "discount"): this isn't a blog post. Improve the product
    or collection page.

## Placement

- **Put each card where the content calls for the product,** never in a block at the end and
  never before the first H2.
- **Use one to four cards per post.** More than four reads as an advert.
- **Add one closing call to action** with the store's standing promise, worded exactly as the
  store words it. Mention the promise again near the first card as risk reversal.
- **Use real testimonials only,** each next to the objection it answers. Keep each one's source
  on file.
- **Don't fix prices in the HTML.** Prices change; static HTML doesn't. Write "From $X" or leave
  the price to the product page.

## Honesty rules

- **Never invent anything:** quotes, experts, studies, reviews, ratings, awards, press,
  "as seen in" logos, sales counts or stock levels.
- **Say what the product won't do.** One honest limit per card.
- **Product facts come from the maker's or supplier's spec.** Never guess a material, size or
  certification.
- **Only use rating markup** (`aggregateRating`) when there are real ratings with a source, such
  as the review app or its export. Invented review markup is a Google manual-action risk, and it's
  dishonest.
- **Ban the store's own red-line claims** with the profile's `claims_we_never_make` and
  `banned_phrases`.

## Regulated claims

Health, supplement, safety, financial and income claims carry the most legal risk. Follow the
law where the store sells:
- the FTC in the US;
- the ASA and CAP Code in the UK;
- the ACCC in Australia;
- the local equivalent elsewhere.

In practice:
- No disease, cure or prevention claims unless the product is authorised to make them.
- Soften to honest experience language, and flag anything borderline for the user.
- Disclose affiliate links and paid placements where they appear.
- Safety and medical passages are written straight and point to the right professional.

## Advertorials

Advertorials carry an Advertisement label at the top and a disclosure at the end, have no schema,
and show no self-updating dates. Full rules are in `post-styles.md`, section 8.
