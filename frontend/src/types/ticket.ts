export type EstadoTicket =
  | "abierto"
  | "pendiente_aprobacion"
  | "aprobado"
  | "en_progreso"
  | "esperando_cliente"
  | "cerrado";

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

export interface AprobacionCreate {
  aprobador_id: number;
  titulo: string;
  descripcion: string;
}

export interface AprobacionResult {
  ticket: TicketRead;
  correo_enviado: boolean;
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
  aprobador_id: number | null;
  aprobacion_titulo: string | null;
  aprobacion_descripcion: string | null;
  creador_nombre: string;
  asignado_nombre: string | null;
  aprobador_nombre: string | null;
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
