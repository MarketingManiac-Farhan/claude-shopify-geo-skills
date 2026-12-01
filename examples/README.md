# Worked example: Ironbark Skillet Co. (fictional)

One article taken from keyword to published-page check. Every output file here was made by running the scripts on these inputs.

| Step | Input | Script | Output |
|---|---|---|---|
| 1. Pick styles | `keywords.csv` | `style_picker.py` | `style-picks.md` |
| 2. Build the body | `article.json` | `widgets.py` | `body.html` |
| 3. Lint a bad draft and the rebuilt body | `body-before.html`, `body.html`, `store-profile.json` | `geo_lint.py` | `lint-before.txt`, `lint-after.txt` |
| 4. Build the publish payload | `article-meta.json`, `body.html` | `publish_payload.py` | `payload.json` |
| 5. Check the live page | `live/page-good.html`, `live/page-bad.html` | `verify_live.py` | `verify-good.txt`, `verify-bad.txt` |
| 6. Structured data | `post.json`, `body.html` | `schema_build.py` | `schema.html` |
| 7. Plan a refresh | `gsc/page-queries-compare.csv`, `body.html` | `refresh_finder.py` | `refresh-plan.md` |

Notes:
- `live/` holds two mock storefront pages: one where everything saved, and one where the SEO description did not save and the editor escaped a widget.
- The store, its products, author, IDs and Search Console numbers are invented. The cast iron facts in the article come from Lodge Cast Iron's care pages and America's Test Kitchen, linked in the article.
- The article has no video on purpose. A video ID has to pass the oEmbed check on the day you embed it, and an example cannot promise that.
