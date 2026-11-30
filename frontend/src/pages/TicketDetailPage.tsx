import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState, type FormEvent } from "react";
import { Link, useParams } from "react-router";

import { fetchAttachments, uploadAttachments } from "../api/attachments";
import { createComment, fetchComments } from "../api/comments";
import { ApiError } from "../api/http";
import {
  approveTicket,
  fetchTicket,
  requestApproval,
  updateAsignacion,
  updateEstado,
} from "../api/tickets";
import { fetchUsers } from "../api/users";
import { AttachmentGallery, ImagePicker } from "../components/Attachments";
import { EstadoBadge, PrioridadBadge } from "../components/Badges";
import { Button } from "../components/Button";
import { Field, SelectInput, TextArea, TextInput } from "../components/Field";
import { tiempoRelativo } from "../content/time";
import { texts } from "../content/texts";
import { useSession } from "../features/auth/useSession";
import {
  MAX_COMMENT_IMAGES,
  MAX_TICKET_IMAGES,
  imageError,
} from "../features/attachments";
import { validateComment } from "../features/forms";
import type { EstadoTicket } from "../types/ticket";

const siguientes: Record<EstadoTicket, readonly EstadoTicket[]> = {
  abierto: ["en_progreso", "cerrado"],
  pendiente_aprobacion: [],
  aprobado: ["en_progreso", "cerrado"],
  en_progreso: ["esperando_cliente", "cerrado"],
  esperando_cliente: ["en_progreso", "cerrado"],
  cerrado: [],
};

