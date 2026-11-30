import { useQuery } from "@tanstack/react-query";

import { fetchHealth } from "../api/health";
import { texts } from "../content/texts";

export function HealthStatus() {
  const health = useQuery({
    queryKey: ["health"],
    queryFn: fetchHealth,
  });

  let message: string = texts.health.loading;
  if (health.isError) {
    message = texts.health.error;
  } else if (health.data?.status === "ok") {
    message = texts.health.ok;
  }

  return <p role="status">{message}</p>;
}
