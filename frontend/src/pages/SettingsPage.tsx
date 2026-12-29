import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Card, CardContent, CardHeader } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Badge";
import { useAuth } from "@/context/AuthContext";
import { authService } from "@/services/authService";
import { ApiError } from "@/services/apiClient";
import type { UserRole } from "@/types/auth";

export function SettingsPage() {
  const { user, refreshUser } = useAuth();
  const queryClient = useQueryClient();

  const [fullName, setFullName] = useState(user?.full_name ?? "");
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [profileMessage, setProfileMessage] = useState<string | null>(null);
  const [profileError, setProfileError] = useState<string | null>(null);

  const usersQuery = useQuery({
    queryKey: ["admin-users"],
    queryFn: () => authService.listUsers(),
    enabled: user?.role === "admin",
  });

  const roleMutation = useMutation({
    mutationFn: ({
      userId,
      role,
    }: {
      userId: string;
      role: UserRole;
    }) => authService.updateUserRole(userId, { role }),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["admin-users"] });
    },
  });

  const handleProfileSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setProfileMessage(null);
    setProfileError(null);
    try {
      await authService.updateMe({
        full_name: fullName,
        ...(newPassword
          ? { current_password: currentPassword, new_password: newPassword }
          : {}),
      });
      await refreshUser();
      setCurrentPassword("");
      setNewPassword("");
      setProfileMessage("Profile updated successfully.");
    } catch (err) {
      setProfileError(
        err instanceof ApiError ? err.message : "Failed to update profile."
      );
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-asterion-text">
          Settings
        </h1>
        <p className="mt-1 text-sm text-asterion-muted">
          Manage your profile, password, and role-based access controls.
        </p>
      </div>

      <Card>
        <CardHeader>
          <h2 className="text-base font-semibold text-asterion-text">
            Profile &amp; Security
          </h2>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleProfileSave} className="max-w-lg space-y-4">
            {profileMessage && (
              <div className="rounded-lg border border-teal-500/30 bg-teal-500/10 px-3 py-2 text-xs text-teal-200">
                {profileMessage}
              </div>
            )}
            {profileError && (
              <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-3 py-2 text-xs text-rose-300">
                {profileError}
              </div>
            )}

            <div>
              <label className="block text-xs font-medium text-asterion-muted">
                Email
              </label>
              <input
                type="email"
                disabled
                value={user?.email ?? ""}
                placeholder="Sonukumarsuman82@gmail.com"
                className="mt-1.5 w-full rounded-lg border border-asterion-border bg-asterion-bg px-3 py-2 text-sm text-asterion-muted"
              />
            </div>

            <div>
              <label
                htmlFor="profile-name"
                className="block text-xs font-medium text-asterion-muted"
              >
                Full Name
              </label>
              <input
                id="profile-name"
                type="text"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                placeholder="Sonu Kumar Suman"
                className="mt-1.5 w-full rounded-lg border border-asterion-border bg-asterion-surface px-3 py-2 text-sm text-asterion-text focus:border-asterion-accent focus:outline-none"
              />
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label
                  htmlFor="current-password"
                  className="block text-xs font-medium text-asterion-muted"
                >
                  Current Password
                </label>
                <input
                  id="current-password"
                  type="password"
                  value={currentPassword}
                  onChange={(e) => setCurrentPassword(e.target.value)}
                  placeholder="Required to change password"
                  className="mt-1.5 w-full rounded-lg border border-asterion-border bg-asterion-surface px-3 py-2 text-sm text-asterion-text focus:border-asterion-accent focus:outline-none"
                />
              </div>
              <div>
                <label
                  htmlFor="new-password"
                  className="block text-xs font-medium text-asterion-muted"
                >
                  New Password
                </label>
                <input
                  id="new-password"
                  type="password"
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  placeholder="Min 8 characters"
                  className="mt-1.5 w-full rounded-lg border border-asterion-border bg-asterion-surface px-3 py-2 text-sm text-asterion-text focus:border-asterion-accent focus:outline-none"
                />
              </div>
            </div>

            <Button type="submit">Save Profile</Button>
          </form>
        </CardContent>
      </Card>

      {user?.role === "admin" && (
        <Card>
          <CardHeader>
            <h2 className="text-base font-semibold text-asterion-text">
              User Management (Admin)
            </h2>
          </CardHeader>
          <CardContent>
            {usersQuery.isLoading ? (
              <p className="text-sm text-asterion-muted">Loading users...</p>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead>
                    <tr className="border-b border-asterion-border text-xs text-asterion-muted">
                      <th className="pb-2 font-medium">Name</th>
                      <th className="pb-2 font-medium">Email</th>
                      <th className="pb-2 font-medium">Role</th>
                      <th className="pb-2 font-medium">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-asterion-border">
                    {usersQuery.data?.map((member) => (
                      <tr key={member.id}>
                        <td className="py-3 text-asterion-text">
                          {member.full_name}
                        </td>
                        <td className="py-3 text-asterion-muted">
                          {member.email}
                        </td>
                        <td className="py-3">
                          <Badge
                            tone={member.role === "admin" ? "teal" : "neutral"}
                          >
                            {member.role}
                          </Badge>
                        </td>
                        <td className="py-3">
                          {member.id !== user.id && (
                            <Button
                              variant="secondary"
                              size="sm"
                              onClick={() =>
                                roleMutation.mutate({
                                  userId: member.id,
                                  role:
                                    member.role === "admin"
                                      ? "analyst"
                                      : "admin",
                                })
                              }
                            >
                              Set{" "}
                              {member.role === "admin" ? "Analyst" : "Admin"}
                            </Button>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </CardContent>
        </Card>
      )}
    </div>
  );
}
