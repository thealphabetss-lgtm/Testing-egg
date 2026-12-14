# EGG Post Production & VFX: website

**Display site (GitHub Pages):** https://tridneu.github.io/Siteegg/ (updates automatically on every push to `main`).

**Going live and editing with Gemini:** see [DEPLOY.md](DEPLOY.md). Rules for AI editors: [AGENTS.md](AGENTS.md) (Jules and other agents) and [GEMINI.md](GEMINI.md) (Gemini CLI).

Display copy on GitHub Pages: `.github/workflows/pages.yml` builds `python3 build.py --plain --display --base=/<repo>/` on every push to `main`.

Cloudflare builds the site with `python3 build.py --plain`, which writes standard `index.html` files. Plain `python3 build.py` writes named files (`home.html`, `stream/stream.html`) for browsing straight from a folder.


A fast, static site with no CMS and nothing to patch. Every page is a single HTML file.

## What's here

```
content/site.json   all the words, projects, videos, team, news. Edit this.
src/site.css        design: black theme, Inter Light (colours listed at the top)
src/site.js         dropdown menus, animations, video player, Stream filters, contact form
build.py            turns the above into the finished site
dist/               the finished site. Upload this folder.
```

## Pages (URLs)

| URL | Page |
|---|---|
| egg.ie/ | Home: full-width studio image, The Story of EGG, recent work, services, reels, founders, tax, news |
| egg.ie/stream/ | EGG Stream: both showreels plus all 23 trailers, filterable by Series / Film / Animation |
| egg.ie/ourwork/ | Project grid with trailers (same address as the old site) |
| egg.ie/picture/, /sound/, /vfx/ | Service pages with leads, service lists, reels and selected work |
| egg.ie/team/ | Founders plus all 17 team members with photos |
| egg.ie/tax-incentives/ | Section 481 routes, why Ireland, co-production contacts |
| egg.ie/latest/ and /latest/<post>/ | News, one page per post |
| egg.ie/contact/ | Enquiry form, both studios with maps |

## Adding a new section (e.g. egg.ie/careers)

1. In `build.py`, copy a page function (for example `page_latest`) and rename it `page_careers`.
2. Add it to `PAGES` near the bottom: `"careers": ("Careers", page_careers, {}),`
3. To show it in the menu, add `{"label": "Careers", "path": "careers", "desc": "Join the team"}` to one of the dropdown groups (`Services`, `Work`, `Studio`) under `nav` in `content/site.json`. You can also add a new group: `{"label": "More", "children": [ ... ]}`.
4. Run `python3 build.py`.

Nested paths work too, for example `"stream/vfx"` gives egg.ie/stream/vfx/.

## File names

Each page file is named after its page: `home.html`, `stream/stream.html`, `picture/picture.html`, `latest/<article>/<article>.html` and so on. Open `dist/home.html` to browse the whole site straight from the folder.

When hosted on Netlify or Cloudflare Pages, `_redirects` still serves each page at a clean address (egg.ie/stream/ shows `stream/stream.html`). On a host that doesn't read `_redirects`, run `python3 build.py --plain` to build with standard `index.html` files instead.

## Build and preview

```
python3 build.py                 # build for hosting
python3 -m http.server -d dist   # preview at http://localhost:8000/home.html
python3 build.py --plain         # standard index.html files instead of named ones
```

## Going live

1. Drag the `dist` folder onto Netlify or Cloudflare Pages (both free for a site this size) and point egg.ie at it.
2. `_redirects` sends the old Squarespace addresses (old news URLs, /gareth and so on) to the new pages, so links and Google rankings carry over. On other hosts, set up the same redirects there.
3. `sitemap.xml` and `robots.txt` are generated for you.

## Legal and privacy (built in)

| URL | Page |
|---|---|
| /privacy/ | Privacy Policy (GDPR) |
| /cookies/ | Cookie Policy, with a button to change settings |
| /terms/ | Website Terms of Use (Irish law) |
| /accessibility/ | Accessibility Statement (WCAG 2.2 AA) |
| /legal/ | Company information (Companies Act 2014 and e-commerce disclosures) |

How it works:
- **Cookie banner:** shown on a visitor's first visit. "Accept all", "Reject all" and "Settings" are given equal weight, as the Data Protection Commission requires. The banner never blocks the page.
- **Blocked until consent:** YouTube, EGG Stream and Google Maps don't load until the visitor agrees. Without consent, videos and maps show a short notice with "Play this video", "Show map" or "Open on YouTube / Google Maps" instead.
- **Saved choice:** the choice is kept in the visitor's browser for six months (`consent_days` in site.json), then they're asked again. "Cookie settings" in every footer lets them change it.
- **Fonts:** the fonts are self-hosted (`dist/assets/fonts`), so no visitor data goes to Google Fonts.
- **Footer:** every page shows the registered company name, number and registered office.

Text lives in `content/legal/*.html`. Company details live under `legal` in `content/site.json`.

