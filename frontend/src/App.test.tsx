import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { vi } from "vitest";
import { AuthProvider } from "./context/AuthContext";
import { AppRoutes } from "./App";
import * as apiClient from "./services/apiClient";
import { setStoredToken } from "./services/apiClient";
import { authService } from "./services/authService";
import { analyticsService } from "./services/analyticsService";

describe("ASTERION Phase 2 Auth & Protected Routes", () => {
  beforeEach(() => {
    setStoredToken(null);
    vi.restoreAllMocks();
  });

  it("redirects unauthenticated users from /overview to /login", () => {
    const queryClient = new QueryClient();
    render(
      <QueryClientProvider client={queryClient}>
        <AuthProvider>
          <MemoryRouter initialEntries={["/overview"]}>
            <AppRoutes />
          </MemoryRouter>
        </AuthProvider>
      </QueryClientProvider>
    );

    expect(screen.getByText("Sign in to your workspace")).toBeInTheDocument();
  });

  it("renders sidebar navigation for authenticated users", async () => {
    setStoredToken("valid-jwt-token");
    vi.spyOn(authService, "getMe").mockResolvedValue({
      id: "00000000-0000-0000-0000-000000000001",
      email: "analyst@asterion.local",
      full_name: "Test Analyst",
      role: "analyst",
      is_active: true,
      created_at: new Date().toISOString(),
    });
    vi.spyOn(analyticsService, "getOverview").mockResolvedValue({
      total_applications: 0,
      total_dataset_applications: 0,
      high_risk_count: 0,
      medium_risk_count: 0,
      low_risk_count: 0,
      avg_predicted_default_probability: null,
      verified_outcome_count: 0,
      verified_default_rate: null,
      risk_distribution: [],
      monthly_trends: [],
      probability_distribution: [],
      loan_purpose_analysis: [],
      home_ownership_analysis: [],
      income_vs_loan_scatter: [],
      available_loan_intents: [],
      available_home_ownerships: [],
      active_model: null,
      recent_predictions: [],
      recent_total: 0,
      recent_page: 1,
      recent_page_size: 10,
    });

    const queryClient = new QueryClient();
    render(
      <QueryClientProvider client={queryClient}>
        <AuthProvider>
          <MemoryRouter initialEntries={["/overview"]}>
            <AppRoutes />
          </MemoryRouter>
        </AuthProvider>
      </QueryClientProvider>
    );

    await waitFor(() => {
      expect(screen.getByText("Executive Overview")).toBeInTheDocument();
    });
    expect(screen.getByText("Test Analyst")).toBeInTheDocument();
    expect(screen.getByText("ANALYST")).toBeInTheDocument();
  });

  it("hides System Audit Logs on /reports for analyst users and avoids calling /audit-logs", async () => {
    setStoredToken("valid-analyst-token");
    vi.spyOn(authService, "getMe").mockResolvedValue({
      id: "00000000-0000-0000-0000-000000000002",
      email: "analyst@asterion.local",
      full_name: "Analyst User",
      role: "analyst",
      is_active: true,
      created_at: new Date().toISOString(),
    });
    const apiSpy = vi
      .spyOn(apiClient, "apiRequest")
      .mockImplementation(async (path: string) => {
        if (path.startsWith("/reports/overview")) {
          return {
            total_applications: 0,
            total_dataset_applications: 0,
            high_risk_count: 0,
            medium_risk_count: 0,
            low_risk_count: 0,
            avg_predicted_default_probability: null,
            verified_outcome_count: 0,
            verified_default_rate: null,
            risk_distribution: [],
            monthly_trends: [],
            probability_distribution: [],
            loan_purpose_analysis: [],
            home_ownership_analysis: [],
            income_vs_loan_scatter: [],
            available_loan_intents: [],
            available_home_ownerships: [],
            active_model: null,
            recent_predictions: [],
            recent_total: 0,
            recent_page: 1,
            recent_page_size: 10,
          };
        }
        return {};
      });

    const queryClient = new QueryClient();
    render(
      <QueryClientProvider client={queryClient}>
        <AuthProvider>
          <MemoryRouter initialEntries={["/reports"]}>
            <AppRoutes />
          </MemoryRouter>
        </AuthProvider>
      </QueryClientProvider>
    );

    await waitFor(() => {
      expect(screen.getByText("Executive Risk Summary (PDF)")).toBeInTheDocument();
    });
    expect(screen.queryByText("System Audit Logs (Admin)")).not.toBeInTheDocument();
    expect(apiSpy).not.toHaveBeenCalledWith(expect.stringContaining("/audit-logs"));
  });

  it("shows System Audit Logs on /reports for admin users", async () => {
    setStoredToken("valid-admin-token");
    vi.spyOn(authService, "getMe").mockResolvedValue({
      id: "00000000-0000-0000-0000-000000000003",
      email: "admin@asterion.local",
      full_name: "Admin User",
      role: "admin",
      is_active: true,
      created_at: new Date().toISOString(),
    });
    vi.spyOn(apiClient, "apiRequest").mockImplementation(async (path: string) => {
      if (path.startsWith("/audit-logs")) {
        return {
          items: [
            {
              id: "log-1",
              user_id: "00000000-0000-0000-0000-000000000003",
              user_email: "admin@asterion.local",
              action: "user.login",
              resource_type: "user",
              resource_id: null,
              details: {},
              ip_address: "127.0.0.1",
              created_at: new Date().toISOString(),
            },
          ],
          total: 1,
          page: 1,
          page_size: 20,
          available_actions: ["user.login"],
          available_resources: ["user"],
        };
      }
      return {
        total_applications: 0,
        total_dataset_applications: 0,
        high_risk_count: 0,
        medium_risk_count: 0,
        low_risk_count: 0,
        avg_predicted_default_probability: null,
        verified_outcome_count: 0,
        verified_default_rate: null,
        risk_distribution: [],
        monthly_trends: [],
        probability_distribution: [],
        loan_purpose_analysis: [],
        home_ownership_analysis: [],
        income_vs_loan_scatter: [],
        available_loan_intents: [],
        available_home_ownerships: [],
        active_model: null,
        recent_predictions: [],
        recent_total: 0,
        recent_page: 1,
        recent_page_size: 10,
      };
    });

    const queryClient = new QueryClient();
    render(
      <QueryClientProvider client={queryClient}>
        <AuthProvider>
          <MemoryRouter initialEntries={["/reports"]}>
            <AppRoutes />
          </MemoryRouter>
        </AuthProvider>
      </QueryClientProvider>
    );

    await waitFor(() => {
      expect(screen.getByText("System Audit Logs (Admin)")).toBeInTheDocument();
      expect(screen.getByText("admin@asterion.local")).toBeInTheDocument();
    });
  });
});
