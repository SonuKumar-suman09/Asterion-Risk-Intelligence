import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { vi } from "vitest";
import { AuthProvider } from "./context/AuthContext";
import { AppRoutes } from "./App";
import { setStoredToken } from "./services/apiClient";
import { authService } from "./services/authService";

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
});
