# Putting the EGG website on Cloudflare, with live changes by Gemini

How it fits together:

```
You ask Gemini ──► Gemini edits the files ──► pushes to GitHub ──► Cloudflare rebuilds ──► live on egg.ie
   ("add the new                                  (tridneu/Siteegg)      (about 1–2 minutes)
    showreel")
```

Gemini, and anyone else working on the site, follows the house rules in `AGENTS.md` and `GEMINI.md` automatically. Those rules cover where things live, how to check a change, and what never to break (cookie consent, legal pages, accessibility).

---

## Step 1: Put the project on GitHub (done)

The project lives at **github.com/tridneu/Siteegg**. These steps are kept for reference.

1. Sign in at github.com, or create a free account, and click **New repository**.
2. Name it (this one is `Siteegg`), choose **Public** (GitHub Pages on a free plan needs it), and don't add a README. Click **Create repository**.
3. Upload the project, using either option.
   - **Easiest:** on the new repository page click **uploading an existing file**. Drag in **everything inside the `egg-site` folder except the `dist` folder**, then click **Commit changes**. Check that `.gitignore` and `.python-version` were uploaded. If your computer hides files starting with a dot, add them separately, or use the commands below.
   - **With commands** (inside the `egg-site` folder):
     ```
     git init -b main
     git add .
     git commit -m "First version of the new EGG website"
     git remote add origin https://github.com/tridneu/Siteegg.git
     git push -u origin main
     ```

## Step 1b: The GitHub display site (automatic)

The repository includes `.github/workflows/pages.yml`, which publishes a **display copy** of the site on GitHub Pages every time `main` changes: **https://tridneu.github.io/Siteegg/**. It's useful for showing the new site to people before egg.ie switches over.

- Turn it on once: in the repository go to **Settings**, then **Pages**, and under **Build and deployment** set **Source** to **GitHub Actions**. Then open **Actions**, choose **Publish display site to GitHub Pages** and click **Run workflow** (or re-run the failed first run).
- The display copy is hidden from search engines, so it won't compete with egg.ie on Google. Old addresses like /gareth forward to the right page.
- On a free GitHub plan, Pages needs the repository to be **public**. The code holds no passwords or private data; everything in it is shown on the website anyway.

## Step 2: Connect Cloudflare (once)

1. Sign in at dash.cloudflare.com, or create an account.
2. Go to **Workers & Pages**, then **Create application**, then choose **GitHub**. Approve access to the `tridneu/Siteegg` repository when GitHub asks.
3. Pick `Siteegg` and use these settings:

   | Setting | Value |
   |---|---|
   | Project name | `egg-website` |
   | Build command | `python3 build.py --plain` |
   | Deploy command | `npx wrangler deploy` |
   | Production branch | `main` |

4. Click **Save and Deploy**. After a minute or two the site is live at an address like `egg-website.<your-account>.workers.dev`. Open it and click around.

From now on, **every change pushed to `main` goes live automatically**. Changes pushed to any other branch get a **preview link** (the egg-website Worker, then **Previews**) without touching the live site.

## Step 3: Point egg.ie at it (when you're happy)

> ⚠️ **Protect your email first.** egg.ie email (info@, gareth@ and so on) depends on the domain's DNS records. If you move egg.ie to Cloudflare, make sure Cloudflare has imported **all** existing records, especially **MX** and the **TXT** records for SPF and DKIM, *before* you change nameservers. If in doubt, ask whoever manages your email to check the record list with you.

1. If egg.ie isn't on Cloudflare yet: in the dashboard click **Add a domain** and enter `egg.ie`. Cloudflare scans the existing records. Compare them with your current provider's list (Squarespace, or wherever the domain is registered), add anything missing, then change the domain's nameservers at the registrar to the two Cloudflare gives you.
2. Open the egg-website Worker, go to **Settings**, then **Domains & Routes**, then **Add**, then **Custom domain**. Add `egg.ie`, then add `www.egg.ie` too.
3. Visit egg.ie. Old addresses (like /ourwork, /gareth and old news links) redirect to the new pages automatically.

**Before cancelling Squarespace:** many photos are still loaded from the old Squarespace site. Ask Gemini to "move all Squarespace images into src/img and update site.json" (you'll need to download the images for it, or give it access), check the preview, then cancel.

---

## Making live changes with Gemini

### Option A: Gemini CLI on your computer (fastest)

Set up once:
1. Install Node.js (LTS) from nodejs.org.
2. In a terminal: `npm install -g @google/gemini-cli`
3. `git clone https://github.com/tridneu/Siteegg.git`
4. `cd Siteegg`, then `gemini`. Sign in with your Google account when asked.

Then just ask in plain English:
- "Change the phone number to +353 1 …"
- "Add Hallow Road series 2 to Our Work. The trailer is https://youtu.be/…, and the poster is in src/img/hallow2.jpg"
- "Add a news post about our IFTA nomination, dated today, with this text: …"
- "Make the red slightly darker"

Gemini makes the change, builds the site and gives you a preview address on your computer. When you're happy, say **"publish"**. It pushes to GitHub, and egg.ie updates a minute or two later.

### Option B: Jules in your browser (nothing to install, works from a phone)

1. Go to jules.google, sign in, and connect your GitHub account. Choose the `tridneu/Siteegg` repository.
2. Describe the change. Jules works on it in the cloud and opens a **pull request**.
3. Cloudflare builds a **preview** of that pull request's branch. Check it (egg-website Worker, then **Previews**).
4. On GitHub, open the pull request and click **Merge**. It goes live a minute or two later.

### Undoing a change

- Ask Gemini: "Undo the last change and publish." It reverts the commit and pushes.
- Or in Cloudflare: open the egg-website Worker, go to **Deployments**, and roll back to an earlier version. This is instant, but the next push will deploy over it, so also undo the change in GitHub.

## Checking a build yourself

```
python3 build.py --plain              # build exactly what Cloudflare builds
python3 -m http.server 8000 -d dist   # then open http://localhost:8000
python3 tests/contact_form_test.py    # optional: 21 automated checks of the contact test form
```
