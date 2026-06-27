// E2E: anonymous centro-de-acopio self-registration -> appears on the public map.
const { chromium } = require("playwright");
const path = require("path");
const BASE = process.env.BASE || "http://localhost:8000";
const SHOTS = path.join(__dirname, "shots");
const CNAME = "Centro Prueba Petare " + (process.env.TAG || "L");

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1280, height: 1000 } });
  await page.goto(BASE + "/eden/acopio/registrar_centro", { waitUntil: "networkidle" });
  await page.fill("input[name=center_name]", CNAME);
  await page.fill("input[name=contact_name]", "Maria Gomez");
  await page.fill("input[name=phone]", "0212-7654321");
  await page.fill("input[name=address]", "Av. Principal de Petare, Caracas");
  await page.fill("input[name=lat]", "10.4900");
  await page.fill("input[name=lon]", "-66.8100");
  await page.screenshot({ path: path.join(SHOTS, "reg-01-form.png"), fullPage: true });
  await page.click("input[type=submit]");
  await page.waitForLoadState("networkidle");
  const ok = await page.evaluate(() => document.body.innerText);
  console.log("REGISTRO_OK=" + /Centro de acopio registrado/i.test(ok));

  await page.goto(BASE + "/eden/default/index", { waitUntil: "networkidle" });
  await page.waitForTimeout(2500);
  const home = await page.content();
  const markers = await page.$$eval(".leaflet-marker-icon", (e) => e.length).catch(() => 0);
  console.log("ON_MAP=" + home.includes(CNAME) + " MARKERS=" + markers);
  await page.screenshot({ path: path.join(SHOTS, "reg-02-home.png"), fullPage: true });
  await browser.close();
  console.log("REG_DONE");
})().catch((e) => { console.error("FATAL", e); process.exit(1); });
