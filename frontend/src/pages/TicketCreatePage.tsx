import { useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router";

import { ApiError } from "../api/http";
import { createTicket } from "../api/tickets";
import { Button } from "../components/Button";
import { Field, SelectInput, TextArea, TextInput } from "../components/Field";
import { texts } from "../content/texts";
import { validateTicket } from "../features/forms";
import type { PrioridadTicket, TicketCreate } from "../types/ticket";

const prioridades: PrioridadTicket[] = ["baja", "media", "alta", "urgente"];

const empty: TicketCreate = {
  titulo: "",
  descripcion: "",
  prioridad: "media",
  categoria: "",
};

export function TicketCreatePage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [form, setForm] = useState<TicketCreate>(empty);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [formError, setFormError] = useState("");
  const [pending, setPending] = useState(false);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const nextErrors = validateTicket(form);
    setErrors(nextErrors);
    setFormError("");
    if (Object.keys(nextErrors).length > 0) {
      return;
    }
    setPending(true);
    try {
      const created = await createTicket({
        ...form,
        titulo: form.titulo.trim(),
        descripcion: form.descripcion.trim(),
        categoria: form.categoria.trim(),
      });
      await queryClient.invalidateQueries({ queryKey: ["tickets"] });
      await navigate(`/tickets/${created.id}`);
    } catch (caught) {
      if (caught instanceof ApiError) {
        setErrors(caught.fields);
        setFormError(caught.message);
      } else {
        setFormError(texts.errors.generic);
      }
    } finally {
      setPending(false);
    }
  }

  return (
    <section className="panel mx-auto w-full max-w-2xl p-5 md:p-7">
      <h2 className="text-2xl font-semibold">{texts.create.title}</h2>
      <p className="mt-2 text-cyan-50/80">{texts.create.subtitle}</p>
      <form
        className="mt-6 flex flex-col gap-4"
        onSubmit={(event) => void onSubmit(event)}
      >
        <Field id="titulo" label={texts.create.titulo} error={errors.titulo}>
          <TextInput
            id="titulo"
            value={form.titulo}
            maxLength={200}
            error={errors.titulo}
            onChange={(event) =>
              setForm({ ...form, titulo: event.target.value })
            }
          />
        </Field>
        <Field
          id="descripcion"
          label={texts.create.descripcion}
          error={errors.descripcion}
        >
          <TextArea
            id="descripcion"
            value={form.descripcion}
            maxLength={8000}
            error={errors.descripcion}
            onChange={(event) =>
              setForm({ ...form, descripcion: event.target.value })
            }
          />
        </Field>
        <Field id="prioridad" label={texts.create.prioridad}>
          <SelectInput
            id="prioridad"
            value={form.prioridad}
            onChange={(event) =>
              setForm({
                ...form,
                prioridad: event.target.value as PrioridadTicket,
              })
            }
          >
            {prioridades.map((item) => (
              <option key={item} value={item}>
                {texts.prioridad[item]}
              </option>
            ))}
          </SelectInput>
        </Field>
        <Field
          id="categoria"
          label={texts.create.categoria}
          error={errors.categoria}
        >
          <TextInput
            id="categoria"
            value={form.categoria}
            maxLength={80}
            error={errors.categoria}
            onChange={(event) =>
              setForm({ ...form, categoria: event.target.value })
            }
          />
        </Field>
        {formError ? (
          <p role="alert" className="text-sm text-rose-200">
            {formError}
          </p>
        ) : null}
        <Button type="submit" disabled={pending}>
          {pending ? texts.create.pending : texts.create.submit}
        </Button>
      </form>
    </section>
  );
}
