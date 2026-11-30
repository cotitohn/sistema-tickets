import type { AttachmentPage, AttachmentRead } from "../types/attachment";
import type { CommentPage, CommentRead } from "../types/comment";
import type {
  AprobacionResult,
  EstadoTicket,
  PrioridadTicket,
  TicketPage,
  TicketRead,
} from "../types/ticket";
import type { Rol, UserPage, UserRead } from "../types/user";
import {
  readBoolean,
  readNullableNumber,
  readNullableString,
  readNumber,
  readRecord,
  readString,
} from "./http";

const estados: readonly EstadoTicket[] = [
  "abierto",
  "pendiente_aprobacion",
  "aprobado",
  "en_progreso",
  "esperando_cliente",
  "cerrado",
];
const prioridades: readonly PrioridadTicket[] = [
  "baja",
  "media",
  "alta",
  "urgente",
];
const roles: readonly Rol[] = ["tecnico", "cliente"];

function oneOf<T extends string>(value: string, options: readonly T[]): T {
  const found = options.find((option) => option === value);
  if (!found) {
    throw new Error(value);
  }
  return found;
}

export function parseUser(value: unknown): UserRead {
  const record = readRecord(value);
  return {
    id: readNumber(record, "id"),
    nombre: readString(record, "nombre"),
    email: readString(record, "email"),
    rol: oneOf(readString(record, "rol"), roles),
    activo: readBoolean(record, "activo"),
    debe_cambiar_password: readBoolean(record, "debe_cambiar_password"),
    created_at: readString(record, "created_at"),
  };
}

export function parseUserPage(value: unknown): UserPage {
  const record = readRecord(value);
  const items = record.items;
  if (!Array.isArray(items)) {
    throw new Error("items");
  }
  return {
    items: items.map((item) => parseUser(item)),
    total: readNumber(record, "total"),
    limit: readNumber(record, "limit"),
    offset: readNumber(record, "offset"),
  };
}

export function parseTicket(value: unknown): TicketRead {
  const record = readRecord(value);
  return {
    id: readNumber(record, "id"),
    titulo: readString(record, "titulo"),
    descripcion: readString(record, "descripcion"),
    estado: oneOf(readString(record, "estado"), estados),
    prioridad: oneOf(readString(record, "prioridad"), prioridades),
    categoria: readString(record, "categoria"),
    creado_por: readNumber(record, "creado_por"),
    asignado_a: readNullableNumber(record, "asignado_a"),
    aprobador_id: readNullableNumber(record, "aprobador_id"),
    aprobacion_titulo: readNullableString(record, "aprobacion_titulo"),
    aprobacion_descripcion: readNullableString(record, "aprobacion_descripcion"),
    creador_nombre: readString(record, "creador_nombre"),
    asignado_nombre: readNullableString(record, "asignado_nombre"),
    aprobador_nombre: readNullableString(record, "aprobador_nombre"),
    created_at: readString(record, "created_at"),
    updated_at: readString(record, "updated_at"),
    closed_at: readNullableString(record, "closed_at"),
  };
}

export function parseTicketPage(value: unknown): TicketPage {
  const record = readRecord(value);
  const items = record.items;
  if (!Array.isArray(items)) {
    throw new Error("items");
  }
  return {
    items: items.map((item) => parseTicket(item)),
    total: readNumber(record, "total"),
    limit: readNumber(record, "limit"),
    offset: readNumber(record, "offset"),
  };
}

export function parseAprobacion(value: unknown): AprobacionResult {
  const record = readRecord(value);
  return {
    ticket: parseTicket(record.ticket),
    correo_enviado: readBoolean(record, "correo_enviado"),
  };
}

export function parseAttachment(value: unknown): AttachmentRead {
  const record = readRecord(value);
  return {
    id: readNumber(record, "id"),
    ticket_id: readNumber(record, "ticket_id"),
    comment_id: readNullableNumber(record, "comment_id"),
    autor_id: readNumber(record, "autor_id"),
    autor_nombre: readString(record, "autor_nombre"),
    nombre_original: readString(record, "nombre_original"),
    tipo_mime: readString(record, "tipo_mime"),
    tamano_bytes: readNumber(record, "tamano_bytes"),
    created_at: readString(record, "created_at"),
  };
}

export function parseAttachmentPage(value: unknown): AttachmentPage {
  const record = readRecord(value);
  const items = record.items;
  if (!Array.isArray(items)) {
    throw new Error("items");
  }
  return {
    items: items.map((item) => parseAttachment(item)),
    total: readNumber(record, "total"),
    limit: readNumber(record, "limit"),
    offset: readNumber(record, "offset"),
  };
}

export function parseComment(value: unknown): CommentRead {
  const record = readRecord(value);
  return {
    id: readNumber(record, "id"),
    ticket_id: readNumber(record, "ticket_id"),
    autor_id: readNumber(record, "autor_id"),
    autor_nombre: readString(record, "autor_nombre"),
    mensaje: readString(record, "mensaje"),
    created_at: readString(record, "created_at"),
  };
}

export function parseCommentPage(value: unknown): CommentPage {
  const record = readRecord(value);
  const items = record.items;
  if (!Array.isArray(items)) {
    throw new Error("items");
  }
  return {
    items: items.map((item) => parseComment(item)),
    total: readNumber(record, "total"),
    limit: readNumber(record, "limit"),
    offset: readNumber(record, "offset"),
  };
}