**Please also:**
- Check the company numbers (383119 and 561576) and registered offices against the CRO register at core.cro.ie. I took them from public company-lookup sites.
- Have a solicitor review the privacy policy, cookie policy and terms. They're written for this site as built, but they aren't legal advice.
- If you add analytics (e.g. Google Analytics), add a category to the cookie settings and block it until consent. Analytics cookies need consent in Ireland.
- Make sure staff are happy for their photos to be used.
- Make sure EGG has the rights (or the producers' permission) to show each trailer and piece of key art.

## Before launch

- **Images:** photos and key art currently load from EGG's Squarespace CDN. Before you cancel Squarespace, download them into `dist/assets/` and update the URLs in `site.json`. Higher-resolution originals from EGG will look better still.
- **Showreels:** these play from eggstream.tv. Check that the Kollaborate share links allow embedding. If they don't, the player still has an "Open on EGG Stream" link, or upload the masters to Vimeo and change `host`/`video` in `site.json`.
- **Contact form:** for now it opens the visitor's email app. For a proper form, use Netlify Forms (add `data-netlify="true"` to the form) or Formspree.
- **Project types:** Series, Film and Animation were assigned by me. Please check them, especially The Sparrow, Girls and Boys and Borderline.
- **Faithless series 2 trailer** (`nTaq-Yn6KkY`) was recovered from a broken link. Check it's the right video.

## Brand, clients and testimonials

- **Header logo:** the header shows EGG's real red logo, loaded from the current site's image host (`site.logo` in site.json). If it can't load, a text wordmark appears instead.
- **EGG red:** set once in `src/site.css` as `--red`, with a brighter `--red-ink` for small text so it stays readable on black. Change those two values to match the logo exactly.
- **Client strip:** Netflix, Apple TV and Sony logos come from Simple Icons (CC0, files in `src/logos`). Amazon, BBC, Disney+, Warner Bros, Lionsgate, TriStar and AMC have no openly licensed logo, so they show as names. To add a logo, put `<name>.svg` in `src/logos` and add `"logo": "<name>"` to that client in site.json. Company logos are trademarks, so it's good practice to confirm each client is happy to be listed.
- **Testimonials:** "What our collaborators say" uses the quotes from the old site. Longer quotes are shortened to their opening words, ending in "…".
- **Moving strips:** both strips have a pause button and stop when you hover over them.

## Contact form test (sends to gareth@egg.ie)

`/contact-test/` (file: `contact-test/contact-test.html`) is a hidden copy of the contact form that emails each enquiry straight to **gareth@egg.ie** through FormSubmit, a free form-to-email service. It isn't linked anywhere on the site, and search engines are told not to list it.

To test:
1. Upload the site (or run `python3 -m http.server -d dist`) and open `/contact-test/contact-test.html`.
2. Enter your email address and press **Send test enquiry**. A panel next to the form shows exactly what the email will contain.
3. **First time only:** FormSubmit emails gareth@egg.ie asking to activate the form. Click **Activate Form**, then send one more test. After that, tests arrive straight away.
4. Opened straight from a folder on your computer, the form can't use FormSubmit, so it opens your email app with the same message to gareth@egg.ie instead.

To change the test address, edit `contact_test.to` in `content/site.json` and rebuild.

Automated test: `python3 tests/contact_form_test.py` (needs `pip install playwright` and `playwright install chromium`). It runs 21 checks: address, subject, reply-to, every field, error messages, the email-app fallback and the spam trap. It intercepts the request, so no real email is sent.

Before using FormSubmit on the real contact page, add it to the privacy policy as a service that handles enquiries, since it would then receive visitors' details.

## Phones and tablets

- **Images:** every image has several sizes (300 to 2500 px wide), so phones download small, fast files and large screens get sharp ones. If an image fails, the site retries once with a standard size. If that also fails, it shows a dark panel, never a broken-image icon.
- **Videos:** videos play inline on iPhone (`playsinline`) and Android. On phones the player fills the screen width, and it fits the screen when the phone is turned sideways. Full screen is allowed.
- **Notches:** layouts respect the iPhone notch and home bar (safe areas).
- **Touch screens:** team photos show in colour, tap targets are at least 44 px, and play buttons are always visible.
- **Older phones:** iPhones before iOS 15.4 get working pop-ups (cookie settings and the video player), and older phones without modern image-shape support get correctly shaped images.
- **Home screen icon:** saving the site to an iPhone home screen gives it an EGG icon.
- **Tested:** every page at 320, 360, 375, 390, 412 and 430 px wide, iPad mini, phone landscape, laptop and desktop, with no sideways scrolling and every image displayed.

## Motion

Animations: headings rising in word by word, photos that wipe open, 3D tilt and a light sheen on video thumbnails, a red "Play" bubble that follows the mouse over videos, buttons that lean towards the mouse, the logo's entrance and glow, the hero reveal and slow zoom, parallax, sections fading in on scroll, the client marquee, count-up numbers, page fades, button sweeps, a header that hides on scroll, a progress line, and the player and filter transitions. They all switch off automatically for visitors whose device is set to reduce motion.
