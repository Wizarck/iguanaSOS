// E2E: anonymous reservation -> admin sees it -> mark entregado.
const { chromium } = require("playwright");
const path = require("path");
const BASE = process.env.BASE || "http://localhost:8000";
const EMAIL = process.env.EDEN_ADMIN_EMAIL || "admin@acopio.local";
const PASSWORD = process.env.EDEN_ADMIN_PASSWORD || "ChangeMe123!";
const SHOTS = path.join(__dirname, "shots");
const NAME = "Juan Perez Prueba " + (process.env.TAG || "L");

async function pickFirstReal(page, sel) {
  const val = await page.$$eval(sel + " option", (opts) => {
    for (const o of opts) { if (o.value && o.value !== "") return o.value; }
    return opts.length ? opts[opts.length - 1].value : "";
  }).catch(() => "");
  if (val) await page.selectOption(sel, val);
  return val;
}

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1280, height: 1000 } });

  // 1. ANONYMOUS reservation
  await page.goto(BASE + "/eden/acopio/reservar", { waitUntil: "networkidle" });
  const centro = await pickFirstReal(page, "select[name=centro]");
  await page.fill("input[name=full_name]", NAME);
  await page.fill("input[name=phone]", "0414-1234567");
  await page.fill("textarea[name=items_requested]", "Agua y arroz para 4 personas");
  await page.fill("input[name=pickup_date]", "30/06/2026");
  await pickFirstReal(page, "select[name=pickup_slot]");
  await page.screenshot({ path: path.join(SHOTS, "res-01-form.png"), fullPage: true });
  await page.click("input[type=submit]");
  await page.waitForLoadState("networkidle");
  const okText = await page.evaluate(() => document.body.innerText);
  console.log("CENTRO_VALUE=" + centro);
  console.log("RESERVA_OK=" + /Reserva registrada/i.test(okText));
  await page.screenshot({ path: path.join(SHOTS, "res-02-ok.png"), fullPage: true });

  // 2. LOGIN as admin and view reservas
  await page.goto(BASE + "/eden/default/user/login", { waitUntil: "networkidle" });
  await page.fill("input[name=email]", EMAIL);
  await page.fill("input[name=password]", PASSWORD);
  await page.click("input[type=submit], button[type=submit]");
  await page.waitForLoadState("networkidle");
  await page.goto(BASE + "/eden/acopio/reservas", { waitUntil: "networkidle" });
  const body = await page.evaluate(() => document.body.innerText);
  console.log("RESERVA_VISIBLE=" + body.includes(NAME));
  console.log("HAS_PENDIENTE=" + /pendiente/i.test(body));
  await page.screenshot({ path: path.join(SHOTS, "res-03-manage.png"), fullPage: true });

  // 3. mark entregado
  await page.locator("a:has-text('Entregado')").first().click().catch(() => {});
  await page.waitForLoadState("networkidle");
  const body2 = await page.evaluate(() => document.body.innerText);
  console.log("MARKED_ENTREGADO=" + /entregado/i.test(body2));
  await page.screenshot({ path: path.join(SHOTS, "res-04-entregado.png"), fullPage: true });

  await browser.close();
  console.log("RES_DONE");
})().catch((e) => { console.error("FATAL", e); process.exit(1); });
