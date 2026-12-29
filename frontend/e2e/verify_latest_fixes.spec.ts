import { test, expect } from "@playwright/test";
import path from "node:path";
import fs from "node:fs";

const QA_DIR = path.resolve(process.cwd(), "..", "artifacts", "browser-qa");
const SAMPLE_CSV = path.resolve(
  process.cwd(),
  "..",
  "ml",
  "data",
  "sample_credit_risk.csv"
);

test("Verify Sample Dataset, Invalid CSV Error, Placeholders, and Active Model Widget in Chrome", async ({
  page,
}) => {
  fs.mkdirSync(QA_DIR, { recursive: true });

  const consoleErrors: string[] = [];
  const pageErrors: string[] = [];
  const serverErrors: string[] = [];

  page.on("console", (msg) => {
    if (msg.type() === "error") consoleErrors.push(msg.text());
  });
  page.on("pageerror", (err) => pageErrors.push(err.message));
  page.on("response", (res) => {
    if (res.status() >= 500) serverErrors.push(`${res.status()} ${res.url()}`);
  });

  await page.setViewportSize({ width: 1440, height: 900 });

  // 1. Check Auth Placeholders (Forgot Password, Register, Login)
  await page.goto("/forgot-password");
  await expect(
    page.getByPlaceholder("Sonukumarsuman82@gmail.com")
  ).toBeVisible();

  await page.goto("/register");
  await expect(page.getByPlaceholder("Sonu Kumar Suman")).toBeVisible();
  await expect(
    page.getByPlaceholder("Sonukumarsuman82@gmail.com")
  ).toBeVisible();

  await page.goto("/login");
  await expect(
    page.getByPlaceholder("Sonukumarsuman82@gmail.com")
  ).toBeVisible();

  // 2. Register a fresh analyst user and click "Load Sample Credit Dataset (120 Rows)" on /overview
  await page.goto("/register");
  await page.getByPlaceholder("Sonu Kumar Suman").fill("Sonu Kumar Suman");
  await page
    .getByPlaceholder("Sonukumarsuman82@gmail.com")
    .fill(`sonu.qa.${Date.now()}@asterion.dev`);
  await page.getByLabel("Password").fill("StrongPassword123!");
  await page.getByRole("button", { name: "Create Account" }).click();
  await expect(page).toHaveURL(/\/overview/);

  await page
    .getByRole("button", { name: /Load Sample Dataset/i })
    .click();
  await expect(page.getByText("Total Predictions").first()).toBeVisible({
    timeout: 30000,
  });

  // 3. Verify Active Model Widget requirements
  const sidebar = page.locator("aside");
  await expect(sidebar.getByText("Active Model")).toBeVisible();
  await expect(sidebar.getByText("ACTIVE", { exact: true })).toBeVisible();
  await expect(sidebar.getByText("Logistic Regression")).toBeVisible();
  await expect(sidebar.getByText("Version 1.0.0")).toBeVisible();
  await expect(sidebar.getByText(/ROC-AUC:\s*0\.\d{4}/)).toBeVisible();

  // 4. Verify Overview Dashboard populated with 120 predictions & charts
  await page.waitForSelector(".recharts-wrapper", { timeout: 10000 });
  await expect(page.getByText("120").first()).toBeVisible();
  await page.screenshot({
    path: path.join(QA_DIR, "verify-demo-overview.png"),
    fullPage: false,
  });

  // 5. Data Management: verify idempotent Sample Dataset button, persistence on reload, invalid CSV, & upload
  await page.getByRole("link", { name: "Data Management" }).click();
  await expect(page).toHaveURL(/\/data/);
  await expect(page.getByText("Upload History (1)")).toBeVisible();
  await expect(page.getByText("Column Profiles (12)")).toBeVisible();

  // Click Load Sample Dataset again on Data Management -> no duplicate dataset created
  await page.getByRole("button", { name: /Load Sample Dataset/i }).first().click();
  await expect(page.getByText(/Sample Dataset Loaded Successfully/i).first()).toBeVisible();
  await page.reload();
  await expect(page.getByText("Upload History (1)")).toBeVisible();

  // Upload invalid CSV
  await page.locator("#csv-file").setInputFiles({
    name: "bad_columns.csv",
    mimeType: "text/csv",
    buffer: Buffer.from("col_a,col_b\n1,2\n"),
  });
  await page.getByRole("button", { name: "Upload & Analyze" }).click();
  await expect(page.getByText("Invalid Dataset Format")).toBeVisible();
  await expect(
    page.getByRole("button", { name: "Inspect Required Credit Risk Schema" })
  ).toBeVisible();
  await page.screenshot({
    path: path.join(QA_DIR, "verify-invalid-csv-error.png"),
    fullPage: false,
  });

  // Upload real sample_credit_risk.csv
  await page.locator("#dataset-name").fill("Sample Verification Upload");
  await page.locator("#csv-file").setInputFiles(SAMPLE_CSV);
  await page.getByRole("button", { name: "Upload & Analyze" }).click();
  await expect(
    page.getByText(/Uploaded "Sample Verification Upload" \(120 rows\)/)
  ).toBeVisible();
  await page.screenshot({
    path: path.join(QA_DIR, "verify-sample-upload-success.png"),
    fullPage: false,
  });

  // 6. Settings Page placeholders
  await page.getByRole("link", { name: "Settings" }).click();
  await expect(page).toHaveURL(/\/settings/);
  await expect(page.getByPlaceholder("Sonu Kumar Suman")).toBeVisible();
  await expect(
    page.getByPlaceholder("Sonukumarsuman82@gmail.com")
  ).toBeVisible();
  await page.screenshot({
    path: path.join(QA_DIR, "verify-settings.png"),
    fullPage: false,
  });

  expect(pageErrors).toEqual([]);
  expect(serverErrors).toEqual([]);
  // Note: uploading invalid CSV intentionally produces a 422 response in browser console,
  // so we verify zero 5xx errors and zero uncaught JS exceptions.
});
