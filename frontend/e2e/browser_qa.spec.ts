import { test, expect } from "@playwright/test";
import path from "node:path";
import fs from "node:fs";

const QA_DIR = path.resolve(process.cwd(), "..", "artifacts", "browser-qa");

test("ASTERION Real Browser QA & Visual Verification", async ({ page }) => {
  fs.mkdirSync(QA_DIR, { recursive: true });

  const consoleErrors: string[] = [];
  const pageErrors: string[] = [];
  const apiFailures: string[] = [];

  page.on("console", (msg) => {
    if (msg.type() === "error") {
      consoleErrors.push(msg.text());
    }
  });
  page.on("pageerror", (err) => pageErrors.push(err.message));
  page.on("response", (res) => {
    if (res.status() >= 400) {
      apiFailures.push(`${res.status()} ${res.url()}`);
    }
  });

  // 1. Login page (1440x900 Desktop)
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto("/login");
  await expect(page.getByText("Sign in to your workspace")).toBeVisible();
  await page.getByLabel("Work Email").fill("admin@asterion.dev");
  await page.getByLabel("Password").fill("Asterion@2026");
  await page.getByRole("button", { name: "Sign In" }).click();

  // 2. Overview Dashboard (Desktop 1440x900)
  await expect(page).toHaveURL(/\/overview/);
  await expect(
    page.getByRole("heading", { name: "Executive Overview" })
  ).toBeVisible();
  await expect(page.getByText("Total Predictions").first()).toBeVisible();
  await expect(page.getByText("Active Model Evaluation")).toBeVisible();
  await expect(page.getByText("Recent Prediction Activity")).toBeVisible();

  // Wait for charts to render
  await page.waitForSelector(".recharts-wrapper", { timeout: 10000 });
  const chartCount = await page.locator(".recharts-wrapper").count();
  expect(chartCount).toBeGreaterThanOrEqual(4);

  // Check sticky navbar on scroll
  const headerBoxBefore = await page.locator("header").boundingBox();
  await page.evaluate(() => window.scrollTo(0, 600));
  const headerBoxAfter = await page.locator("header").boundingBox();
  expect(headerBoxBefore).not.toBeNull();
  expect(headerBoxAfter).not.toBeNull();
  expect(headerBoxAfter!.y).toBe(0);
  await page.evaluate(() => window.scrollTo(0, 0));

  await page.screenshot({
    path: path.join(QA_DIR, "overview-viewport.png"),
    fullPage: false,
  });

  // Hover over Donut ring arc to verify high-contrast tooltip visibility
  const donutSector = page.locator(".recharts-pie-sector path").first();
  const sectorBox = await donutSector.boundingBox();
  expect(sectorBox).not.toBeNull();
  await page.mouse.move(
    sectorBox!.x + sectorBox!.width - 12,
    sectorBox!.y + sectorBox!.height / 2
  );
  await expect(page.getByText(/Risk Category:/i)).toBeVisible();
  await page.screenshot({
    path: path.join(QA_DIR, "overview-donut-hover.png"),
    fullPage: false,
  });

  await page.screenshot({
    path: path.join(QA_DIR, "overview-desktop.png"),
    fullPage: true,
  });

  // Test Overview filters (Risk Tier = high) and Clear Filters
  const riskSelect = page.locator("select").first();
  await riskSelect.selectOption("high");
  await expect(page.getByText("Tier: HIGH")).toBeVisible();
  await expect(page.getByText("Computing executive analytics...")).toHaveCount(0);
  await page.waitForSelector(".recharts-wrapper", { timeout: 10000 });
  await page.screenshot({
    path: path.join(QA_DIR, "overview-filters.png"),
    fullPage: true,
  });
  await page.getByRole("button", { name: "Clear Filters" }).click();
  await expect(page.getByText("Tier: HIGH")).toHaveCount(0);

  // 3. Reports & Governance (Desktop 1440x900)
  await page.getByRole("link", { name: "Reports" }).click();
  await expect(page).toHaveURL(/\/reports/);
  await expect(
    page.getByRole("heading", { name: "Reports & Governance" })
  ).toBeVisible();
  await expect(page.getByText("Executive Risk Summary (PDF)")).toBeVisible();
  await expect(page.getByText("Prediction History Export (CSV)")).toBeVisible();
  await expect(page.getByText("Report Scope Snapshot")).toBeVisible();
  await expect(page.getByText("System Audit Logs (Admin)")).toBeVisible();

  await page.screenshot({
    path: path.join(QA_DIR, "reports-desktop.png"),
    fullPage: true,
  });

  // Export section screenshot
  await page.evaluate(() => window.scrollTo(0, 0));
  await page.screenshot({
    path: path.join(QA_DIR, "reports-export.png"),
    fullPage: false,
  });

  // Test PDF download
  const [pdfDownload] = await Promise.all([
    page.waitForEvent("download"),
    page.getByRole("button", { name: "Download PDF" }).click(),
  ]);
  expect(pdfDownload.suggestedFilename()).toBe("asterion_risk_report.pdf");
  await expect(
    page.getByText("Executive Risk Summary PDF downloaded.")
  ).toBeVisible();

  // Test CSV download
  const [csvDownload] = await Promise.all([
    page.waitForEvent("download"),
    page.getByRole("button", { name: "Export CSV" }).click(),
  ]);
  expect(csvDownload.suggestedFilename()).toBe("asterion_predictions_export.csv");
  await expect(
    page.getByText("Prediction History CSV downloaded.")
  ).toBeVisible();

  // Scroll to Audit Logs & capture
  await page.getByText("System Audit Logs (Admin)").scrollIntoViewIfNeeded();
  await page.screenshot({
    path: path.join(QA_DIR, "reports-audit-logs.png"),
    fullPage: false,
  });

  // Test Audit Log modal
  const viewBtn = page.getByRole("button", { name: "View" }).first();
  if ((await viewBtn.count()) > 0) {
    await viewBtn.click();
    await expect(page.getByText("Audit Event Detail")).toBeVisible();
    await page.getByRole("button", { name: "Close modal" }).click();
  }

  // 4. Visit all remaining routes & check no horizontal overflow on Desktop/Laptop/Tablet
  const routes = [
    "/data",
    "/assessment",
    "/explainability",
    "/portfolio",
    "/early-warning",
    "/simulator",
    "/monitoring",
    "/settings",
  ];
  for (const r of routes) {
    await page.goto(r);
    await page.waitForLoadState("networkidle");
    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth > window.innerWidth
    );
    expect(overflow, `Horizontal overflow on ${r} at 1440px`).toBe(false);
  }

  // Laptop (1366x768) & Tablet (768x1024) checks on Overview & Reports
  for (const vp of [
    { width: 1366, height: 768 },
    { width: 768, height: 1024 },
  ]) {
    await page.setViewportSize(vp);
    for (const r of ["/overview", "/reports"]) {
      await page.goto(r);
      await page.waitForLoadState("networkidle");
      const overflow = await page.evaluate(
        () => document.documentElement.scrollWidth > window.innerWidth
      );
      expect(overflow, `Horizontal overflow on ${r} at ${vp.width}px`).toBe(
        false
      );
    }
  }

  // Mobile (390x844) screenshots & overflow checks
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/overview");
  await page.waitForSelector(".recharts-wrapper", { timeout: 10000 });
  const ovMobileOverflow = await page.evaluate(
    () => document.documentElement.scrollWidth > window.innerWidth
  );
  expect(ovMobileOverflow, "Mobile overflow on /overview").toBe(false);
  await page.screenshot({
    path: path.join(QA_DIR, "overview-mobile.png"),
    fullPage: true,
  });

  await page.goto("/reports");
  await page.waitForLoadState("networkidle");
  const repMobileOverflow = await page.evaluate(
    () => document.documentElement.scrollWidth > window.innerWidth
  );
  expect(repMobileOverflow, "Mobile overflow on /reports").toBe(false);
  await page.screenshot({
    path: path.join(QA_DIR, "reports-mobile.png"),
    fullPage: true,
  });

  // Refresh, back, forward check
  await page.reload();
  await expect(page).toHaveURL(/\/reports/);
  await page.goBack();
  await expect(page).toHaveURL(/\/overview/);
  await page.goForward();
  await expect(page).toHaveURL(/\/reports/);

  expect(pageErrors).toEqual([]);
  expect(apiFailures).toEqual([]);
  expect(consoleErrors).toEqual([]);
});
