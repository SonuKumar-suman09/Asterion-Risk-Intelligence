import { useEffect, useState } from "react";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { Card, CardContent, CardHeader } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { useAuth } from "@/context/AuthContext";
import { ApiError } from "@/services/apiClient";

const loginSchema = z.object({
  email: z.string().email("Enter a valid email address"),
  password: z.string().min(8, "Password must be at least 8 characters"),
});

type LoginFormValues = z.infer<typeof loginSchema>;

const REMEMBER_EMAIL_KEY = "asterion_remembered_email";
const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000/api/v1";

export function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [serverError, setServerError] = useState<string | null>(null);
  const [rememberEmail, setRememberEmail] = useState<boolean>(() =>
    Boolean(localStorage.getItem(REMEMBER_EMAIL_KEY))
  );

  // Pre-warm the backend container while the user types credentials
  useEffect(() => {
    const healthUrl = `${API_BASE_URL.replace(/\/api\/v1\/?$/, "")}/health`;
    void fetch(healthUrl, { mode: "cors" }).catch(() => undefined);
  }, []);

  const fromPath =
    (location.state as { from?: { pathname?: string } } | null)?.from
      ?.pathname ?? "/overview";

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginFormValues>({
    resolver: zodResolver(loginSchema),
    defaultValues: {
      email: localStorage.getItem(REMEMBER_EMAIL_KEY) ?? "",
      password: "",
    },
  });

  const onSubmit = async (data: LoginFormValues) => {
    setServerError(null);
    try {
      if (rememberEmail) {
        localStorage.setItem(REMEMBER_EMAIL_KEY, data.email);
      } else {
        localStorage.removeItem(REMEMBER_EMAIL_KEY);
      }
      await login(data.email, data.password);
      navigate(fromPath, { replace: true });
    } catch (err) {
      setServerError(
        err instanceof ApiError ? err.message : "Unable to sign in right now."
      );
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-asterion-bg px-4">
      <Card className="w-full max-w-md">
        <CardHeader>
          <p className="text-xs font-semibold uppercase tracking-wider text-asterion-accent">
            ASTERION Risk Intelligence
          </p>
          <h1 className="mt-1 text-xl font-bold text-asterion-text">
            Sign in to your workspace
          </h1>
          <p className="mt-1 text-sm text-asterion-muted">
            Access credit risk models, portfolio analytics, and monitoring.
          </p>
        </CardHeader>
        <CardContent>
          {serverError && (
            <div className="mb-4 rounded-lg border border-rose-500/30 bg-rose-500/10 px-3 py-2 text-xs text-rose-300">
              {serverError}
            </div>
          )}

          <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
            <div>
              <label
                htmlFor="email"
                className="block text-xs font-medium text-asterion-muted"
              >
                Work Email
              </label>
              <input
                id="email"
                type="email"
                autoComplete="email"
                placeholder="Sonukumarsuman82@gmail.com"
                className="mt-1.5 w-full rounded-lg border border-asterion-border bg-asterion-surface px-3 py-2 text-sm text-asterion-text focus:border-asterion-accent focus:outline-none"
                {...register("email")}
              />
              {errors.email && (
                <p className="mt-1 text-xs text-rose-400">
                  {errors.email.message}
                </p>
              )}
            </div>

            <div>
              <div className="flex items-center justify-between">
                <label
                  htmlFor="password"
                  className="block text-xs font-medium text-asterion-muted"
                >
                  Password
                </label>
                <Link
                  to="/forgot-password"
                  className="text-xs text-asterion-accent hover:underline"
                >
                  Forgot password?
                </Link>
              </div>
              <input
                id="password"
                type="password"
                autoComplete="current-password"
                placeholder="••••••••"
                className="mt-1.5 w-full rounded-lg border border-asterion-border bg-asterion-surface px-3 py-2 text-sm text-asterion-text focus:border-asterion-accent focus:outline-none"
                {...register("password")}
              />
              {errors.password && (
                <p className="mt-1 text-xs text-rose-400">
                  {errors.password.message}
                </p>
              )}
            </div>

            <label className="flex items-center gap-2 text-xs text-asterion-muted cursor-pointer">
              <input
                type="checkbox"
                checked={rememberEmail}
                onChange={(e) => setRememberEmail(e.target.checked)}
                className="h-3.5 w-3.5 rounded border-asterion-border bg-asterion-surface accent-teal-500"
              />
              Remember my email on this device
            </label>

            <Button type="submit" className="w-full" disabled={isSubmitting}>
              {isSubmitting ? "Signing in..." : "Sign In"}
            </Button>
          </form>

          <p className="mt-5 text-center text-xs text-asterion-muted">
            Need an analyst account?{" "}
            <Link to="/register" className="text-asterion-accent hover:underline">
              Register
            </Link>
          </p>
        </CardContent>
      </Card>
    </div>
  );
}
