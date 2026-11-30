import type { HealthRead } from "../types/health";

export async function fetchHealth(): Promise<HealthRead> {
  const response = await fetch("/api/health");
  if (!response.ok) {
    throw new Error("health check failed");
  }

  const body: unknown = await response.json();
  if (
    typeof body === "object" &&
    body !== null &&
    "status" in body &&
    typeof body.status === "string"
  ) {
    return { status: body.status };
  }

  throw new Error("invalid health response");
}
