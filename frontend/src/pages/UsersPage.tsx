import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";

import { ApiError } from "../api/http";
import { createUser, fetchUsers, updateUser } from "../api/users";
import { Button } from "../components/Button";
import { Field, SelectInput, TextInput } from "../components/Field";
import { texts } from "../content/texts";
import { validateUser } from "../features/forms";
import type { Rol, UserCreate } from "../types/user";

const empty: UserCreate = {
  nombre: "",
  email: "",
  password: "",
  rol: "cliente",
};

export function UsersPage() {
  const queryClient = useQueryClient();
  const users = useQuery({
    queryKey: ["users", "list"],
    queryFn: () => fetchUsers(100, 0),
  });
  const [form, setForm] = useState<UserCreate>(empty);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [formError, setFormError] = useState("");
  const [pending, setPending] = useState(false);
  const items = users.data?.items ?? [];
  const activeTecnicos = items.filter(
    (user) => user.rol === "tecnico" && user.activo,
  ).length;

  async function onCreate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const nextErrors = validateUser(form);
    setErrors(nextErrors);
    setFormError("");
    if (Object.keys(nextErrors).length > 0) {
      return;
    }
    setPending(true);
    try {
      await createUser({
        ...form,
        nombre: form.nombre.trim(),
        email: form.email.trim(),
      });
      setForm(empty);
      await queryClient.invalidateQueries({ queryKey: ["users"] });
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

  async function toggle(userId: number, activo: boolean) {
    setFormError("");
    try {
      await updateUser(userId, { activo });
      await queryClient.invalidateQueries({ queryKey: ["users"] });
    } catch (caught) {
      setFormError(
        caught instanceof ApiError ? caught.message : texts.errors.generic,
      );
    }
  }

  return (
    <div className="grid gap-4 xl:grid-cols-[minmax(0,1fr)_360px]">
      <section className="panel p-5">
        <h2 className="text-2xl font-semibold">{texts.users.title}</h2>
        <p className="mt-2 text-sm text-cyan-50/80">{texts.users.subtitle}</p>
        {formError ? (
          <p role="alert" className="mt-3 text-sm text-rose-200">
            {formError}
          </p>
        ) : null}
        <div className="mt-4 overflow-x-auto">
          <table className="w-full min-w-[640px] text-left text-sm">
            <thead className="text-xs uppercase tracking-wide text-cyan-100/70">
              <tr>
                <th className="px-2 py-2 font-medium">{texts.users.name}</th>
                <th className="px-2 py-2 font-medium">{texts.users.email}</th>
                <th className="px-2 py-2 font-medium">{texts.users.role}</th>
                <th className="px-2 py-2 font-medium">{texts.users.status}</th>
                <th className="px-2 py-2 font-medium" />
              </tr>
            </thead>
            <tbody>
              {items.map((user) => {
                const locked =
                  user.rol === "tecnico" && user.activo && activeTecnicos <= 1;
                return (
                  <tr key={user.id} className="border-t border-white/10">
                    <td className="px-2 py-3">
                      {user.nombre}
                      {user.debe_cambiar_password ? (
                        <span className="mt-1 block text-xs text-amber-100">
                          {texts.users.mustChange}
                        </span>
                      ) : null}
                    </td>
                    <td className="px-2 py-3">{user.email}</td>
                    <td className="px-2 py-3">{texts.roles[user.rol]}</td>
                    <td className="px-2 py-3">
                      {user.activo ? texts.users.active : texts.users.inactive}
                    </td>
                    <td className="px-2 py-3 text-right">
                      <Button
                        variant="ghost"
                        disabled={locked}
                        title={locked ? texts.users.lastTecnico : undefined}
                        onClick={() => void toggle(user.id, !user.activo)}
                      >
                        {user.activo
                          ? texts.users.deactivate
                          : texts.users.activate}
                      </Button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
          {items.length === 0 ? (
            <p className="py-6 text-cyan-50/80">{texts.users.empty}</p>
          ) : null}
        </div>
      </section>
      <form
        className="panel flex flex-col gap-4 p-5"
        onSubmit={(event) => void onCreate(event)}
      >
        <h3 className="text-lg font-semibold">{texts.users.create}</h3>
        <Field id="nombre" label={texts.users.name} error={errors.nombre}>
          <TextInput
            id="nombre"
            value={form.nombre}
            maxLength={120}
            error={errors.nombre}
            onChange={(event) =>
              setForm({ ...form, nombre: event.target.value })
            }
          />
        </Field>
        <Field id="correo" label={texts.users.email} error={errors.email}>
          <TextInput
            id="correo"
            type="email"
            autoComplete="off"
            value={form.email}
            error={errors.email}
            onChange={(event) =>
              setForm({ ...form, email: event.target.value })
            }
          />
        </Field>
        <Field id="clave" label={texts.users.password} error={errors.password}>
          <TextInput
            id="clave"
            type="password"
            autoComplete="new-password"
            value={form.password}
            error={errors.password}
            onChange={(event) =>
              setForm({ ...form, password: event.target.value })
            }
          />
        </Field>
        <Field id="rol" label={texts.users.role}>
          <SelectInput
            id="rol"
            value={form.rol}
            onChange={(event) =>
              setForm({ ...form, rol: event.target.value as Rol })
            }
          >
            <option value="cliente">{texts.roles.cliente}</option>
            <option value="tecnico">{texts.roles.tecnico}</option>
          </SelectInput>
        </Field>
        <Button type="submit" disabled={pending}>
          {pending ? texts.users.pending : texts.users.create}
        </Button>
      </form>
    </div>
  );
}
