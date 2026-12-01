# Writing craft

Read this before writing a single sentence.

## Practitioner voice

Write like the person who packs the orders and answers the support inbox, not like a content
writer:
- They have opinions and say them.
- They name the mechanism.
- They give the reader a test to run tonight.
- They say when the product isn't the answer.

A content writer surveys the topic from above and commits to nothing.

- **Content writer:** "There are many factors to consider when choosing a skillet."
- **Practitioner:** "Buy the 10-inch first. It fits two steaks or four eggs and still goes in a
  standard oven with the handle on."

## Never invent experience

First-person stories, test results and "we found" claims come only from the store's real people,
in facts they confirm. If you don't have one, write without it. "In our testing" is a claim;
make it only when someone did the testing.

## Plain style

- **Short sentences.** Aim for an average under 20 words. Follow a long sentence with a short one.
- **Active voice.** "Soaking rusts the pan", not "rust is caused by soaking".
- **Specifics over adjectives.** "Two to three minutes at a simmer", not "a quick simmer".
- **Contractions where natural.** Read it aloud; if it sounds like a white paper, rewrite it.
- **One idea per paragraph.** Three to four sentences at most.
- **Market spelling and units,** from the store profile.

## Headings and paragraphs

- **H2s are the questions people ask,** phrased the way they type them.
- **Answer the heading in its first sentence.** The first sentence under a heading answers that
  heading. If you could delete the heading and the first sentence still made sense as an intro,
  rewrite it.
- **No label headings,** such as "Introduction", "Overview" or "Conclusion".

## Named entities

Use three to five real, checkable names per 1,000 words: the maker, a standards body, a named
expert, a study, a tool. Link to each one's own page. Never write "studies show" or "experts
say". Name the study or the expert, or cut the sentence.

## Banned phrasing

The linter (`geo_lint.py` in shopify-geo-article) fails these, and the store profile can add more:

- **Filler:** delve, dive in, deep dive, tapestry, embark, unleash, "unlock the", "elevate
  your", "navigate the", "it's worth noting", "needless to say".
- **Openers:** "in today's", "in the world of", "when it comes to", "have you ever wondered",
  "look no further", "it's no secret", "are you tired of".
- **Conclusions:** "in conclusion", "to sum up", "in summary", "at the end of the day".
- **Vague attribution:** "studies show", "research shows", "experts say".
- **Back-references,** which break self-contained sections: "as mentioned above", "as discussed",
  "in the previous section".

It warns on hype and urgency: "best-ever", "must-have", "game-changer", "revolutionary",
"hurry", "limited time", "selling out". It also warns on exclamation marks.

**Punctuation:** no em dashes and no double hyphens. Use a comma, colon, full stop or brackets.
For ranges, write "5 to 10".

## Dates and numbers

- **No year-stamped statistics** that will date the post ("in 2026, 64% of shoppers..."), unless
  the year is the point and the source is linked.
- **Put each number's source in the same sentence,** or link it.
- **Round honestly.** Don't write 64.37% when the source says "about two thirds".
