import { ApiError, apiRead, apiVoid } from "./http";
import { parseUser } from "./parse";
import type { UserRead } from "../types/user";

export async function fetchMe(): Promise<UserRead | null> {
  try {
    return await apiRead("/api/v1/auth/me", "GET", parseUser);
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) {
      return null;
    }
    throw error;
  }
}

export function login(email: string, password: string): Promise<UserRead> {
  return apiRead("/api/v1/auth/login", "POST", parseUser, { email, password });
}

export function logout(): Promise<void> {
  return apiVoid("/api/v1/auth/logout", "POST");
}

export function changePassword(
  currentPassword: string,
  newPassword: string,
): Promise<void> {
  return apiVoid("/api/v1/auth/change-password", "POST", {
    current_password: currentPassword,
    new_password: newPassword,
  });
}
