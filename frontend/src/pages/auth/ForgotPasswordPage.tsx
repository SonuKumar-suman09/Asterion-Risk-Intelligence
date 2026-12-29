import { Link } from "react-router-dom";
import { useState } from "react";
import { Card, CardContent, CardHeader } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";

export function ForgotPasswordPage() {
  const [submitted, setSubmitted] = useState(false);

  return (
    <div className="flex min-h-screen items-center justify-center bg-asterion-bg px-4">
      <Card className="w-full max-w-md">
        <CardHeader>
          <p className="text-xs font-semibold uppercase tracking-wider text-asterion-accent">
            ASTERION Risk Intelligence
          </p>
          <h1 className="mt-1 text-xl font-bold text-asterion-text">
            Reset Password
          </h1>
          <p className="mt-1 text-sm text-asterion-muted">
            Enter your registered email to request a password reset from an administrator.
          </p>
        </CardHeader>
        <CardContent>
          {submitted ? (
            <div className="rounded-lg border border-teal-500/30 bg-teal-500/10 p-4 text-sm text-teal-200">
              If an account exists for that email, reset instructions have been queued.
            </div>
          ) : (
            <form
              onSubmit={(e) => {
                e.preventDefault();
                setSubmitted(true);
              }}
              className="space-y-4"
            >
              <div>
                <label
                  htmlFor="reset-email"
                  className="block text-xs font-medium text-asterion-muted"
                >
                  Work Email
                </label>
                <input
                  id="reset-email"
                  type="email"
                  required
                  placeholder="Sonukumarsuman82@gmail.com"
                  className="mt-1.5 w-full rounded-lg border border-asterion-border bg-asterion-surface px-3 py-2 text-sm text-asterion-text focus:border-asterion-accent focus:outline-none"
                />
              </div>
              <Button type="submit" className="w-full">
                Request Reset
              </Button>
            </form>
          )}
          <p className="mt-5 text-center text-xs text-asterion-muted">
            <Link to="/login" className="text-asterion-accent hover:underline">
              Back to Sign In
            </Link>
          </p>
        </CardContent>
      </Card>
    </div>
  );
}
