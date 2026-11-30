import { useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { Navigate, useNavigate } from "react-router";

import { changePassword } from "../api/auth";
import { ApiError } from "../api/http";
import { fetchMe } from "../api/auth";
import { Backdrop } from "../components/Backdrop";
import { BrandMark } from "../components/BrandMark";
import { Button } from "../components/Button";
import { Field, TextInput } from "../components/Field";
import { texts } from "../content/texts";
import { useSession } from "../features/auth/useSession";
import { validatePasswordChange } from "../features/forms";

export function PasswordPage() {
  const session = useSession();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmation, setConfirmation] = useState("");
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [formError, setFormError] = useState("");
  const [pending, setPending] = useState(false);

  if (session.data && !session.data.debe_cambiar_password) {
    return <Navigate to="/" replace />;
  }

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const nextErrors = validatePasswordChange(
      currentPassword,
      newPassword,
      confirmation,
    );
    setErrors(nextErrors);
    setFormError("");
    if (Object.keys(nextErrors).length > 0) {
      return;
    }
    setPending(true);
    try {
      await changePassword(currentPassword, newPassword);
      queryClient.setQueryData(["session"], await fetchMe());
      await navigate("/");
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
    <>
      <Backdrop />
      <main className="grid min-h-screen place-items-center p-4">
        <section className="panel w-full max-w-md px-7 py-8">
          <BrandMark />
          <h1 className="mt-6 text-3xl font-semibold">
            {texts.password.title}
          </h1>
          <p className="mt-2 text-cyan-50/80">{texts.password.subtitle}</p>
          <form
            className="mt-6 flex flex-col gap-4"
            onSubmit={(event) => void onSubmit(event)}
          >
            <Field
              id="actual"
              label={texts.password.current}
              error={errors.current_password}
            >
              <TextInput
                id="actual"
                type="password"
                autoComplete="current-password"
                value={currentPassword}
                error={errors.current_password}
                onChange={(event) => setCurrentPassword(event.target.value)}
              />
            </Field>
            <Field
              id="nueva"
              label={texts.password.next}
              error={errors.new_password}
            >
              <TextInput
                id="nueva"
                type="password"
                autoComplete="new-password"
                value={newPassword}
                error={errors.new_password}
                onChange={(event) => setNewPassword(event.target.value)}
              />
            </Field>
            <Field
              id="confirma"
              label={texts.password.confirm}
              error={errors.confirmacion}
            >
              <TextInput
                id="confirma"
                type="password"
                autoComplete="new-password"
                value={confirmation}
                error={errors.confirmacion}
                onChange={(event) => setConfirmation(event.target.value)}
              />
            </Field>
            {formError ? (
              <p role="alert" className="text-sm text-rose-200">
                {formError}
              </p>
            ) : null}
            <Button type="submit" disabled={pending}>
              {pending ? texts.password.pending : texts.password.submit}
            </Button>
          </form>
        </section>
      </main>
    </>
  );
}
