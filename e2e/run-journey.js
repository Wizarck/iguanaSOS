// Journey E2E (distribuidor/admin): create real records through the UI and
// confirm they save and appear in lists. Screenshots to ./shots.
const { chromium } = require("playwright");
const path = require("path");
const fs = require("fs");

const BASE = process.env.BASE || "http://localhost:8000";
const EMAIL = process.env.EDEN_ADMIN_EMAIL || "admin@acopio.local";
const PASSWORD = process.env.EDEN_ADMIN_PASSWORD || "ChangeMe123!";
const SHOTS = path.join(__dirname, "shots");
fs.mkdirSync(SHOTS, { recursive: true });
const shot = (page, n) => page.screenshot({ path: path.join(SHOTS, n + ".png"), fullPage: true });

async function login(page) {
  await page.goto(BASE + "/eden/default/user/login", { waitUntil: "networkidle" });
  await page.fill("input[name=email]", EMAIL);
  await page.fill("input[name=password]", PASSWORD);
  await page.click("input[type=submit], button[type=submit]");
  await page.waitForLoadState("networkidle");
}

async function fillIfPresent(page, selector, value) {
  const el = await page.$(selector);
  if (el) { await el.fill(value); return true; }
  return false;
}

async function createAndVerify(page, { label, createUrl, fields, listUrl, expect }) {
  await page.goto(BASE + createUrl, { waitUntil: "networkidle" });
  for (const [sel, val] of fields) await fillIfPresent(page, sel, val);
  await shot(page, "form-" + label);
  await page.click("input[type=submit]");
  await page.waitForLoadState("networkidle");
  await shot(page, "saved-" + label);
  // detect inline form errors
  const errs = await page.$$eval(".error, .error_wrapper, div.alert-error", els => els.map(e => e.textContent.trim()).filter(Boolean)).catch(() => []);
  await page.goto(BASE + listUrl, { waitUntil: "networkidle" });
  const content = await page.content();
  const ok = content.includes(expect);
  console.log(`${label}: created=${ok} errors=${JSON.stringify(errs).slice(0,180)}`);
  return ok;
}

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
  await login(page);

  await createAndVerify(page, {
    label: "organizacion",
    createUrl: "/eden/org/organisation/create",
    fields: [["#org_organisation_name", "Centro de Acopio La Vega"]],
    listUrl: "/eden/org/organisation",
    expect: "Centro de Acopio La Vega",
  });

  await createAndVerify(page, {
    label: "insumo",
    createUrl: "/eden/supply/item/create",
    fields: [["#supply_item_name", "Agua embotellada 1.5L"], ["#supply_item_code", "AGUA15"]],
    listUrl: "/eden/supply/item",
    expect: "Agua embotellada",
  });

  await browser.close();
  console.log("JOURNEY_DONE");
})().catch((e) => { console.error("FATAL", e); process.exit(1); });
