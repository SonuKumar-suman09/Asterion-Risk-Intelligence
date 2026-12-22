import { useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import {
  Activity,
  AlertTriangle,
  BarChart3,
  BrainCircuit,
  Database,
  FileText,
  LayoutDashboard,
  LogOut,
  Menu,
  Settings,
  ShieldCheck,
  SlidersHorizontal,
  X,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { useAuth } from "@/context/AuthContext";
import { apiRequest } from "@/services/apiClient";
import type { ModelVersion } from "@/types/monitoring";

const NAV_ITEMS = [
  { to: "/overview", label: "Overview", icon: LayoutDashboard },
  { to: "/data", label: "Data Management", icon: Database },
  { to: "/assessment", label: "Credit Assessment", icon: ShieldCheck },
  { to: "/explainability", label: "Explainable AI", icon: BrainCircuit },
  { to: "/portfolio", label: "Portfolio Analytics", icon: BarChart3 },
  { to: "/early-warning", label: "Early Warning", icon: AlertTriangle },
  { to: "/simulator", label: "Scenario Simulator", icon: SlidersHorizontal },
  { to: "/monitoring", label: "Model Monitoring", icon: Activity },
  { to: "/reports", label: "Reports", icon: FileText },
  { to: "/settings", label: "Settings", icon: Settings },
] as const;

export function DashboardLayout() {
  const [mobileOpen, setMobileOpen] = useState(false);
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const activeModelQuery = useQuery({
    queryKey: ["active-model-badge"],
    queryFn: () => apiRequest<ModelVersion>("/models/active"),
    enabled: Boolean(user),
    retry: false,
  });

  const activeModel = activeModelQuery.data;
  const activeRocAuc = activeModel?.metrics?.[0]?.roc_auc;

  const handleLogout = async () => {
    await logout();
    navigate("/login", { replace: true });
  };

  const sidebarContent = (
    <div className="flex h-full flex-col bg-asterion-surface border-r border-asterion-border">
      <div className="flex items-center justify-between px-5 py-5 border-b border-asterion-border">
        <div className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-asterion-accent/15 border border-asterion-accent/40 text-asterion-accent font-bold">
            A
          </div>
          <div>
            <p className="text-sm font-bold tracking-wide text-asterion-text">
              ASTERION
            </p>
            <p className="text-[11px] text-asterion-muted">Risk Intelligence</p>
          </div>
        </div>
        <button
          type="button"
          className="lg:hidden text-asterion-muted hover:text-asterion-text"
          onClick={() => setMobileOpen(false)}
          aria-label="Close navigation"
        >
          <X className="h-5 w-5" />
        </button>
      </div>

      <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-4">
        {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            onClick={() => setMobileOpen(false)}
            className={({ isActive }) =>
              cn(
                "flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors",
                isActive
                  ? "bg-asterion-accent/15 text-asterion-accent border border-asterion-accent/30"
                  : "text-asterion-muted hover:bg-slate-800/70 hover:text-asterion-text"
              )
            }
          >
            <Icon className="h-4 w-4 shrink-0" />
            <span>{label}</span>
          </NavLink>
        ))}
      </nav>

      <div className="border-t border-asterion-border p-4">
        <div className="rounded-lg bg-asterion-bg/80 p-3 border border-asterion-border">
          <div className="flex items-center justify-between">
            <p className="text-xs font-medium text-asterion-text">Active Model</p>
            {activeModel && (
              <span className="h-2 w-2 rounded-full bg-emerald-400" />
            )}
          </div>
          {activeModel ? (
            <div className="mt-1 space-y-0.5">
              <p className="font-mono text-xs text-asterion-accent truncate">
                {activeModel.model_name}
              </p>
              <p className="text-[11px] text-asterion-muted">
                {activeModel.version}
                {activeRocAuc !== undefined ? ` · AUC ${activeRocAuc}` : ""}
              </p>
            </div>
          ) : (
            <p className="mt-0.5 text-xs text-asterion-muted">
              Loading model registry...
            </p>
          )}
        </div>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-asterion-bg text-asterion-text">
      <aside className="hidden w-64 shrink-0 lg:sticky lg:top-0 lg:block lg:h-screen">
        {sidebarContent}
      </aside>

      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-black/60"
            onClick={() => setMobileOpen(false)}
          />
          <aside className="relative z-10 w-64">{sidebarContent}</aside>
        </div>
      )}

      <div className="flex flex-1 flex-col min-w-0">
        <header className="sticky top-0 z-30 flex h-16 shrink-0 items-center justify-between gap-3 border-b border-asterion-border bg-asterion-surface/95 px-4 sm:px-6 backdrop-blur">
          <div className="flex min-w-0 items-center gap-3">
            <button
              type="button"
              className="lg:hidden shrink-0 rounded-lg p-2 text-asterion-muted hover:bg-slate-800 hover:text-asterion-text"
              onClick={() => setMobileOpen(true)}
              aria-label="Open navigation"
            >
              <Menu className="h-5 w-5" />
            </button>
            <span className="truncate text-xs sm:text-sm font-medium text-asterion-muted">
              Enterprise Credit Risk &amp; Predictive Analytics
            </span>
          </div>

          <div className="flex items-center gap-3">
            {user && (
              <>
                <span className="hidden sm:inline text-xs text-asterion-text">
                  {user.full_name}
                </span>
                <Badge tone={user.role === "admin" ? "teal" : "neutral"}>
                  {user.role.toUpperCase()}
                </Badge>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={handleLogout}
                  aria-label="Sign out"
                >
                  <LogOut className="h-4 w-4" />
                  <span className="hidden sm:inline">Sign Out</span>
                </Button>
              </>
            )}
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
