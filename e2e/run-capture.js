// Capture every screen (desktop + mobile) for an SME triage review.
// Usage: BASE=https://iguanasos.palafitofood.com EDEN_ADMIN_EMAIL=.. EDEN_ADMIN_PASSWORD=.. node run-capture.js
const { chromium } = require("playwright");
const path = require("path");
const fs = require("fs");
const BASE = process.env.BASE || "http://localhost:8000";
const EMAIL = process.env.EDEN_ADMIN_EMAIL || "admin@acopio.local";
const PASSWORD = process.env.EDEN_ADMIN_PASSWORD || "ChangeMe123!";
const OUT = path.join(__dirname, "shots", process.env.OUTDIR || "triage");
fs.mkdirSync(OUT, { recursive: true });

const DESKTOP = { width: 1280, height: 1200 };
const MOBILE = { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true };

async function shot(page, name) {
  await page.screenshot({ path: path.join(OUT, name + ".png"), fullPage: true });
  console.log("SHOT " + name);
}

async function openPopup(page) {
  // click first Leaflet marker and wait for the popup
  await page.waitForSelector(".leaflet-marker-icon", { timeout: 8000 }).catch(() => {});
  const m = await page.$(".leaflet-marker-icon");
  if (m) {
    await m.click();
    await page.waitForSelector(".leaflet-popup-content", { timeout: 5000 }).catch(() => {});
    await page.waitForTimeout(600);
  }
}

(async () => {
  const browser = await chromium.launch();

  // ---------- DESKTOP, anonymous ----------
  const ctxD = await browser.newContext({ viewport: DESKTOP });
  const d = await ctxD.newPage();

  await d.goto(BASE + "/eden/default/index", { waitUntil: "networkidle" });
  await d.waitForTimeout(2500);
  await shot(d, "01-home-desktop");
  await openPopup(d);
  await shot(d, "02-home-popup-desktop");

  await d.goto(BASE + "/eden/acopio/reservar", { waitUntil: "networkidle" });
  await d.waitForTimeout(800);
  await shot(d, "03-reservar-desktop");

  await d.goto(BASE + "/eden/acopio/registrar_centro", { waitUntil: "networkidle" });
  await d.waitForTimeout(800);
  await shot(d, "04-registrar-desktop");

  await d.goto(BASE + "/eden/default/user/login", { waitUntil: "networkidle" });
  await shot(d, "05-login-desktop");
  await ctxD.close();

  // ---------- MOBILE, anonymous ----------
  const ctxM = await browser.newContext(MOBILE);
  const m = await ctxM.newPage();

  await m.goto(BASE + "/eden/default/index", { waitUntil: "networkidle" });
  await m.waitForTimeout(2500);
  await shot(m, "06-home-mobile");
  await openPopup(m);
  await shot(m, "07-home-popup-mobile");

  await m.goto(BASE + "/eden/acopio/reservar", { waitUntil: "networkidle" });
  await m.waitForTimeout(800);
  await shot(m, "08-reservar-mobile");

  await m.goto(BASE + "/eden/acopio/registrar_centro", { waitUntil: "networkidle" });
  await m.waitForTimeout(800);
  await shot(m, "09-registrar-mobile");
  await ctxM.close();

  // ---------- DESKTOP, admin (management) ----------
  const ctxA = await browser.newContext({ viewport: DESKTOP });
  const a = await ctxA.newPage();
  await a.goto(BASE + "/eden/default/user/login", { waitUntil: "networkidle" });
  await a.fill("input[name=email]", EMAIL);
  await a.fill("input[name=password]", PASSWORD);
  await a.click("input[type=submit], button[type=submit]");
  await a.waitForLoadState("networkidle");
  const loggedIn = !/login/i.test(a.url());
  console.log("LOGIN_OK=" + loggedIn + " url=" + a.url());

  await a.goto(BASE + "/eden/acopio/reservas", { waitUntil: "networkidle" });
  await a.waitForTimeout(800);
  await shot(a, "10-reservas-desktop");

  // native Eden screens a centro uses to manage inventory
  await a.goto(BASE + "/eden/inv/warehouse", { waitUntil: "networkidle" });
  await a.waitForTimeout(1000);
  await shot(a, "11-inv-warehouse-desktop");

  await a.goto(BASE + "/eden/inv/inv_item", { waitUntil: "networkidle" });
  await a.waitForTimeout(1000);
  await shot(a, "12-inv-item-desktop");
  await ctxA.close();

  // ---------- MOBILE, admin (management) ----------
  const ctxAM = await browser.newContext(MOBILE);
  const am = await ctxAM.newPage();
  await am.goto(BASE + "/eden/default/user/login", { waitUntil: "networkidle" });
  await am.fill("input[name=email]", EMAIL);
  await am.fill("input[name=password]", PASSWORD);
  await am.click("input[type=submit], button[type=submit]");
  await am.waitForLoadState("networkidle");
  await am.goto(BASE + "/eden/acopio/reservas", { waitUntil: "networkidle" });
  await am.waitForTimeout(800);
  await shot(am, "13-reservas-mobile");
  await ctxAM.close();

  await browser.close();
  console.log("CAPTURE_DONE -> " + OUT);
})().catch((e) => { console.error("FATAL", e); process.exit(1); });
