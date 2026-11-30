import { useQuery } from "@tanstack/react-query";
import { useSearchParams } from "react-router";

import { fetchTickets } from "../api/tickets";
import { Button } from "../components/Button";
import { SelectInput } from "../components/Field";
import { TicketTable } from "../components/TicketTable";
import { texts } from "../content/texts";
import { useSession } from "../features/auth/useSession";
import type { EstadoTicket, PrioridadTicket } from "../types/ticket";

const pageSize = 8;
const estados: EstadoTicket[] = [
  "abierto",
  "pendiente_aprobacion",
  "aprobado",
  "en_progreso",
  "esperando_cliente",
  "cerrado",
];
const prioridades: PrioridadTicket[] = ["baja", "media", "alta", "urgente"];

function isEstado(value: string | null): value is EstadoTicket {
  return estados.some((estado) => estado === value);
}

function isPrioridad(value: string | null): value is PrioridadTicket {
  return prioridades.some((prioridad) => prioridad === value);
}

export function TicketsPage({
  vista,
}: {
  vista: "todos" | "asignados" | "sin-asignar";
}) {
  const session = useSession();
  const [params, setParams] = useSearchParams();
  const page = Math.max(1, Number(params.get("page") ?? "1") || 1);
  const q = params.get("q") ?? "";
  const estadoParam = params.get("estado");
  const prioridadParam = params.get("prioridad");
  const estado = isEstado(estadoParam) ? estadoParam : undefined;
  const prioridad = isPrioridad(prioridadParam) ? prioridadParam : undefined;
  const userId = session.data?.id;

  const tickets = useQuery({
    queryKey: ["tickets", vista, userId, q, estado, prioridad, page],
    queryFn: () =>
      fetchTickets({
        limit: pageSize,
        offset: (page - 1) * pageSize,
        q: q || undefined,
        estado,
        prioridad,
        asignado_a: vista === "asignados" ? userId : undefined,
        sin_asignar: vista === "sin-asignar",
      }),
    enabled: vista !== "asignados" || userId !== undefined,
  });

  function updatePage(nextPage: number) {
    const next = new URLSearchParams(params);
    next.set("page", String(nextPage));
    setParams(next);
  }

  const total = tickets.data?.total ?? 0;
  const from = total === 0 ? 0 : (page - 1) * pageSize + 1;
  const to = Math.min(page * pageSize, total);

  function update(key: string, value: string) {
    const next = new URLSearchParams(params);
    if (value) {
      next.set(key, value);
    } else {
      next.delete(key);
    }
    next.delete("page");
    setParams(next);
  }

  return (
    <section className="panel p-4 md:p-5">
      <h2 className="text-xl font-semibold">
        {vista === "asignados"
          ? texts.nav.assigned
          : vista === "sin-asignar"
            ? texts.nav.unassigned
            : texts.nav.tickets}
      </h2>
      <div
        className="mt-4 flex flex-wrap gap-3"
        aria-label={texts.tickets.filters}
      >
        <SelectInput
          aria-label={texts.tickets.priority}
          value={prioridad ?? ""}
          onChange={(event) => update("prioridad", event.target.value)}
        >
          <option value="">{texts.tickets.allPriorities}</option>
          {prioridades.map((item) => (
            <option key={item} value={item}>
              {texts.prioridad[item]}
            </option>
          ))}
        </SelectInput>
        <SelectInput
          aria-label={texts.tickets.status}
          value={estado ?? ""}
          onChange={(event) => update("estado", event.target.value)}
        >
          <option value="">{texts.tickets.allStates}</option>
          {estados.map((item) => (
            <option key={item} value={item}>
              {texts.estado[item]}
            </option>
          ))}
        </SelectInput>
      </div>
      <div className="mt-4" aria-busy={tickets.isLoading}>
        {tickets.isLoading ? (
          <p role="status">{texts.tickets.loading}</p>
        ) : tickets.isError ? (
          <p role="alert">{texts.errors.generic}</p>
        ) : (
          <TicketTable tickets={tickets.data?.items ?? []} />
        )}
      </div>
      <div className="mt-4 flex items-center justify-between gap-3 text-sm">
        <p>{texts.tickets.range(from, to, total)}</p>
        <div className="flex gap-2">
          <Button
            variant="ghost"
            aria-label={texts.tickets.previous}
            disabled={page <= 1}
            onClick={() => updatePage(page - 1)}
          >
            ‹
          </Button>
          <span>
            {texts.tickets.page} {page}
          </span>
          <Button
            variant="ghost"
            aria-label={texts.tickets.next}
            disabled={page * pageSize >= total}
            onClick={() => updatePage(page + 1)}
          >
            ›
          </Button>
        </div>
      </div>
    </section>
  );
}
