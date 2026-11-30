import type {
  AprobacionCreate,
  AprobacionResult,
  EstadoTicket,
  PrioridadTicket,
  TicketCreate,
  TicketPage,
  TicketRead,
  TicketUpdate,
} from "../types/ticket";
import { apiRead } from "./http";
import { parseAprobacion, parseTicket, parseTicketPage } from "./parse";

export interface TicketFilters {
  limit: number;
  offset: number;
  estado?: EstadoTicket;
  prioridad?: PrioridadTicket;
  asignado_a?: number;
  sin_asignar?: boolean;
  q?: string;
}

export function fetchTickets(filters: TicketFilters): Promise<TicketPage> {
  const params = new URLSearchParams({
    limit: String(filters.limit),
    offset: String(filters.offset),
  });
  if (filters.estado) {
    params.set("estado", filters.estado);
  }
  if (filters.prioridad) {
    params.set("prioridad", filters.prioridad);
  }
  if (filters.asignado_a !== undefined) {
    params.set("asignado_a", String(filters.asignado_a));
  }
  if (filters.sin_asignar) {
    params.set("sin_asignar", "true");
  }
  if (filters.q) {
    params.set("q", filters.q);
  }
  return apiRead(
    `/api/v1/tickets?${params.toString()}`,
    "GET",
    parseTicketPage,
  );
}

export function fetchTicket(ticketId: number): Promise<TicketRead> {
  return apiRead(`/api/v1/tickets/${ticketId}`, "GET", parseTicket);
}

export function createTicket(data: TicketCreate): Promise<TicketRead> {
  return apiRead("/api/v1/tickets", "POST", parseTicket, data);
}

export function updateEstado(
  ticketId: number,
  data: TicketUpdate,
): Promise<TicketRead> {
  return apiRead(`/api/v1/tickets/${ticketId}`, "PATCH", parseTicket, data);
}

export function updateAsignacion(
  ticketId: number,
  asignadoA: number | null,
): Promise<TicketRead> {
  return apiRead(
    `/api/v1/tickets/${ticketId}/asignacion`,
    "PATCH",
    parseTicket,
    {
      asignado_a: asignadoA,
    },
  );
}

export function requestApproval(
  ticketId: number,
  data: AprobacionCreate,
): Promise<AprobacionResult> {
  return apiRead(
    `/api/v1/tickets/${ticketId}/aprobacion`,
    "POST",
    parseAprobacion,
    data,
  );
}

export function approveTicket(ticketId: number): Promise<TicketRead> {
  return apiRead(`/api/v1/tickets/${ticketId}/aprobar`, "POST", parseTicket);
}
