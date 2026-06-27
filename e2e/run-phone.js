// Validate: cedula removed from the form; duplicate detection now by phone.
const { chromium } = require("playwright");
const path = require("path");
const fs = require("fs");
const BASE = process.env.BASE || "http://localhost:8000";
const EMAIL = process.env.EDEN_ADMIN_EMAIL, PASSWORD = process.env.EDEN_ADMIN_PASSWORD;
const OUT = path.join(__dirname, "shots", "phone"); fs.mkdirSync(OUT, { recursive: true });
const TAG = "ZZP" + Date.now().toString().slice(-6);

async function api(page, data) {
  return page.evaluate(async (d) => {
    const body = Object.keys(d).map((k) => encodeURIComponent(k) + "=" + encodeURIComponent(d[k])).join("&");
    const r = await fetch("/eden/acopio/reservar_api", { method: "POST", headers: { "Content-Type": "application/x-www-form-urlencoded" }, body });
    return r.json();
  }, data);
}

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1100, height: 1000 } });

  // 1. reservar form has NO cedula field
  await page.goto(BASE + "/eden/acopio/reservar", { waitUntil: "networkidle" });
  const html = await page.content();
  console.log("CEDULA_REMOVED=" + !/name="cedula"/.test(html));
  console.log("PHONE_FIELD_PRESENT=" + /name="phone"/.test(html));

  // 2. two reservations, SAME phone (different formatting), different names
  const r1 = await api(page, { centro: "1", full_name: "ZZ Phone A " + TAG, phone: "0414-7778899", items_requested: "Agua x 1", pickup_date: "30/06/2026", pickup_slot: "Mañana (8am-12pm)" });
  const r2 = await api(page, { centro: "1", full_name: "ZZ Phone B " + TAG, phone: "04147778899", items_requested: "Arroz x 1", pickup_date: "30/06/2026", pickup_slot: "Tarde (12pm-5pm)" });
  console.log("INSERTS_OK=" + (r1.ok && r2.ok));

  // 3. admin sees both with duplicate badge (same normalized phone)
  await page.goto(BASE + "/eden/default/user/login", { waitUntil: "networkidle" });
  await page.fill("input[name=email]", EMAIL); await page.fill("input[name=password]", PASSWORD);
  await page.click("input[type=submit], button[type=submit]");
  await page.waitForLoadState("networkidle");
  await page.goto(BASE + "/eden/acopio/reservas", { waitUntil: "networkidle" });
  const body = await page.evaluate(() => document.body.innerText);
  console.log("BOTH_PRESENT=" + (body.includes("ZZ Phone A " + TAG) && body.includes("ZZ Phone B " + TAG)));
  console.log("DUP_BADGE=" + /duplicado/i.test(body));
  console.log("NO_CEDULA_COL=" + !/C[eé]dula/.test(body));
  await page.screenshot({ path: path.join(OUT, "reservas-phone-dup.png"), fullPage: true });

  await browser.close();
  console.log("PHONE_DONE TAG=" + TAG);
})().catch((e) => { console.error("FATAL", e); process.exit(1); });
