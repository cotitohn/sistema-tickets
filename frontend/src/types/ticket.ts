export type EstadoTicket =
  "abierto" | "en_progreso" | "esperando_cliente" | "cerrado";

export type PrioridadTicket = "baja" | "media" | "alta" | "urgente";

export interface TicketCreate {
  titulo: string;
  descripcion: string;
  prioridad: PrioridadTicket;
  categoria: string;
}

export interface TicketUpdate {
  estado: EstadoTicket;
}

export interface TicketAsignacion {
  asignado_a: number | null;
}

export interface TicketRead {
  id: number;
  titulo: string;
  descripcion: string;
  estado: EstadoTicket;
  prioridad: PrioridadTicket;
  categoria: string;
  creado_por: number;
  asignado_a: number | null;
  creador_nombre: string;
  asignado_nombre: string | null;
  created_at: string;
  updated_at: string;
  closed_at: string | null;
}

export interface TicketPage {
  items: TicketRead[];
  total: number;
  limit: number;
  offset: number;
}
