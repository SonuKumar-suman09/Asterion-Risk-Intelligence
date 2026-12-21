import { apiRequest } from "./apiClient";
import type { AuthTokenResponse, User, UserRole } from "@/types/auth";

export const authService = {
  register(payload: { email: string; full_name: string; password: string }) {
    return apiRequest<AuthTokenResponse>("/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  login(payload: { email: string; password: string }) {
    return apiRequest<AuthTokenResponse>("/auth/login", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  logout() {
    return apiRequest<{ message: string }>("/auth/logout", {
      method: "POST",
    });
  },

  getMe() {
    return apiRequest<User>("/auth/me");
  },

  updateMe(payload: {
    full_name?: string;
    current_password?: string;
    new_password?: string;
  }) {
    return apiRequest<User>("/auth/me", {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },

  listUsers() {
    return apiRequest<User[]>("/auth/users");
  },

  updateUserRole(
    userId: string,
    payload: { role?: UserRole; is_active?: boolean }
  ) {
    return apiRequest<User>(`/auth/users/${userId}/role`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },
};
