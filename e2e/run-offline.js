// E2E: offline-first. Load online (SW installs), go OFFLINE, view centers from
// cache + submit a reservation offline (queued), come back ONLINE -> it syncs.
const { chromium } = require("playwright");
const path = require("path");
const fs = require("fs");
const BASE = process.env.BASE || "http://localhost:8000";
const EMAIL = process.env.EDEN_ADMIN_EMAIL, PASSWORD = process.env.EDEN_ADMIN_PASSWORD;
const OUT = path.join(__dirname, "shots", "offline"); fs.mkdirSync(OUT, { recursive: true });
const NAME = "ZZ Offline " + Date.now().toString().slice(-6);

async function pickFirstReal(page, sel) {
  const val = await page.$$eval(sel + " option", (o) => { for (const x of o) if (x.value) return x.value; return ""; }).catch(() => "");
  if (val) await page.selectOption(sel, val);
  return val;
}

(async () => {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });
  const page = await ctx.newPage();

  // 1. ONLINE: load home, register + activate SW, prime caches
  await page.goto(BASE + "/eden/default/index", { waitUntil: "networkidle" });
  await page.evaluate(() => navigator.serviceWorker && navigator.serviceWorker.ready);
  await page.waitForTimeout(1500);
  await page.goto(BASE + "/eden/acopio/reservar", { waitUntil: "networkidle" });
  await page.waitForTimeout(1000);
  const swReady = await page.evaluate(() => !!(navigator.serviceWorker && navigator.serviceWorker.controller));
  console.log("SW_CONTROLLING=" + swReady);

  // 2. GO OFFLINE
  await ctx.setOffline(true);

  // 3. OFFLINE: home still shows the center list (served from cache)
  await page.goto(BASE + "/eden/default/index", { waitUntil: "domcontentloaded" }).catch(() => {});
  await page.waitForTimeout(2500);
  const listOffline = await page.$eval("#acopio-list", (el) => el.innerText).catch(() => "");
  console.log("OFFLINE_HOME_HAS_CENTERS=" + /La Vega/.test(listOffline));
  await page.screenshot({ path: path.join(OUT, "01-offline-home.png"), fullPage: true });

  // 4. OFFLINE: reservation form loads from cache; submit -> queued
  await page.goto(BASE + "/eden/acopio/reservar", { waitUntil: "domcontentloaded" }).catch(() => {});
  await page.waitForTimeout(1500);
  const formOffline = await page.$("textarea[name=items_requested]");
  console.log("OFFLINE_FORM_LOADED=" + !!formOffline);
  await pickFirstReal(page, "select[name=centro]");
  await page.fill("input[name=full_name]", NAME);
  await page.fill("input[name=phone]", "0414-5550000");
  await page.fill("textarea[name=items_requested]", "Agua x 2\nArroz x 1");
  await page.fill("input[name=pickup_date]", "30/06/2026");
  await pickFirstReal(page, "select[name=pickup_slot]");
  await page.click("input[type=submit]");
  await page.waitForTimeout(800);
  // DOM-based check (reading localStorage on an SW-served offline page is blocked
  // by the Playwright harness, though it works in real browsers).
  const savedMsg = await page.$eval("body", (b) => /guardada sin conexi/i.test(b.innerText)).catch(() => false);
  console.log("OFFLINE_SAVED_MSG=" + savedMsg);
  await page.screenshot({ path: path.join(OUT, "02-offline-reserva-guardada.png"), fullPage: true });
  await ctx.close();

  // 5. SYNC test on an ONLINE page (storage unrestricted): seed a queued
  //    reservation, fire 'online', and confirm it flushes to the server.
  const sctx = await browser.newContext();
  const s = await sctx.newPage();
  await s.goto(BASE + "/eden/acopio/reservar", { waitUntil: "networkidle" });
  await s.evaluate((nm) => {
    localStorage.setItem("acopio_pending_reservations", JSON.stringify([{
      centro: "1", full_name: nm, phone: "0414-5550000",
      items_requested: "Agua x 2\nArroz x 1", cedula: "",
      pickup_date: "30/06/2026", pickup_slot: "Mañana (8am-12pm)"
    }]));
    window.dispatchEvent(new Event("online"));
  }, NAME);
  let emptied = false;
  for (let i = 0; i < 15; i++) {
    const n = await s.evaluate(() => JSON.parse(localStorage.getItem("acopio_pending_reservations") || "[]").length);
    if (n === 0) { emptied = true; break; }
    await s.waitForTimeout(1000);
  }
  console.log("QUEUE_EMPTIED_AFTER_SYNC=" + emptied);
  await sctx.close();

  // 6. Verify on the server (admin sees the synced reservation)
  const actx = await browser.newContext();
  const a = await actx.newPage();
  await a.goto(BASE + "/eden/default/user/login", { waitUntil: "networkidle" });
  await a.fill("input[name=email]", EMAIL); await a.fill("input[name=password]", PASSWORD);
  await a.click("input[type=submit], button[type=submit]");
  await a.waitForLoadState("networkidle");
  await a.goto(BASE + "/eden/acopio/reservas", { waitUntil: "networkidle" });
  const synced = (await a.evaluate(() => document.body.innerText)).includes(NAME);
  console.log("SERVER_HAS_SYNCED_RESERVATION=" + synced);
  await actx.close();

  await browser.close();
  console.log("OFFLINE_DONE NAME=" + NAME);
})().catch((e) => { console.error("FATAL", e); process.exit(1); });
