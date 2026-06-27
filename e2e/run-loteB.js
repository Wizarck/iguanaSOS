// E2E for Lote B: center moderation (pending -> approve), cedula + duplicate
// detection, quantity-per-insumo widget. Captures screenshots for review.
const { chromium } = require("playwright");
const path = require("path");
const fs = require("fs");
const BASE = process.env.BASE || "http://localhost:8000";
const EMAIL = process.env.EDEN_ADMIN_EMAIL, PASSWORD = process.env.EDEN_ADMIN_PASSWORD;
const OUT = path.join(__dirname, "shots", "loteB"); fs.mkdirSync(OUT, { recursive: true });
const TAG = "ZZB" + Date.now().toString().slice(-6);
const CENTER = "ZZ Centro Pendiente " + TAG;
const CED = "V" + TAG;

async function pickFirstReal(page, sel) {
  const val = await page.$$eval(sel + " option", (opts) => {
    for (const o of opts) { if (o.value && o.value !== "") return o.value; }
    return "";
  }).catch(() => "");
  if (val) await page.selectOption(sel, val);
  return val;
}
async function shot(p, n) { await p.screenshot({ path: path.join(OUT, n + ".png"), fullPage: true }); }
async function login(page) {
  await page.goto(BASE + "/eden/default/user/login", { waitUntil: "networkidle" });
  await page.fill("input[name=email]", EMAIL);
  await page.fill("input[name=password]", PASSWORD);
  await page.click("input[type=submit], button[type=submit]");
  await page.waitForLoadState("networkidle");
}

(async () => {
  const browser = await chromium.launch();

  // 1. Register a center (public) -> should be PENDING
  const ctx = await browser.newContext({ viewport: { width: 1100, height: 1200 } });
  const p = await ctx.newPage();
  await p.goto(BASE + "/eden/acopio/registrar_centro", { waitUntil: "networkidle" });
  await p.fill("input[name=center_name]", CENTER);
  await p.fill("input[name=contact_name]", "Responsable " + TAG);
  await p.fill("input[name=phone]", "0212-7770000");
  await p.fill("input[name=address]", "Av. Test " + TAG);
  await p.fill("input[name=lat]", "10.49");
  await p.fill("input[name=lon]", "-66.88");
  await shot(p, "01-registrar-form");
  await p.click("input[type=submit]");
  await p.waitForLoadState("networkidle");
  const okBody = await p.evaluate(() => document.body.innerText);
  console.log("PENDING_PAGE=" + /Pendiente de revisi/i.test(okBody));
  await shot(p, "02-registro-ok-pendiente");

  // 2. Public map should NOT show the pending center
  await p.goto(BASE + "/eden/default/index", { waitUntil: "networkidle" });
  await p.waitForTimeout(2500);
  let listed = await p.$eval("#acopio-list", (el) => el.innerText).catch(() => "");
  console.log("PENDING_HIDDEN=" + !listed.includes(CENTER));
  await ctx.close();

  // 3. Admin approves it
  const actx = await browser.newContext({ viewport: { width: 1280, height: 1200 } });
  const a = await actx.newPage();
  await login(a);
  await a.goto(BASE + "/eden/acopio/centros", { waitUntil: "networkidle" });
  const pend = await a.evaluate(() => document.body.innerText);
  console.log("CENTER_IN_PENDING=" + pend.includes(CENTER));
  await shot(a, "03-centros-pending");
  await a.locator("a:has-text('Aprobar')").first().click();
  await a.waitForLoadState("networkidle");
  console.log("APPROVE_FLASH=" + /aprobado/i.test(await a.evaluate(() => document.body.innerText)));

  // 4. Public map now shows it
  await a.goto(BASE + "/eden/default/index", { waitUntil: "networkidle" });
  await a.waitForTimeout(2500);
  listed = await a.$eval("#acopio-list", (el) => el.innerText).catch(() => "");
  console.log("APPROVED_VISIBLE=" + listed.includes(CENTER));
  await shot(a, "04-home-approved-telegram");

  // 5. Two reservations with the SAME cedula (duplicate signal) + quantity widget
  const rctx = await browser.newContext({ viewport: { width: 1100, height: 1400 } });
  const r = await rctx.newPage();
  for (let i = 1; i <= 2; i++) {
    await r.goto(BASE + "/eden/acopio/reservar", { waitUntil: "networkidle" });
    await pickFirstReal(r, "select[name=centro]");
    await r.fill("input[name=full_name]", "ZZ Damnificado " + i + " " + TAG);
    await r.fill("input[name=cedula]", CED);
    await r.fill("input[name=phone]", "0414-000000" + i);
    // quantity-per-insumo widget
    await r.fill("#insumo-pick", "Agua");
    await r.fill("#insumo-qty", "3");
    await r.click("#insumo-add");
    if (i === 1) {
      const ta = await r.$eval("textarea[name=items_requested]", (el) => el.value);
      console.log("WIDGET_QTY=" + /Agua x 3/.test(ta));
      await shot(r, "05-reservar-cedula-qty");
    }
    await r.fill("input[name=pickup_date]", "30/06/2026");
    await pickFirstReal(r, "select[name=pickup_slot]");
    await r.click("input[type=submit]");
    await r.waitForLoadState("networkidle");
  }
  await rctx.close();

  // 6. Admin reservas shows cedula + duplicate badge
  await a.goto(BASE + "/eden/acopio/reservas", { waitUntil: "networkidle" });
  const resBody = await a.evaluate(() => document.body.innerText);
  console.log("CEDULA_SHOWN=" + resBody.includes(CED));
  console.log("DUP_BADGE=" + /duplicado/i.test(resBody));
  await shot(a, "06-reservas-cedula-dup");
  await actx.close();

  await browser.close();
  console.log("LOTEB_DONE TAG=" + TAG);
})().catch((e) => { console.error("FATAL", e); process.exit(1); });
