# Reading and recovering the corpus

This document is for anyone who needs the texts after the blog itself is gone, whether next year or decades from now.

## The quickest route: the derived files

Each snapshot has a `derived/` folder generated from the export:

- **`index.csv`** — one row per published post or page: date, type, title, original URL, word count, labels. Opens in any spreadsheet.
- **`posts.jsonl`** — one JSON object per line, one line per published post or page, ordered by publication date. Fields: `id`, `type` (`POST` or `PAGE`), `title`, `url`, `published`, `updated`, `labels`, `words`, `content_sha256`, `html` (the post body exactly as stored by Blogger) and `text` (a plain-text rendering, with styles, scripts and inline graphics removed).

```python
import json
for line in open("derived/posts.jsonl", encoding="utf-8"):
    post = json.loads(line)
    print(post["published"][:10], post["title"], post["words"])
```

Comments, and any drafts or trashed posts, are not in `derived/`. They are in the export.

## The authority: the export

`export/Takeout/Blogger/` is the Google Takeout export, every file byte for byte:

| Path | Contents |
|---|---|
| `Blogs/Epistemic Forge/feed.atom` | every post and page (and drafts, when Google includes them) |
| `Comments/Epistemic Forge/feed.atom` | every comment |
| `Blogs/Epistemic Forge/theme-layouts.xml` | the blog's theme |
| `Blogs/Epistemic Forge/followers.csv` | followers, as Google lists them |
| `Albums/…` | images uploaded to the blog, each with a JSON metadata file |

The feeds are Atom 1.0 XML (namespace `http://www.w3.org/2005/Atom`) with Blogger extensions (namespace `http://schemas.google.com/blogger/2018`). Each `<entry>` is one post, page or comment:

| Element | Meaning |
|---|---|
| `blogger:type` | `POST`, `PAGE` or `COMMENT` |
| `blogger:status` | `LIVE` (published), `DRAFT`, or `SOFT_TRASHED` |
| `blogger:filename` | path on the blog, e.g. `/2026/12/map-your-foundations.html` |
| `blogger:parent` | for a comment, the post it belongs to |
| `title`, `published`, `updated` | as named; times in ISO 8601 |
| `content type="html"` | the full body as HTML |
| `category term="…"` | the post's labels |

The feed's own `<id>` holds the Blogger blog id.

To restore the blog on Blogger, use **Settings › Manage blog › Import content** with the posts feed, and the theme editor with `theme-layouts.xml`. To publish elsewhere, convert entries from `posts.jsonl` or the feeds.

## Images

Images uploaded through Blogger are in `Albums/`. Posts refer to them by their Google-hosted URLs, so a rebuilt site needs those links pointed at the local copies. `SNAPSHOT.json` records how many image references the published posts contain and on which hosts. Most Epistemic Forge figures are inline SVG or HTML and live inside the posts themselves.

## Rendering a post

A post's `html` is a complete fragment, usually with its own `<style>` block. Wrapping it in a minimal page displays it as published:

```python
import json, html
post = json.loads(open("derived/posts.jsonl", encoding="utf-8").readline())
page = f'<!DOCTYPE html><meta charset="utf-8"><title>{html.escape(post["title"])}</title>{post["html"]}'
open("post.html", "w", encoding="utf-8").write(page)
```

Interactive posts carry their scripts inline and run in any modern browser.

## What is not here

Linked external sources are pages on other sites that may change or disappear. The Internet Archive (https://web.archive.org) is the first place to look for them.
