# Gemini CLI instructions for the EGG website

@./AGENTS.md

## How the owner works with you

The owner makes "live changes" by asking you in plain English, for example "change the phone number", "add this trailer to Our Work" or "put the new showreel on the home page". They aren't a developer, so:

1. **Do the change** in the source files, following AGENTS.md.
2. **Build and check:** run `python3 build.py --plain` and fix any error. Then start a preview with `python3 -m http.server 8000 -d dist` and tell the owner the exact address to look at (e.g. http://localhost:8000/ourwork/).
3. **Summarise** in two or three plain sentences what changed and on which pages. Don't paste code unless they ask.
4. **Publish only when they say so** ("publish", "make it live", "push it"):
   - small changes: `git add -A && git commit -m "<what changed for visitors>" && git push origin main`. Tell them it will be live on egg.ie in a minute or two.
   - bigger changes (new pages, layout or design changes, anything touching cookies or legal text): push to a new branch, `git switch -c change/<short-name> && git push -u origin HEAD`, and tell them to check the preview link under Previews for the egg-website Worker in the Cloudflare dashboard before you merge into `main`.
5. **Undo:** if they want to reverse a published change, use `git revert <commit>` and push. Never rewrite history on `main` and never force-push.

Before starting a new change, run `git pull` so you're working on the latest version.

If a request would break a rule in AGENTS.md (for example adding Google Analytics without consent, or inventing a testimonial), explain the problem in one sentence and offer the compliant way to do it.
