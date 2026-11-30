import type { UserCreate, UserPage, UserRead, UserUpdate } from "../types/user";
import { apiRead } from "./http";
import { parseUser, parseUserPage } from "./parse";

export function fetchUsers(limit: number, offset: number): Promise<UserPage> {
  const params = new URLSearchParams({
    limit: String(limit),
    offset: String(offset),
  });
  return apiRead(`/api/v1/users?${params.toString()}`, "GET", parseUserPage);
}

export function createUser(data: UserCreate): Promise<UserRead> {
  return apiRead("/api/v1/users", "POST", parseUser, data);
}

export function updateUser(
  userId: number,
  data: UserUpdate,
): Promise<UserRead> {
  return apiRead(`/api/v1/users/${userId}`, "PATCH", parseUser, data);
}