export function TicketDetailPage() {
  const params = useParams();
  const ticketId = Number(params.ticketId);
  const validId = Number.isInteger(ticketId) && ticketId > 0;
  const session = useSession();
  const queryClient = useQueryClient();
  const tecnico = session.data?.rol === "tecnico";
  const ticket = useQuery({
    queryKey: ["tickets", "detail", ticketId],
    queryFn: () => fetchTicket(ticketId),
    enabled: validId,
    retry: false,
  });
  const comments = useQuery({
    queryKey: ["comments", ticketId],
    queryFn: () => fetchComments(ticketId, 100, 0),
    enabled: validId && ticket.isSuccess,
  });
  const attachments = useQuery({
    queryKey: ["attachments", ticketId],
    queryFn: () => fetchAttachments(ticketId),
    enabled: validId && ticket.isSuccess,
  });
  const users = useQuery({
    queryKey: ["users", "list"],
    queryFn: () => fetchUsers(100, 0),
    enabled: tecnico,
  });
  const [estado, setEstado] = useState<EstadoTicket | "">("");
  const [asignado, setAsignado] = useState<string | null>(null);
  const [mensaje, setMensaje] = useState("");
  const [imagenesTicket, setImagenesTicket] = useState<File[]>([]);
  const [imagenesComentario, setImagenesComentario] = useState<File[]>([]);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [formError, setFormError] = useState("");
  const [pending, setPending] = useState<
    | "estado"
    | "asignacion"
    | "comentario"
    | "imagen"
    | "aprobacion"
    | "aprobar"
    | null
  >(null);
  const [tituloAprobacion, setTituloAprobacion] = useState("");
  const [textoAprobacion, setTextoAprobacion] = useState("");
  const [aprobadorId, setAprobadorId] = useState("");
  const [avisoAprobacion, setAvisoAprobacion] = useState("");

  const ticketCargado = ticket.data?.id;
  useEffect(() => {
    if (ticketCargado === undefined) {
      return;
    }
    setTituloAprobacion(texts.approval.title(ticketCargado));
    setTextoAprobacion(texts.approval.body(ticketCargado));
  }, [ticketCargado]);

  if (
    !validId ||
    (ticket.error instanceof ApiError && ticket.error.status === 404)
  ) {
    return (
      <section className="panel p-6">
        <p role="alert">{texts.tickets.missing}</p>
        <Link
          to="/tickets"
          className="mt-4 inline-block text-cyan-100 underline"
        >
          {texts.tickets.back}
        </Link>
      </section>
    );
  }
  if (ticket.isError || !ticket.data) {
    return (
      <p role={ticket.isError ? "alert" : "status"}>
        {ticket.isError ? texts.errors.generic : texts.tickets.loading}
      </p>
    );
  }

  const current = ticket.data;
  const selectedEstado = estado || current.estado;
  const selectedAsignado =
    asignado === null ? String(current.asignado_a ?? "") : asignado;
  const tecnicos = (users.data?.items ?? []).filter(
    (user) => user.rol === "tecnico" && user.activo,
  );
  const personas = (users.data?.items ?? []).filter((user) => user.activo);
  const opcionesEstado = [
    current.estado,
    ...siguientes[current.estado].filter((item) => item !== current.estado),
  ];
  const puedeAprobar =
    current.estado === "pendiente_aprobacion" &&
    session.data?.id === current.aprobador_id;

  async function saveEstado(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!isEstado(selectedEstado) || selectedEstado === current.estado) {
      return;
    }
    await run("estado", async () => {
      await updateEstado(ticketId, { estado: selectedEstado });
    });
  }

  async function sendAprobacion(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!aprobadorId) {
      setErrors({ aprobador: texts.approval.pick });
      return;
    }
    setAvisoAprobacion("");
    setPending("aprobacion");
    setFormError("");
    try {
      const result = await requestApproval(ticketId, {
        aprobador_id: Number(aprobadorId),
        titulo: tituloAprobacion.trim(),
        descripcion: textoAprobacion.trim(),
      });
      setAvisoAprobacion(
        result.correo_enviado
          ? texts.approval.mailOk
          : texts.approval.mailMissing,
      );
      await queryClient.invalidateQueries({ queryKey: ["tickets"] });
    } catch (caught) {
      setFormError(
        caught instanceof ApiError ? caught.message : texts.errors.generic,
      );
    } finally {
      setPending(null);
    }
  }

  async function confirmAprobacion() {
    setPending("aprobar");
    setFormError("");
    try {
      await approveTicket(ticketId);
      await queryClient.invalidateQueries({ queryKey: ["tickets"] });
    } catch (caught) {
      setFormError(
        caught instanceof ApiError ? caught.message : texts.errors.generic,
      );
    } finally {
      setPending(null);
    }
  }

  async function saveAsignacion(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const next = selectedAsignado === "" ? null : Number(selectedAsignado);
    if (next === current.asignado_a) {
      return;
    }
    await run("asignacion", async () => {
      await updateAsignacion(ticketId, next);
    });
  }

  async function sendImages(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const imagen = imageError(imagenesTicket, MAX_TICKET_IMAGES);
    setErrors(imagen ? { imagenes: imagen } : {});
    if (imagen || imagenesTicket.length === 0) {
      return;
    }
    await run("imagen", async () => {
      await uploadAttachments(ticketId, imagenesTicket);
      setImagenesTicket([]);
    });
  }

  async function sendComment(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const nextErrors = validateComment(mensaje);
    const imagen = imageError(imagenesComentario, MAX_COMMENT_IMAGES);
    if (imagen) {
      nextErrors.imagenesComentario = imagen;
    }
    setErrors(nextErrors);
    if (Object.keys(nextErrors).length > 0) {
      return;
    }
    await run("comentario", async () => {
      const comment = await createComment(ticketId, { mensaje: mensaje.trim() });
      if (imagenesComentario.length > 0) {
        await uploadAttachments(ticketId, imagenesComentario, comment.id);
      }
      setMensaje("");
      setImagenesComentario([]);
    });
  }

  async function run(
    kind: "estado" | "asignacion" | "comentario" | "imagen",
    action: () => Promise<void>,
  ) {
    setPending(kind);
    setFormError("");
    try {
      await action();
      await queryClient.invalidateQueries({ queryKey: ["tickets"] });
      await queryClient.invalidateQueries({ queryKey: ["comments", ticketId] });
      await queryClient.invalidateQueries({
        queryKey: ["attachments", ticketId],
      });
    } catch (caught) {
      setFormError(
        caught instanceof ApiError ? caught.message : texts.errors.generic,
      );
    } finally {
      setPending(null);
    }
  }

  return (
    <div className="grid gap-4 xl:grid-cols-[minmax(0,1fr)_340px]">
      <article className="panel p-5 md:p-6">
        <Link
          to="/tickets"
          className="text-sm text-cyan-100 underline-offset-4 hover:underline"
        >
          {texts.tickets.back}
        </Link>
        <p className="mt-3 text-sm text-cyan-100/70">#{current.id}</p>
        <h2 className="mt-1 text-3xl font-semibold">{current.titulo}</h2>
        <div className="mt-3 flex flex-wrap gap-2">
          <EstadoBadge estado={current.estado} />
          <PrioridadBadge prioridad={current.prioridad} />
        </div>
        <dl className="mt-5 grid gap-3 text-sm sm:grid-cols-2">
          <div>
            <dt className="text-cyan-100/70">{texts.tickets.requester}</dt>
            <dd>{current.creador_nombre}</dd>
          </div>
          <div>
            <dt className="text-cyan-100/70">{texts.tickets.assignee}</dt>
            <dd>{current.asignado_nombre ?? texts.tickets.unassigned}</dd>
          </div>
          <div>
            <dt className="text-cyan-100/70">{texts.tickets.category}</dt>
            <dd>{current.categoria}</dd>
          </div>
          <div>
            <dt className="text-cyan-100/70">{texts.tickets.updated}</dt>
            <dd>{tiempoRelativo(current.updated_at)}</dd>
          </div>
        </dl>
        <h3 className="mt-6 text-lg font-semibold">
          {texts.tickets.description}
        </h3>
        <p className="mt-2 whitespace-pre-wrap leading-7 text-cyan-50/90">
          {current.descripcion}
        </p>
        <h3 className="mt-6 text-lg font-semibold">
          {texts.attachments.heading}
        </h3>
        <AttachmentGallery
          ticketId={ticketId}
          items={(attachments.data?.items ?? []).filter(
            (item) => item.comment_id === null,
          )}
        />
        {attachments.data?.items.every((item) => item.comment_id !== null) ? (
          <p className="mt-2 text-sm text-cyan-50/75">
            {texts.attachments.empty}
          </p>
        ) : null}
        <form
          className="mt-4 flex flex-col gap-3"
          onSubmit={(event) => void sendImages(event)}
        >
          <ImagePicker
            id="imagenes-ticket"
            files={imagenesTicket}
            error={errors.imagenes}
            onChange={setImagenesTicket}
          />
          <Button
            type="submit"
            variant="ghost"
            disabled={pending !== null || imagenesTicket.length === 0}
          >
            {pending === "imagen" ? texts.detail.pending : texts.attachments.add}
          </Button>
        </form>
      </article>
      <div className="flex flex-col gap-4">
        {tecnico ? (
          <section className="panel p-5">
            <form
              className="flex flex-col gap-3"
              onSubmit={(event) => void saveEstado(event)}
            >
              <Field id="estado" label={texts.detail.status}>
                <SelectInput
                  id="estado"
                  value={selectedEstado}
                  onChange={(event) =>
                    setEstado(event.target.value as EstadoTicket)
                  }
                >
                  {opcionesEstado.map((item) => (
                    <option key={item} value={item}>
                      {texts.estado[item]}
                    </option>
                  ))}
                </SelectInput>
              </Field>
              <Button type="submit" disabled={pending !== null}>
                {texts.detail.saveStatus}
              </Button>
            </form>
            <form
              className="mt-5 flex flex-col gap-3"
              onSubmit={(event) => void saveAsignacion(event)}
            >
              <Field id="asignado" label={texts.detail.assign}>
                <SelectInput
                  id="asignado"
                  value={selectedAsignado}
                  onChange={(event) => setAsignado(event.target.value)}
                >
                  <option value="">{texts.detail.nobody}</option>
                  {tecnicos.map((user) => (
                    <option key={user.id} value={user.id}>
                      {user.nombre}
                    </option>
                  ))}
                </SelectInput>
              </Field>
              <Button type="submit" variant="ghost" disabled={pending !== null}>
                {texts.detail.saveAssign}
              </Button>
            </form>
            {current.estado === "abierto" ? (
              <form
                className="mt-5 flex flex-col gap-3 border-t border-white/10 pt-5"
                onSubmit={(event) => void sendAprobacion(event)}
              >
                <h3 className="text-lg font-semibold">
                  {texts.approval.heading}
                </h3>
                <Field
                  id="aprobador"
                  label={texts.approval.recipient}
                  error={errors.aprobador}
                >
                  <SelectInput
                    id="aprobador"
                    searchable
                    placeholder={texts.approval.search}
                    emptyText={texts.approval.noMatch}
                    value={aprobadorId}
                    error={errors.aprobador}
                    onChange={(event) => setAprobadorId(event.target.value)}
                  >
                    <option value="">{texts.approval.pick}</option>
                    {personas.map((user) => (
                      <option key={user.id} value={user.id}>
                        {`${user.nombre} · ${user.email}`}
                      </option>
                    ))}
                  </SelectInput>
                </Field>
                <Field id="titulo-aprobacion" label={texts.approval.subject}>
                  <TextInput
                    id="titulo-aprobacion"
                    value={tituloAprobacion}
                    maxLength={200}
                    onChange={(event) =>
                      setTituloAprobacion(event.target.value)
                    }
                  />
                </Field>
                <Field id="texto-aprobacion" label={texts.approval.message}>
                  <TextArea
                    id="texto-aprobacion"
                    value={textoAprobacion}
                    maxLength={4000}
                    onChange={(event) => setTextoAprobacion(event.target.value)}
                  />
                </Field>
                {avisoAprobacion ? (
                  <p className="text-sm text-cyan-50/80">{avisoAprobacion}</p>
                ) : null}
                <Button type="submit" disabled={pending !== null}>
                  {pending === "aprobacion"
                    ? texts.approval.pending
                    : texts.approval.send}
                </Button>
              </form>
            ) : null}
          </section>
        ) : null}
        {current.aprobacion_titulo ? (
          <section className="panel p-5">
            <h3 className="text-lg font-semibold">{texts.approval.heading}</h3>
            <p className="mt-2 text-sm text-cyan-50/80">
              {texts.approval.asked} {current.aprobador_nombre}
            </p>
            <p className="mt-3 font-medium">{current.aprobacion_titulo}</p>
            <p className="mt-2 whitespace-pre-wrap text-sm leading-6 text-cyan-50/90">
              {current.aprobacion_descripcion}
            </p>
            {puedeAprobar ? (
              <Button
                className="mt-4"
                disabled={pending !== null}
                onClick={() => void confirmAprobacion()}
              >
                {pending === "aprobar"
                  ? texts.approval.approving
                  : texts.approval.approve}
              </Button>
            ) : null}
          </section>
        ) : null}
        <section className="panel p-5">
          <h3 className="text-lg font-semibold">{texts.detail.comments}</h3>
          <ul className="mt-4 flex flex-col gap-3">
            {(comments.data?.items ?? []).map((comment) => (
              <li
                key={comment.id}
                className="rounded-3xl bg-white/10 px-4 py-3"
              >
                <p className="text-sm font-medium">{comment.autor_nombre}</p>
                <p className="mt-1 whitespace-pre-wrap text-sm leading-6">
                  {comment.mensaje}
                </p>
                <AttachmentGallery
                  ticketId={ticketId}
                  items={(attachments.data?.items ?? []).filter(
                    (item) => item.comment_id === comment.id,
                  )}
                />
                <p className="mt-2 text-xs text-cyan-50/70">
                  {tiempoRelativo(comment.created_at)}
                </p>
              </li>
            ))}
          </ul>
          {comments.data?.items.length === 0 ? (
            <p className="mt-3 text-sm text-cyan-50/75">
              {texts.detail.emptyComments}
            </p>
          ) : null}
          <form
            className="mt-4 flex flex-col gap-3"
            onSubmit={(event) => void sendComment(event)}
          >
            <Field
              id="mensaje"
              label={texts.detail.message}
              error={errors.mensaje}
            >
              <TextArea
                id="mensaje"
                value={mensaje}
                maxLength={4000}
                error={errors.mensaje}
                onChange={(event) => setMensaje(event.target.value)}
              />
            </Field>
            <ImagePicker
              id="imagenes-comentario"
              files={imagenesComentario}
              error={errors.imagenesComentario}
              onChange={setImagenesComentario}
            />
            {formError ? (
              <p role="alert" className="text-sm text-rose-200">
                {formError}
              </p>
            ) : null}
            <Button type="submit" disabled={pending !== null}>
              {pending === "comentario"
                ? texts.detail.pending
                : texts.detail.send}
            </Button>
          </form>
        </section>
      </div>
    </div>
  );
}

function isEstado(value: string): value is EstadoTicket {
  return Object.prototype.hasOwnProperty.call(siguientes, value);
}
