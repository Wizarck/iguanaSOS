// Damnificado (ANONYMOUS) journey: no login. Must see a map of centros de acopio
// with markers + inventory. Screenshots to ./shots.
const { chromium } = require("playwright");
const path = require("path");
const BASE = process.env.BASE || "http://localhost:8000";
const SHOTS = path.join(__dirname, "shots");

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1280, height: 1000 } });
  const r = await page.goto(BASE + "/eden/default/index", { waitUntil: "networkidle" });
  console.log("ANON_HOME status=" + r.status());

  await page.waitForSelector("#acopio-map", { timeout: 15000 }).catch(() => console.log("NO_MAP_DIV"));
  await page.waitForTimeout(3500); // allow Leaflet + tiles to render

  const markers = await page.$$eval(".leaflet-marker-icon", (e) => e.length).catch(() => 0);
  const tiles = await page.$$eval(".leaflet-tile-loaded", (e) => e.length).catch(() => 0);
  const content = await page.content();
  const listText = await page.$eval("#acopio-list", (el) => el.innerText).catch(() => "");
  console.log("MARKERS=" + markers + " TILES_LOADED=" + tiles);
  console.log("HAS_LA_VEGA=" + content.includes("La Vega") + " HAS_AGUA=" + content.includes("Agua"));
  console.log("LIST=" + JSON.stringify(listText.slice(0, 220)));
  await page.screenshot({ path: path.join(SHOTS, "anon-home-map.png"), fullPage: true });

  if (markers > 0) {
    await page.click(".leaflet-marker-icon");
    await page.waitForTimeout(1200);
    const popup = await page.$eval(".leaflet-popup-content", (el) => el.innerText).catch(() => "");
    console.log("POPUP=" + JSON.stringify(popup.slice(0, 220)));
    await page.screenshot({ path: path.join(SHOTS, "anon-popup.png"), fullPage: true });
  }
  await browser.close();
  console.log("ANON_DONE");
})().catch((e) => { console.error("FATAL", e); process.exit(1); });
