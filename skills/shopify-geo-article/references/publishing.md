# Publishing to Shopify

`scripts/publish_payload.py` builds the request. It never calls Shopify itself. Send the payload
one mutation at a time through whichever route you have:
- the Shopify connector in Claude (Admin GraphQL);
- the Shopify GraphiQL app;
- a custom app's Admin API token.

Read `userErrors` in every response.

## Look up the IDs first

Find the blog:

```graphql
query { blogs(first: 10) { nodes { id handle title } } }
```

Find a product's handle, image and variant IDs, for product cards and cart links:

```graphql
query { productByIdentifier(identifier: { handle: "chainmail-scrubber" }) {
  title handle
  featuredMedia { preview { image { url } } }
  variants(first: 10) { nodes { id title } } } }
```

Never guess an ID. The numeric part of a variant GID goes in the cart link.

## Cart links without JavaScript

- **Add to cart:** `/cart/add?id=<variant id>&quantity=1` adds the item to the shopper's
  existing cart and shows the cart. `widgets.py` uses this for the product card's button, and
  `publish_payload.py cart-link <variant GID>` prints it.
- **Buy now:** `/cart/<variant id>:<quantity>` is a cart permalink. Each time it's opened, it
  replaces the shopper's cart with only that item and goes straight to checkout. Use it only on a
  button labelled "Buy now". `publish_payload.py cart-link <variant GID> --buy-now` prints it.
- **Check `/cart/add` once on the store's theme** as part of the sentinel test below. A headless
  storefront may not support it.

## The meta description trap

Set both SEO metafields on every create and every update:
- `global.title_tag`: 60 characters or fewer.
- `global.description_tag`: 140 to 160 characters, written as the direct answer rather than a
  tease.

If they're empty, many themes use the article summary, and when there's no summary either, they
build the meta description from the start of the article body. That's why the body must open with prose. A body that opens with a widget gets a snippet made of
button labels. `publish_payload.py` refuses to build a payload without both fields.

## Create (draft by default)

```bash
python3 scripts/publish_payload.py build --meta article-meta.json --body body.html --out payload.json
```

The meta file's fields:
- **Required:** `blog_id`, `title`, `author` (a real person or a named team), `seo_title` and
  `seo_description`.
- **Optional:** `handle`, `summary`, `tags`, `image_url` and `image_alt`.

The payload's mutation is:

```graphql
mutation ArticleCreate($article: ArticleCreateInput!) {
  articleCreate(article: $article) {
    article { id handle title isPublished publishedAt }
    userErrors { field message code }
  }
}
```

New articles are created as drafts (`isPublished: false`). Pass `--publish` only after a person
has approved the draft.

## Update a live article

```bash
python3 scripts/publish_payload.py build --meta meta.json --body body.html --out payload.json \
  --update gid://shopify/Article/123456
```

- **Keep the handle.** The URL is the asset: it carries the links and rankings the article has
  earned. The script refuses a handle on an update unless you pass `--allow-handle-change`. With
  that flag it sets `redirectNewHandle: true`, so Shopify redirects the old URL.
- **Read before you rewrite.** Fetch the current body first
  (`article(id:) { body }`), keep what already ranks, and add what's missing.

## What survives in article body HTML

Behaviour varies with the theme and with how the body is saved (the Admin API or the rich text
editor). Before trusting any widget on a new store, run this sentinel test once:

1. Create a draft article through the API whose body contains one of each construct you plan to
   use: `<style>`, `<details>`, `<table>`, `<form>` with checkbox and radio inputs, `<iframe>`,
   `<nav>`, a `data-geo` attribute, and a `/cart/add?id=<variant id>&quantity=1` link.
2. Preview the draft on the storefront and save the page source.
3. Check that each construct arrived as markup, not as `&lt;` text, and that nothing was
   stripped. `verify_live.py` does most of this. Click the cart link once and confirm it adds
   to the cart without emptying it.
4. Delete the test draft.

Seen on stores we've tested:
- **API-saved HTML is kept as sent.** Attribute names are lowercased, so `viewBox` becomes
  `viewbox`; style SVG with CSS rather than case-sensitive attributes.
- **Liquid is not rendered.** `{{ shop.name }}` prints as text.
- **The rich text editor can rewrite markup** if someone opens and saves the article in the admin
  afterwards. Re-run `verify_live.py` after any manual edit.

## Images

- **Shopify CDN image URLs accept resize parameters.** `?width=400&height=400&crop=center` cuts
  the weight of product thumbnails a lot. The widget builder adds these to `cdn.shopify.com`
  product images.
- **Every image has** `alt`, `width`, `height` and `loading="lazy"`.

## PDFs and other files

1. Call `stagedUploadsCreate` with `resource: FILE` and the file's name and MIME type.
2. POST the file to the returned URL, with the returned parameters as form fields and the file
   last.
3. Call `fileCreate` with `originalSource` set to the returned `resourceUrl` and
   `contentType: FILE`.
4. Poll the file node until `fileStatus` is `READY`, then read its public CDN URL.
5. Version the file name (`-v1`, `-v2`). Don't replace a file in place: CDN caches can keep the
   old copy for a long time.

## Operating rules

- **One mutation at a time,** with its result read before the next.
- **Never retry a write a person rejected.**
- **Look up anything you're unsure of in the schema first.** With the Shopify connector, use its
  schema tool. Field names change between API versions.
- **Keep bodies under about 40 KB.** Large bodies slow the page.

## After publishing: verify the live page

1. Query the article back and confirm `isPublished`, and the handle, are what you expect.
2. Save the storefront page source (View source, then save, or `curl -L <url> > page.html`).
3. Run `python3 scripts/verify_live.py --live page.html --payload payload.json`. It checks:
   - the meta description is your `description_tag` rather than body text;
   - the `<title>` carries the `title_tag`;
   - the opening sentence and every widget arrived as markup;
   - the video iframe is present;
   - in-page links resolve.
4. **Submit the URL:** to Google Search Console (URL Inspection, then Request Indexing), and to
   Bing Webmaster Tools (ChatGPT search draws partly on Bing). Check the page appears in Brave Search
   within a few weeks; Claude's search draws on Brave.
5. **Link the new article** from at least one related live article or collection page, so it's
   found from day one.
