# Seva Fencing Contractor — Website Guide

A simple guide for keeping and publishing this website. No coding knowledge needed.

## What's in this folder

- `index.html` — home page
- `services.html` — fencing services
- `gallery.html` — project photo gallery
- `about.html` — about the business
- `contact.html` — contact details and quote form (sends to WhatsApp)
- `404.html` — "page not found" page
- `js/site.js` — small bits of interactivity shared by all pages (menu, gallery filter, photo viewer, quote form)
- `assets/logo/` — your logo and icon files
- `.stitch/designs/` — raw Google Stitch exports, kept for reference only (not part of the live site)
- `robots.txt`, `sitemap.xml`, `site.webmanifest` — helper files for search engines and mobile "add to home screen"

This is a **plain static website** — no database, no build step, no server software to install. Open `index.html` in a browser to see the site.

**Note:** The design was generated with Google Stitch and uses Tailwind (a styling tool) loaded from the internet. Pages need an internet connection to look right — without one they will appear unstyled.

## Putting it online — three easy options

**Netlify (easiest):** Go to netlify.com, sign up for free, and drag-and-drop this whole folder onto their dashboard. Your site goes live instantly with a free address, and you can add your own domain later.

**GitHub Pages:** Upload this folder to a free GitHub repository, then turn on "GitHub Pages" in the repository settings. It's free and reliable, but needs a GitHub account and a little more clicking around.

**Any regular web host (FTP/cPanel):** If you buy standard web hosting, log into its File Manager or an FTP program and upload all these files/folders into the main web folder (often called `public_html`). You don't need to upload the `.stitch` folder.

## Before you go live, please check

- **Social links:** Facebook, Instagram and YouTube buttons link to the official Seva Fencing pages.
- **Domain name:** The site is live on GitHub Pages at https://sevafencingcontractor.github.io/sevafencing-website/ — after any change, commit and push to the `main` branch and it updates within a minute or two. Once GoDaddy activates **sevafencing.in**, add a `CNAME` file containing `sevafencing.in`, set the custom domain in the repo's Settings → Pages, and add the GitHub Pages DNS records at GoDaddy.
- **Photos:** Gallery and hero images are AI-generated placeholders from Stitch — swap in real project photos when available.

## One more thing

Your phone numbers and address are already filled in from your business card — no need to touch those unless the details themselves change.

## Adding a new blog article

1. Copy one of the files in `.content/blog/` (for example `solar-plant-fencing.md`), give it a new name and `slug`, and write the new article. Always list the real news sources you used under `sources:`.
2. Add a header image URL for the new slug in `.content/blog/images.json`.
3. Run `python .content/build_blog.py` — it creates the page in `blog/`.
4. Add a card for it on `blog.html` (and optionally in the "Latest From Our Blog" section of `index.html`), and add its URL to `sitemap.xml`.

The `.content/` and `.stitch/` folders are working files — they do not need to be uploaded to your web host.
