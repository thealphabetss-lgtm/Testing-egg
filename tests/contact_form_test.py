import subprocess, sys, time, json, os
from playwright.sync_api import sync_playwright
srv = subprocess.Popen([sys.executable, "-m", "http.server", "8774", "-d", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dist")], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1); B = "http://localhost:8774/"
DIST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dist")
def page_path(name):
    """Works with both builds: named files (contact/contact.html) and --plain (contact/index.html)."""
    named = f"{name}/{name}.html"
    return named if os.path.isfile(os.path.join(DIST, named)) else f"{name}/"
results, errs, captured = [], [], []
def check(name, ok, detail=""):
    results.append((ok, name, detail)); print(("PASS " if ok else "FAIL ") + name + (f"  [{detail}]" if detail else ""))
mode = {"reply": "ok"}
def route(r):
    u = r.request.url
    if u.startswith(B): return r.continue_()
    if "formsubmit.co" in u:
        captured.append({"url": u, "method": r.request.method, "body": json.loads(r.request.post_data or "{}")})
        if mode["reply"] == "ok": return r.fulfill(status=200, content_type="application/json", body='{"success":"true","message":"The form was submitted successfully."}')
        if mode["reply"] == "reject": return r.fulfill(status=200, content_type="application/json", body='{"success":"false","message":"This form needs Activation."}')
        return r.abort()
    return r.abort()
try:
  with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox"], executable_path=os.environ.get("CHROME_PATH") or None)
    ctx = b.new_context(viewport={"width": 1280, "height": 900})
    ctx.add_init_script("localStorage.setItem('egg-consent', JSON.stringify({v:1,media:false,ts:Date.now()}))")
    pg = ctx.new_page(); pg.on("pageerror", lambda e: errs.append(str(e))); pg.route("**/*", route)
    pg.goto(B + page_path("contact-test")); pg.wait_for_timeout(800)

    check("page is hidden from search engines", pg.locator('meta[name=robots][content*=noindex]').count() == 1)
    check("test banner names gareth@egg.ie", "gareth@egg.ie" in pg.inner_text(".test-banner"))

    # validation
    pg.fill("#t-email", ""); pg.click(".test-form button[type=submit]"); pg.wait_for_timeout(200)
    check("empty email is caught with a clear message", pg.is_visible(".form-error") and "valid email" in pg.inner_text(".form-error"), pg.inner_text(".form-error"))
    check("nothing sent when the form is invalid", len(captured) == 0)
    pg.fill("#t-email", "not-an-email"); pg.click(".test-form button[type=submit]"); pg.wait_for_timeout(200)
    check("badly formed email is caught", pg.is_visible(".form-error") and len(captured) == 0)

    # live preview
    pg.fill("#t-name", "Jane Producer"); pg.fill("#t-email", "jane@example.com"); pg.select_option("#t-svc", "VFX")
    pg.fill("#t-msg", "Testing the new contact form. 12 episodes, delivery March.")
    pg.wait_for_timeout(150)
    check("preview subject updates as you type", pg.inner_text('[data-pv="subject"]') == "VFX enquiry from Jane Producer [TEST]", pg.inner_text('[data-pv="subject"]'))
    check("preview shows reply-to address", pg.inner_text('[data-pv="email"]') == "jane@example.com")

    # successful send
    pg.click(".test-form button[type=submit]"); pg.wait_for_timeout(800)
    c = captured[-1] if captured else {}
    check("one request sent", len(captured) == 1)
    check("sent to gareth@egg.ie through FormSubmit", c.get("url") == "https://formsubmit.co/ajax/gareth@egg.ie", c.get("url"))
    body = c.get("body", {})
    check("email subject is correct", body.get("_subject") == "VFX enquiry from Jane Producer [TEST]", body.get("_subject"))
    check("replies go to the visitor", body.get("_replyto") == "jane@example.com" and body.get("email") == "jane@example.com")
    check("all fields included", all(k in body for k in ["name", "company", "email", "service", "message"]), ", ".join(sorted(body)))
    check("message text arrives intact", body.get("message") == "Testing the new contact form. 12 episodes, delivery March.")
    check("success message shown", "Sent." in pg.inner_text(".form-status") and "gareth@egg.ie" in pg.inner_text(".form-status"))
    check("button re-enabled after sending", pg.is_enabled(".test-form button[type=submit]"))

    # service says no (e.g. not yet activated)
    mode["reply"] = "reject"; pg.click(".test-form button[type=submit]"); pg.wait_for_timeout(800)
    st = pg.inner_text(".form-status")
    check("service refusal is explained", "Not sent." in st and "Activation" in st, st[:80])
    href = pg.get_attribute(".form-status a", "href") or ""
    check("email-app fallback goes to gareth@egg.ie", href.startswith("mailto:gareth@egg.ie?"), href[:40])

    # network down
    mode["reply"] = "down"; pg.click(".test-form button[type=submit]"); pg.wait_for_timeout(800)
    check("no connection is explained with a fallback", "couldn't be reached" in pg.inner_text(".form-status") and pg.locator(".form-status a").count() == 1)

    # bot trap
    n = len(captured); pg.evaluate("document.getElementById('t-hp').value='spam'"); mode["reply"] = "ok"
    pg.click(".test-form button[type=submit]"); pg.wait_for_timeout(400)
    check("spam-bot honeypot blocks sending", len(captured) == n)

    # the real contact page is unchanged
    pg.goto(B + page_path("contact")); pg.wait_for_timeout(500)
    check("real contact page still sends to info@egg.ie", pg.get_attribute("form.enquiry", "data-to") == "info@egg.ie")
    check("test page not in the menu or footer", pg.locator('a[href*="contact-test"]').count() == 0)

    b.close()
finally:
    srv.terminate()
print(f"\n{sum(1 for r in results if r[0])}/{len(results)} checks passed; js errors: {errs}")
