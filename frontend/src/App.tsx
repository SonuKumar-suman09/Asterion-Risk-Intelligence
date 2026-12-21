import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AuthProvider } from "@/context/AuthContext";
import { ProtectedRoute } from "@/components/auth/ProtectedRoute";
import { DashboardLayout } from "@/layouts/DashboardLayout";
import { LoginPage } from "@/pages/auth/LoginPage";
import { RegisterPage } from "@/pages/auth/RegisterPage";
import { ForgotPasswordPage } from "@/pages/auth/ForgotPasswordPage";
import { ModulePlaceholderPage } from "@/pages/ModulePlaceholderPage";
import { SettingsPage } from "@/pages/SettingsPage";

const queryClient = new QueryClient();

export function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />
      <Route path="/forgot-password" element={<ForgotPasswordPage />} />

      <Route element={<ProtectedRoute />}>
        <Route element={<DashboardLayout />}>
          <Route path="/" element={<Navigate to="/overview" replace />} />
          <Route
            path="/overview"
            element={
              <ModulePlaceholderPage
                title="Executive Overview"
                description="Portfolio risk KPIs, application trends, and verified model performance."
                phase="Phase 9"
              />
            }
          />
          <Route
            path="/data"
            element={
              <ModulePlaceholderPage
                title="Data Management"
                description="Upload, validate, inspect, and audit credit risk CSV datasets."
                phase="Phase 3"
              />
            }
          />
          <Route
            path="/assessment"
            element={
              <ModulePlaceholderPage
                title="Credit Assessment"
                description="Score individual loan applications and batch datasets using trained ML pipelines."
                phase="Phase 7"
              />
            }
          />
          <Route
            path="/explainability"
            element={
              <ModulePlaceholderPage
                title="Explainable AI"
                description="Global feature importance and local SHAP waterfall explanations."
                phase="Phase 8"
              />
            }
          />
          <Route
            path="/portfolio"
            element={
              <ModulePlaceholderPage
                title="Portfolio Analytics"
                description="Distributions, correlations, segmentation, and risk concentration."
                phase="Phase 9"
              />
            }
          />
          <Route
            path="/early-warning"
            element={
              <ModulePlaceholderPage
                title="Early Warning System"
                description="Isolation Forest anomaly detection and alert triage."
                phase="Phase 10"
              />
            }
          />
          <Route
            path="/simulator"
            element={
              <ModulePlaceholderPage
                title="What-If Scenario Simulator"
                description="Compare baseline and modified applicant scenarios using the production pipeline."
                phase="Phase 11"
              />
            }
          />
          <Route
            path="/monitoring"
            element={
              <ModulePlaceholderPage
                title="Model Monitoring"
                description="Track data drift (PSI), score distributions, and verified outcome metrics."
                phase="Phase 12"
              />
            }
          />
          <Route
            path="/reports"
            element={
              <ModulePlaceholderPage
                title="Reports & Governance"
                description="Generate PDF/CSV reports and inspect audit logs and user roles."
                phase="Phase 13"
              />
            }
          />
          <Route path="/settings" element={<SettingsPage />} />
        </Route>
      </Route>
    </Routes>
  );
}

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <BrowserRouter>
          <AppRoutes />
        </BrowserRouter>
      </AuthProvider>
    </QueryClientProvider>
  );
}
