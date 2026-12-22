import { test, expect } from "@playwright/test";

test("Admin sees System Audit Logs while Analyst is blocked in UI and API", async ({
  page,
}) => {
  // 1. Admin account verification
  await page.goto("/login");
  await page.getByLabel("Work Email").fill("admin@asterion.dev");
  await page.getByLabel("Password").fill("Asterion@2026");
  await page.getByRole("button", { name: "Sign In" }).click();
  await expect(page).toHaveURL(/\/overview/);

  await page.getByRole("link", { name: "Reports" }).click();
  await expect(page).toHaveURL(/\/reports/);
  await expect(page.getByText("System Audit Logs (Admin)")).toBeVisible();

  // Search & filter in Admin Audit Logs
  await page.getByPlaceholder("Email, action, resource...").fill("user.login");
  await expect(page.getByRole("button", { name: "View" }).first()).toBeVisible();
  await page.getByRole("button", { name: "View" }).first().click();
  await expect(page.getByText("Audit Event Detail")).toBeVisible();
  await page.getByRole("button", { name: "Close modal" }).click();

  // Sign out
  await page.getByRole("button", { name: "Sign Out" }).click();
  await expect(page).toHaveURL(/\/login/);

  // 2. Analyst account verification (public registration defaults to analyst)
  const analystEmail = `analyst.qa.${Date.now()}@asterion.dev`;
  await page.goto("/register");
  await page.getByLabel("Full Name").fill("QA Analyst");
  await page.getByLabel("Work Email").fill(analystEmail);
  await page.getByLabel("Password").fill("StrongPassword123!");
  await page.getByRole("button", { name: "Create Account" }).click();
  await expect(page).toHaveURL(/\/overview/);

  await page.getByRole("link", { name: "Reports" }).click();
  await expect(page).toHaveURL(/\/reports/);
  await expect(page.getByText("Executive Risk Summary (PDF)")).toBeVisible();
  await expect(page.getByText("Prediction History Export (CSV)")).toBeVisible();

  // Analyst must NOT see System Audit Logs anywhere in DOM
  await expect(page.getByText("System Audit Logs (Admin)")).toHaveCount(0);

  // Direct API request with Analyst token must return 403 Forbidden
  const analystApiStatus = await page.evaluate(async () => {
    const token = localStorage.getItem("asterion_access_token");
    const res = await fetch("http://127.0.0.1:8000/api/v1/audit-logs", {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    return res.status;
  });
  expect(analystApiStatus).toBe(403);

  // Direct unauthenticated API request must return 401 Unauthorized
  const unauthApiStatus = await page.evaluate(async () => {
    const res = await fetch("http://127.0.0.1:8000/api/v1/audit-logs");
    return res.status;
  });
  expect(unauthApiStatus).toBe(401);
});
