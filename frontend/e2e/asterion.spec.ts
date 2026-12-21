import { test, expect } from "@playwright/test";

test("ASTERION full 10-module Chrome E2E walkthrough", async ({ page }) => {
  const pageErrors: string[] = [];
  page.on("pageerror", (err) => pageErrors.push(err.message));

  // 1. Login
  await page.goto("/login");
  await expect(page.getByText("Sign in to your workspace")).toBeVisible();
  await page.getByLabel("Work Email").fill("admin@asterion.dev");
  await page.getByLabel("Password").fill("Asterion@2026");
  await page.getByRole("button", { name: "Sign In" }).click();

  // 2. Overview
  await expect(page).toHaveURL(/\/overview/);
  await expect(page.getByRole("heading", { name: "Executive Overview" })).toBeVisible();

  // 3. Data Management
  await page.getByRole("link", { name: "Data Management" }).click();
  await expect(page).toHaveURL(/\/data/);
  await page.getByRole("button", { name: "View Credit Risk Schema" }).click();
  await expect(page.getByText("credit_risk_v1")).toBeVisible();

  // 4. Credit Assessment (single prediction)
  await page.getByRole("link", { name: "Credit Assessment" }).click();
  await expect(page).toHaveURL(/\/assessment/);
  await page.getByRole("button", { name: "Predict Risk" }).click();
  await expect(
    page.getByText("Estimated Default Probability", { exact: true })
  ).toBeVisible();

  // 5. Explainable AI
  await page.getByRole("link", { name: "Explainable AI" }).click();
  await expect(page).toHaveURL(/\/explainability/);
  await expect(page.getByText("Global Feature Importance (Mean |SHAP|)")).toBeVisible();
  await expect(page.getByText("Top Risk-Increasing Factors")).toBeVisible();

  // 6. Portfolio Analytics
  await page.getByRole("link", { name: "Portfolio Analytics" }).click();
  await expect(page).toHaveURL(/\/portfolio/);
  await expect(page.getByRole("heading", { name: "Portfolio Analytics" })).toBeVisible();

  // 7. Early Warning
  await page.getByRole("link", { name: "Early Warning" }).click();
  await expect(page).toHaveURL(/\/early-warning/);
  await expect(page.getByText("Run Isolation Forest Anomaly Scan")).toBeVisible();

  // 8. Scenario Simulator
  await page.getByRole("link", { name: "Scenario Simulator" }).click();
  await expect(page).toHaveURL(/\/simulator/);
  await page.getByRole("button", { name: "Run & Save Simulation" }).click();
  await expect(page.getByText("Simulation Comparison:")).toBeVisible();

  // 9. Model Monitoring
  await page.getByRole("link", { name: "Model Monitoring" }).click();
  await expect(page).toHaveURL(/\/monitoring/);
  await expect(page.getByText("Model Registry & Test Comparison")).toBeVisible();
  await expect(page.getByText("Data Drift & Population Stability Index (PSI)")).toBeVisible();

  // 10. Reports & Settings
  await page.getByRole("link", { name: "Reports" }).click();
  await expect(page).toHaveURL(/\/reports/);
  await expect(page.getByText("Executive Risk Summary (PDF)")).toBeVisible();

  await page.getByRole("link", { name: "Settings" }).click();
  await expect(page).toHaveURL(/\/settings/);
  await expect(page.getByText("Profile & Security")).toBeVisible();

  expect(pageErrors).toEqual([]);
});
