import { texts } from "../content/texts";
import type { TicketCreate } from "../types/ticket";
import type { UserCreate } from "../types/user";

const emailPattern = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;

export function validateTicket(input: TicketCreate): Record<string, string> {
  const errors: Record<string, string> = {};
  if (input.titulo.trim().length === 0 || input.titulo.trim().length > 200) {
    errors.titulo = texts.validation.titulo;
  }
  if (
    input.descripcion.trim().length === 0 ||
    input.descripcion.trim().length > 8000
  ) {
    errors.descripcion = texts.validation.descripcion;
  }
  if (
    input.categoria.trim().length === 0 ||
    input.categoria.trim().length > 80
  ) {
    errors.categoria = texts.validation.categoria;
  }
  return errors;
}

export function validateComment(mensaje: string): Record<string, string> {
  const errors: Record<string, string> = {};
  if (mensaje.trim().length === 0 || mensaje.trim().length > 4000) {
    errors.mensaje = texts.validation.mensaje;
  }
  return errors;
}

export function validateUser(input: UserCreate): Record<string, string> {
  const errors: Record<string, string> = {};
  if (input.nombre.trim().length === 0 || input.nombre.trim().length > 120) {
    errors.nombre = texts.validation.nombre;
  }
  if (!emailPattern.test(input.email.trim().toLowerCase())) {
    errors.email = texts.validation.email;
  }
  if (input.password.length < 12 || input.password.length > 128) {
    errors.password = texts.validation.password;
  }
  return errors;
}

export function validatePasswordChange(
  currentPassword: string,
  newPassword: string,
  confirmation: string,
): Record<string, string> {
  const errors: Record<string, string> = {};
  if (currentPassword.length === 0) {
    errors.current_password = texts.validation.required;
  }
  if (newPassword.length < 12 || newPassword.length > 128) {
    errors.new_password = texts.validation.password;
  }
  if (newPassword !== confirmation) {
    errors.confirmacion = texts.password.mismatch;
  }
  return errors;
}
