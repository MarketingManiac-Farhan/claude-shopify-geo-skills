# Writing standard

## Shape of an article

```
<p>  The direct answer, sentence one. No preamble.
<p>  The honest limit: what this will not do, said before anyone asks.
[Jump nav]
<h2 id="...">A real question, phrased the way a person types it</h2>
<p>  A self-contained answer, 40 to 120 words, with no back-references.
[A widget where the reader has to choose something]
... repeat ...
<h2>Quick answers</h2>
<p><strong>Question?</strong> A 40 to 80 word answer.   (4 to 6 of these)
[Author block: who wrote it, what they do, when it was last reviewed]
```

## Answer first

The first sentence of the article, and the first sentence under every H2, is the answer. Then
comes the mechanism, then the caveat. Never the other way round.

- **Bad:** "Cast iron has made a comeback in recent years, and many cooks wonder whether soap is
  safe."
- **Good:** "Yes, you can use soap on cast iron: a few drops of ordinary dish soap will not strip
  a seasoned pan."

The first 160 characters of the body matter twice. They're what an AI answer lifts, and they're
what many Shopify themes print as the meta description when neither the SEO description nor
the summary is set.

## The self-contained passage rule

Write every section so that an AI quoting only that section gets something complete, correct
and attributable.

- Don't write "as mentioned above", "as discussed", "in the previous section" or "see above".
- Name the subject again instead of using a pronoun that points back up the page. Write "A slow
  feeder does not prevent bloat", not "It does not prevent it".
- Each passage carries its own qualifier. If a claim only holds for pans that are already
  seasoned, say so in the same sentence.
- Aim for 40 to 120 words per opening passage. Under 40 reads as a fragment. Over 120, the model
  has to choose what to cut, and that's where misquotes come from.

## What gets lifted

Princeton's GEO study measured these as raising a page's visibility in AI answers. Build them in
deliberately, and never invent one to hit a quota.

- **A named source.** "Lodge's care guide says today's dish soap is no longer strong enough to
  remove seasoning." Name the source, then state what it says. Link to the page.
- **A specific number.** Durations, counts, ages and temperatures. "Two to three minutes at a
  simmer" beats "a short while". Find a real number or drop the sentence.
- **A definition sentence.** For example: "Seasoning is oil baked onto the iron until it hardens
  into a thin coat."
- **An explicit negative.** "It will not fix a rusted pan on its own" is more quotable than any
  positive claim, because almost nobody else writes it.
- **A comparison table.** An AI answering "X vs Y" lifts the row.
- **Outbound links to real authorities:** the maker, a standards body, a university, or
  peer-reviewed work. Never link to a competitor's sales page, and never add a link just to look
  authoritative.

## What gets an article ignored

- **Hype.** Superlatives about your own product, urgency, exclamation marks. They waste the
  sentence an AI would quote, and in several markets they're an advertising-law risk.
- **Keyword stuffing.** Use the phrase once in the H2 and once in the answer.
- **Hedge stacking.** "May potentially help some pans in some cases" can't be quoted. Commit to
  the claim, or say the evidence is unsettled and why.
- **A buried answer.** Don't put it under history, context or a story.
- **Facts that exist only in JSON-LD or only in a video.** If it matters, it's in visible text.

## E-E-A-T in visible text

Experience, expertise, authoritativeness and trust have to be readable on the page, not just
marked up:

- Who wrote it, and what they actually do: "runs product testing", "answers the support inbox",
  "has cooked on these pans daily for six years". Use only facts the author confirms.
- What was tested or seen first-hand, stated plainly and never inflated.
- When the article was last reviewed, as a date.
- Borrowed authority is attributed, never absorbed into your own voice.
- The limits of your competence, said out loud: "That's a question for your doctor, not a
  purchase decision."

## Quick answers block

Write 4 to 6 `<p><strong>Question?</strong> Answer.</p>` pairs at the foot. Use plain paragraphs,
not a widget: this block exists to be lifted. Each answer:
- runs 40 to 80 words;
- is complete on its own;
- carries its qualifier;
- answers the question actually asked.

FAQPage markup is optional. Google stopped showing FAQ rich results on 7 May 2026, and adding
markup is not what gets the answers cited.

## Internal links

The floor for every article:
- two links to other articles on the blog;
- one link to a collection;
- one product link, placed after the reader knows what to look for.

Link on a phrase that describes the destination, never on "click here" or a bare URL. Each link
should be the next question a reader would have at that sentence.

## Voice

The store profile sets the voice (three words, house vocabulary, words to avoid). Whatever the
voice:

- **Lead with the honest answer, even when it costs a sale.** "We sell scrubbers, and a brush you
  already own does the same job" is the move that builds trust and gets quoted. Do it in every
  article.
- **Name the mechanism.** Not "helps with stuck food" but "heat loosens the bond between the food
  and the seasoning".
- **Give the reader a test they can run.** "Sticky means too much oil was left on before heating."
- **Write in the second person.** Put a short sentence after a long one. Don't stack adjectives.
- **Write safety, health and legal passages straight,** with no jokes.

## Self-review before the linter

1. **Read it as an AI answering the target question.** Which 60 words would you lift? If nothing
   lifts cleanly, the passages aren't self-contained.
2. **Read it as a tired customer at 11pm.** Do they get the answer in five seconds?
3. **Check the links.** Every outbound link resolves and supports the sentence it sits in, and
   every internal link matches a live handle.
4. **Check the video.** Its ID passes the oEmbed check (`components.md`), and the summary names
   the expert.
5. **Check the opening.** The first 160 characters of the body read as a sensible meta
   description, and you set the real one anyway.
6. **Run `geo_lint.py`.** Fix every FAIL and read every WARN.
