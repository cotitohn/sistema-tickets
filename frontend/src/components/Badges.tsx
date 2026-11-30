import { texts } from "../content/texts";
import type { EstadoTicket, PrioridadTicket } from "../types/ticket";

const estadoClass: Record<EstadoTicket, string> = {
  abierto: "bg-emerald-400/20 text-emerald-100",
  pendiente_aprobacion: "bg-amber-300/20 text-amber-100",
  aprobado: "bg-violet-300/20 text-violet-100",
  en_progreso: "bg-sky-400/20 text-sky-100",
  esperando_cliente: "bg-amber-300/20 text-amber-100",
  cerrado: "bg-slate-300/15 text-slate-100",
};

const prioridadClass: Record<PrioridadTicket, string> = {
  baja: "bg-emerald-400/15 text-emerald-100",
  media: "bg-sky-400/15 text-sky-100",
  alta: "bg-orange-400/20 text-orange-100",
  urgente: "bg-rose-400/20 text-rose-100",
};

function pill(className: string, label: string) {
  return (
    <span
      className={`inline-flex rounded-full px-3 py-1 text-xs font-medium ${className}`}
    >
      {label}
    </span>
  );
}

export function EstadoBadge({ estado }: { estado: EstadoTicket }) {
  return pill(estadoClass[estado], texts.estado[estado]);
}

export function PrioridadBadge({ prioridad }: { prioridad: PrioridadTicket }) {
  return pill(prioridadClass[prioridad], texts.prioridad[prioridad]);
}

export function initials(nombre: string): string {
  return nombre
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part.charAt(0).toUpperCase())
    .join("");
}
