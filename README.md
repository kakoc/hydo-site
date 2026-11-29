# hydo-site

The web site of [hydo](https://github.com/kakoc/hydo), at [hydo.io](https://hydo.io). It is a
static site built with [Astro](https://astro.build).

## Run it

You need Node.js 24 (the version in `.nvmrc`).

```sh
npm install      # install the pinned packages from package-lock.json
npm run dev      # a local server at http://localhost:4321 that reloads on every change
npm run build    # the site, written to dist/
npm run preview  # serve dist/ locally, as the host will
```

## Publish

Every push to `main` builds and publishes the site through Cloudflare Pages. Cloudflare runs
`npm run build` and serves `dist/`.

## Write a post

Posts are Markdown files in `src/content/blog/`. The file name is the address:
`src/content/blog/first-bug.md` becomes `https://hydo.io/blog/first-bug/`. Each file starts with:

```yaml
---
title: "The post's title"
date: 2026-12-01
description: "One sentence for the list of posts, search results and link previews."
draft: true
---
```

A post with `draft: true` shows only under `npm run dev`, marked "Draft". The build leaves it
out of the site, the sitemap and the feed at `/rss.xml`. Set `draft: false` to publish it.

## Where things are

- `src/pages/index.astro`: the home page.
- `src/layouts/Base.astro`: the head, the top bar and the footer of every page.
- `src/styles/site.css`: the home page's styles, which every page uses; `pages.css` adds the
  blog's and the 404 page's.
- `src/generated/`: the drawing of runs on the home page, the wordmark and the GitHub mark, as
  SVG. `python3 -I scripts/build-fragments.py` writes them again; the drawing comes from a
  fixed seed, so it stays the same until the script changes.
- `public/`: files served as they are (icons, the social card, the video, `robots.txt`).

The site has no analytics and no trackers.

## License

Apache-2.0, as hydo. See [LICENSE](LICENSE).
