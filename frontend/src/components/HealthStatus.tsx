import { useQuery } from "@tanstack/react-query";

import { fetchHealth } from "../api/health";
import { texts } from "../content/texts";

export function HealthStatus({ compact = false }: { compact?: boolean }) {
  const health = useQuery({
    queryKey: ["health"],
    queryFn: fetchHealth,
  });

  const online = health.data?.status === "ok";
  const message = health.isError
    ? compact
      ? texts.health.offline
      : texts.health.error
    : online
      ? compact
        ? texts.health.online
        : texts.health.ok
      : texts.health.loading;

  return (
    <p
      role="status"
      className={compact ? "text-sm text-cyan-50/90" : "text-sm"}
    >
      {compact ? `${texts.health.system} · ${message}` : message}
    </p>
  );
}
