import { _electron as electron, expect } from "@playwright/test";
import { mkdtempSync, cpSync, existsSync, mkdirSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
delete process.env.ELECTRON_RUN_AS_NODE;
const home = mkdtempSync(join(tmpdir(), "docsort-e2e-")),
  folder = join(home, "demo");
cpSync("datasets/Demo", folder, { recursive: true });
const app = await electron.launch({
  executablePath: process.env.DOCSORT_BINARY,
  args: [
    ...(process.env.DOCSORT_BINARY ? [] : ["."]),
    "--user-data-dir=" + join(home, "electron"),
  ],
  env: { ...process.env, DOCSORT_HOME: join(home, "data") },
  timeout: 120000,
});
let page;
try {
  await app.evaluate(({ dialog }, folder) => {
    dialog.showOpenDialog = async () => ({
      canceled: false,
      filePaths: [folder],
    });
  }, folder);
  page = await app.firstWindow({ timeout: 120000 });
  page.setDefaultTimeout(60000);
  page.on("pageerror", (e) => console.error(e));
  page.on("dialog", (d) => d.accept());
  const click = (text) => page.getByText(text, { exact: true }).first().click();
  await click("Add folder");
  await page.waitForTimeout(2500);
  console.log((await page.locator("body").innerText()).slice(-140));
  await page.getByText("10 files ready for review").waitFor();
  await page.waitForTimeout(1000);
  console.log("pie segments", await page.locator(".recharts-sector").count());
  await page.screenshot({ path: "docs/dashboard.png" });
  const emptyFolder = join(home, "empty");
  mkdirSync(emptyFolder);
  await app.evaluate(({ dialog }, emptyFolder) => {
    dialog.showOpenDialog = async () => ({
      canceled: false,
      filePaths: [emptyFolder],
    });
  }, emptyFolder);
  await click("Add folder");
  await page.getByText(/2 authorized folders/).waitFor();
  await click("Review suggestions");
  await expect(page.getByLabel("Destination and name")).toHaveCount(10);
  await expect(
    page.getByLabel("Active folder").locator("option:checked"),
  ).toContainText("demo");
  await click("Smart Search");
  await page.locator("form input").fill("Java internship");
  await click("Search");
  await page.getByText("IMG_1234.txt", { exact: true }).first().waitFor();
  await page.locator("aside button").nth(2).click();
  await page
    .locator("textarea")
    .fill("Move internship documents into my Career folder.");
  await click("Preview plan");
  await page.getByLabel("Approve", { exact: true }).click();
  await click("Activity History");
  await page.getByLabel("Undo").waitFor();
  expect(existsSync(join(folder, "Career/IMG_1234.txt"))).toBeTruthy();
  await page.getByLabel("Undo").click();
  await page.getByText("undone", { exact: true }).waitFor();
  expect(existsSync(join(folder, "IMG_1234.txt"))).toBeTruthy();
  for (let i of [1, 3, 5, 7, 8]) {
    await page.locator("aside button").nth(i).click();
    await page.waitForTimeout(250);
    console.log(await page.locator("h1").textContent());
  }
  await page.getByLabel("Switch theme").click();
  await page.waitForTimeout(500);
  await page.screenshot({ path: "docs/settings.png" });
  await click("Research Lab");
  await click("Run experiment");
  await page
    .getByText("XGBoost", { exact: true })
    .first()
    .waitFor({ timeout: 120000 });
  await page.waitForTimeout(700);
  await page.screenshot({ path: "docs/lab.png" });
  await click("Preference Learning");
  await page.getByPlaceholder("Category or keyword").fill("Certificates");
  await page.getByPlaceholder("Career/Internships").fill("Studies");
  await click("Save rule");
  await page.getByText("Certificates → Studies").first().waitFor();
  await page.locator("aside button").nth(2).click();
  await page
    .locator("textarea")
    .fill("Separate all certificates according to year.");
  await click("Preview plan");
  await page.getByLabel("Destination and name").first().waitFor();
  expect(
    await page.getByLabel("Destination and name").first().inputValue(),
  ).toBe("Studies/2026/IMG_1234.txt");
  await page.waitForTimeout(500);
  await page.screenshot({ path: "docs/plan.png" });
  console.log("E2E passed");
} catch (e) {
  console.log((await page?.locator("body").innerText())?.slice(-1000));
  throw e;
} finally {
  await app.close();
}
