// dg-007: screenshots of package/spring-model.html (Playwright, preinstalled; nothing is installed by this script).
// Entry point: node package/scripts/shoot_spring_model.js   (from the goal directory or anywhere; paths are relative to this file)
// Writes package/figures/spring_model_default.png (the page as it loads: the stock springs that fit, human overlay on),
//        package/figures/spring_model_overlay.png (no springs, hang lean 60, human overlay on: the fallback shape level by level),
//        package/figures/spring_model_loaded.png  (the stock springs that fit under hang lean 60, read-outs visible).
const path = require("path");
const { chromium } = require("playwright");

const PKG = path.resolve(__dirname, "..");
const PAGE = "file://" + path.join(PKG, "spring-model.html");
const FIG = path.join(PKG, "figures");

async function pickLoad(page, label) {
  await page.evaluate((lab) => {
    const sel = document.getElementById("load");
    const opt = Array.from(sel.options).find(o => o.textContent === lab);
    sel.value = opt.value; sel.dispatchEvent(new Event("change"));
  }, label);
  await page.waitForTimeout(400);
}

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  const errors = [];
  page.on("pageerror", (e) => errors.push(String(e)));
  page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });
  await page.goto(PAGE);
  await page.waitForTimeout(800);
  await page.screenshot({ path: path.join(FIG, "spring_model_default.png"), fullPage: false });

  await page.evaluate(() => { document.querySelector('button[data-preset="off"]').click(); });
  await page.waitForTimeout(300);
  await pickLoad(page, "hang lean 60");
  await page.screenshot({ path: path.join(FIG, "spring_model_overlay.png"), fullPage: false });

  await page.evaluate(() => { document.querySelector('button[data-preset="stock"]').click(); });
  await page.waitForTimeout(300);
  await pickLoad(page, "hang lean 60");
  await page.screenshot({ path: path.join(FIG, "spring_model_loaded.png"), fullPage: true });

  const info = await page.evaluate(() => ({ preset: window.__springModel.state.preset, overlay: window.__springModel.state.overlay,
    redis: window.__springModel.out.fe.m.redistribution_deg, chest: window.__springModel.out.fe.m.chest_shift_mm }));
  console.log(JSON.stringify({ errors, last: info }));
  await browser.close();
})();
