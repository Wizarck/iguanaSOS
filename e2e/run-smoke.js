// Smoke E2E: verify the menu shows and every key module page loads (not 404),
// logged in as admin. Saves full-page screenshots to ./shots and prints a report.
const { chromium } = require("playwright");
const fs = require("fs");
const path = require("path");

const BASE = process.env.BASE || "http://localhost:8000";
const EMAIL = process.env.EDEN_ADMIN_EMAIL || "admin@acopio.local";
const PASSWORD = process.env.EDEN_ADMIN_PASSWORD || "ChangeMe123!";
const SHOTS = path.join(__dirname, "shots");
fs.mkdirSync(SHOTS, { recursive: true });

const shot = async (page, name) => {
  await page.screenshot({ path: path.join(SHOTS, name + ".png"), fullPage: true });
};

(async () => {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 } });
  const page = await ctx.newPage();

  // 1. anonymous home
  let r = await page.goto(BASE + "/eden/default/index", { waitUntil: "networkidle" });
  console.log("ANON_HOME status=" + r.status());
  await shot(page, "01-anon-home");

  // 2. login
  await page.goto(BASE + "/eden/default/user/login", { waitUntil: "networkidle" });
  await page.fill("input[name=email]", EMAIL);
  await page.fill("input[name=password]", PASSWORD);
  await Promise.all([
    page.waitForLoadState("networkidle"),
    page.click("input[type=submit], button[type=submit]"),
  ]).catch(() => {});
  await page.waitForTimeout(1500);
  await shot(page, "02-after-login");
  console.log("AFTER_LOGIN url=" + page.url());

  // 3. main menu items
  const menu = await page
    .$$eval("#menu a, nav a, .nav a, #main-menu a", (els) =>
      els.map((e) => e.textContent.trim()).filter((t) => t.length > 0)
    )
    .catch(() => []);
  console.log("MENU=" + JSON.stringify([...new Set(menu)]));

  // 4. key module pages
  const pages = {
    "org-organisation": "/eden/org/organisation",
    "inv-warehouse": "/eden/inv/warehouse",
    "inv-item": "/eden/inv/inv_item",
    "supply-item": "/eden/supply/item",
    "req-req": "/eden/req/req",
    "asset-asset": "/eden/asset/asset",
    "gis-index": "/eden/gis/index",
  };
  for (const [name, url] of Object.entries(pages)) {
    const resp = await page.goto(BASE + url, { waitUntil: "networkidle" }).catch((e) => ({ status: () => "ERR " + e.message }));
    const title = await page.title().catch(() => "");
    const body = await page.evaluate(() => document.body.innerText.slice(0, 160)).catch(() => "");
    const notFound = /not found|invalid request|unsupported|404/i.test(body);
    console.log(`PAGE ${name} ${url} -> ${resp.status()} | title="${title}" | notFound=${notFound}`);
    await shot(page, "03-" + name);
  }

  await browser.close();
  console.log("SMOKE_DONE");
})().catch((e) => {
  console.error("FATAL", e);
  process.exit(1);
});
