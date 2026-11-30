import { Link } from "react-router";

import { tiempoRelativo } from "../content/time";
import { texts } from "../content/texts";
import type { TicketRead } from "../types/ticket";
import { EstadoBadge, PrioridadBadge, initials } from "./Badges";

export function TicketTable({ tickets }: { tickets: TicketRead[] }) {
  if (tickets.length === 0) {
    return (
      <p className="px-2 py-8 text-center text-cyan-50/80">
        {texts.tickets.empty}
      </p>
    );
  }

  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[760px] border-separate border-spacing-y-2 text-left text-sm">
        <thead className="text-xs uppercase tracking-wide text-cyan-100/70">
          <tr>
            <th className="px-3 font-medium">{texts.tickets.id}</th>
            <th className="px-3 font-medium">{texts.tickets.ticket}</th>
            <th className="px-3 font-medium">{texts.tickets.requester}</th>
            <th className="px-3 font-medium">{texts.tickets.priority}</th>
            <th className="px-3 font-medium">{texts.tickets.status}</th>
            <th className="px-3 font-medium">{texts.tickets.assignee}</th>
            <th className="px-3 font-medium">{texts.tickets.updated}</th>
          </tr>
        </thead>
        <tbody>
          {tickets.map((ticket) => (
            <tr key={ticket.id} className="bg-white/5">
              <td className="rounded-l-2xl px-3 py-3 text-cyan-100">
                #{ticket.id}
              </td>
              <td className="px-3 py-3">
                <Link
                  to={`/tickets/${ticket.id}`}
                  className="font-medium text-white underline-offset-4 hover:underline"
                >
                  {ticket.titulo}
                </Link>
                <p className="text-xs text-cyan-100/70">{ticket.categoria}</p>
              </td>
              <td className="px-3 py-3">
                <span className="mr-2 inline-flex h-7 w-7 items-center justify-center rounded-full bg-white/15 text-xs">
                  {initials(ticket.creador_nombre)}
                </span>
                {ticket.creador_nombre}
              </td>
              <td className="px-3 py-3">
                <PrioridadBadge prioridad={ticket.prioridad} />
              </td>
              <td className="px-3 py-3">
                <EstadoBadge estado={ticket.estado} />
              </td>
              <td className="px-3 py-3">
                {ticket.asignado_nombre ?? texts.tickets.unassigned}
              </td>
              <td className="rounded-r-2xl px-3 py-3 text-cyan-50/80">
                {tiempoRelativo(ticket.updated_at)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
