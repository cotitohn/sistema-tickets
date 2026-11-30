import { expect, test } from "vitest";

import { texts } from "../content/texts";
import { validateComment, validateTicket, validateUser } from "./forms";

test("exige título, descripción y categoría", () => {
  const errors = validateTicket({
    titulo: "   ",
    descripcion: "",
    prioridad: "media",
    categoria: " ",
  });
  expect(errors.titulo).toBe(texts.validation.titulo);
  expect(errors.descripcion).toBe(texts.validation.descripcion);
  expect(errors.categoria).toBe(texts.validation.categoria);
});

test("acepta un ticket completo", () => {
  expect(
    validateTicket({
      titulo: "No imprime",
      descripcion: "La impresora no responde.",
      prioridad: "alta",
      categoria: "hardware",
    }),
  ).toEqual({});
});

test("rechaza un comentario vacío y una clave corta", () => {
  expect(validateComment("  ").mensaje).toBe(texts.validation.mensaje);
  expect(
    validateUser({
      nombre: "Ana",
      email: "ana@example.com",
      password: "corta",
      rol: "cliente",
    }).password,
  ).toBe(texts.validation.password);
});
