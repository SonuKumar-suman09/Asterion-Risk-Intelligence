import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AppRoutes } from "./App";

describe("ASTERION Phase 1 Shell", () => {
  it("renders sidebar navigation and Executive Overview empty state", () => {
    const queryClient = new QueryClient();
    render(
      <QueryClientProvider client={queryClient}>
        <MemoryRouter initialEntries={["/overview"]}>
          <AppRoutes />
        </MemoryRouter>
      </QueryClientProvider>
    );

    expect(screen.getByText("ASTERION")).toBeInTheDocument();
    expect(screen.getByText("Executive Overview")).toBeInTheDocument();
    expect(screen.getByText("Data Management")).toBeInTheDocument();
    expect(screen.getByText("Credit Assessment")).toBeInTheDocument();
    expect(screen.getByText("Explainable AI")).toBeInTheDocument();
    expect(screen.getByText("Model Monitoring")).toBeInTheDocument();
  });
});
