import { useQueries, useQuery } from "@tanstack/react-query";
import { Link } from "react-router";

import { fetchTickets } from "../api/tickets";
import { EstadoBadge, PrioridadBadge } from "../components/Badges";
import { StatCard } from "../components/StatCard";
import { TicketTable } from "../components/TicketTable";
import { tiempoRelativo } from "../content/time";
import { texts } from "../content/texts";
import { useSession } from "../features/auth/useSession";
import type { EstadoTicket } from "../types/ticket";

const estados: EstadoTicket[] = [
  "abierto",
  "pendiente_aprobacion",
  "aprobado",
  "en_progreso",
  "esperando_cliente",
  "cerrado",
];

const tones = {
  abierto: "blue",
  pendiente_aprobacion: "amber",
  aprobado: "violet",
  en_progreso: "cyan",
  esperando_cliente: "amber",
  cerrado: "green",
} as const;

export function DashboardPage() {
  const session = useSession();
  const user = session.data;
  const counts = useQueries({
    queries: estados.map((estado) => ({
      queryKey: ["tickets", "count", estado],
      queryFn: () => fetchTickets({ estado, limit: 1, offset: 0 }),
    })),
  });
  const queue = useQuery({
    queryKey: ["tickets", "queue"],
    queryFn: () => fetchTickets({ limit: 5, offset: 0 }),
  });
  const tasks = useQuery({
    queryKey: ["tickets", "mine", user?.id],
    queryFn: () =>
      fetchTickets({
        asignado_a: user?.id,
        limit: 4,
        offset: 0,
      }),
    enabled: user?.rol === "tecnico" && user.id !== undefined,
  });

  return (
    <div className="flex min-w-0 flex-col gap-4">
      <p className="px-1 text-cyan-50/80">
        {user?.rol === "tecnico"
          ? texts.dashboard.subtitle
          : texts.dashboard.clientSubtitle}
      </p>
      <section className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        {estados.map((estado, index) => {
          const total = counts[index]?.data?.total;
          return (
            <StatCard
              key={estado}
              label={texts.stats[estado]}
              value={total === undefined ? "…" : String(total)}
              tone={tones[estado]}
            />
          );
        })}
      </section>
      <div className="grid min-w-0 gap-4 xl:grid-cols-[minmax(0,1fr)_320px]">
        <section
          className="panel min-w-0 p-4 md:p-5"
          aria-busy={queue.isLoading}
        >
          <div className="mb-3 flex items-center justify-between gap-3">
            <h2 className="text-xl font-semibold">{texts.dashboard.queue}</h2>
            <Link
              to="/tickets"
              className="text-sm text-cyan-100 underline-offset-4 hover:underline"
            >
              {texts.dashboard.viewAll}
            </Link>
          </div>
          {queue.isLoading ? (
            <p role="status">{texts.tickets.loading}</p>
          ) : (
            <TicketTable tickets={queue.data?.items ?? []} />
          )}
        </section>
        <aside className="panel min-w-0 p-4 md:p-5">
          {user?.rol === "tecnico" ? (
            <>
              <h2 className="text-xl font-semibold">{texts.dashboard.tasks}</h2>
              <p className="mt-1 text-sm text-cyan-50/75">
                {texts.dashboard.tasksHint}
              </p>
              <ul className="mt-4 flex flex-col gap-3">
                {(tasks.data?.items ?? []).map((ticket) => (
                  <li key={ticket.id} className="rounded-3xl bg-white/10 p-3">
                    <Link
                      to={`/tickets/${ticket.id}`}
                      className="block break-words font-medium hover:underline"
                    >
                      #{ticket.id} {ticket.titulo}
                    </Link>
                    <div className="mt-2 flex flex-wrap gap-2">
                      <PrioridadBadge prioridad={ticket.prioridad} />
                      <EstadoBadge estado={ticket.estado} />
                    </div>
                    <p className="mt-2 text-xs text-cyan-50/70">
                      {tiempoRelativo(ticket.updated_at)}
                    </p>
                  </li>
                ))}
              </ul>
              {tasks.data?.items.length === 0 ? (
                <p className="mt-4 text-sm text-cyan-50/80">
                  {texts.dashboard.emptyTasks}
                </p>
              ) : null}
            </>
          ) : (
            <>
              <h2 className="text-xl font-semibold">
                {texts.dashboard.clientHelpTitle}
              </h2>
              <p className="mt-3 text-sm leading-6 text-cyan-50/85">
                {texts.dashboard.clientHelp}
              </p>
            </>
          )}
        </aside>
      </div>
    </div>
  );
}
