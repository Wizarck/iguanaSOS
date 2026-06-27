// Validate: insumos autocomplete, Google Maps deep-link, and XSS safety of the
// public map (anonymous center registration is untrusted input).
const { chromium } = require("playwright");
const BASE = process.env.BASE || "http://localhost:8000";
const XSS = "ZZXSS</script><img src=x onerror=window.__xss=1>";

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1280, height: 1000 } });

  // 1. autocomplete
  await page.goto(BASE + "/eden/acopio/reservar", { waitUntil: "networkidle" });
  const optCount = await page.$$eval("#insumos-list option", (o) => o.length).catch(() => 0);
  await page.fill("#insumo-pick", "Onoto");
  await page.click("#insumo-add");
  const taVal = await page.$eval("textarea[name=items_requested]", (el) => el.value).catch(() => "");
  console.log("DATALIST_OPTIONS=" + optCount + " APPENDED_ONOTO=" + /Onoto/.test(taVal));

  // 2. Google Maps deep-link present on homepage
  await page.goto(BASE + "/eden/default/index", { waitUntil: "networkidle" });
  await page.waitForTimeout(2500);
  const gmapHref = await page.$$eval("#acopio-list a", (as) => {
    var a = as.find((x) => /maps\/dir\/\?api=1/.test(x.href));
    return a ? a.href : "";
  }).catch(() => "");
  console.log("GMAP_LINK=" + gmapHref);

  // 3. XSS test: register a center with a malicious name, then load homepage
  await page.goto(BASE + "/eden/acopio/registrar_centro", { waitUntil: "networkidle" });
  await page.fill("input[name=center_name]", XSS);
  await page.fill("input[name=contact_name]", "T");
  await page.fill("input[name=phone]", "000");
  await page.fill("input[name=address]", "addr");
  await page.fill("input[name=lat]", "10.50");
  await page.fill("input[name=lon]", "-66.85");
  await page.click("input[type=submit]");
  await page.waitForLoadState("networkidle");
  await page.goto(BASE + "/eden/default/index", { waitUntil: "networkidle" });
  await page.waitForTimeout(2500);
  const xssFired = await page.evaluate(() => window.__xss === 1);
  const listHtml = await page.$eval("#acopio-list", (el) => el.innerHTML).catch(() => "");
  console.log("XSS_FIRED=" + xssFired + " NAME_ESCAPED=" + (listHtml.includes("&lt;img") || /ZZXSS/.test(listHtml)));

  await browser.close();
  console.log("ENH_DONE");
})().catch((e) => { console.error("FATAL", e); process.exit(1); });
