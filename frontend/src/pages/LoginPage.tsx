import { useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { Navigate, useNavigate } from "react-router";

import { ApiError } from "../api/http";
import { login } from "../api/auth";
import { Backdrop } from "../components/Backdrop";
import { BrandMark } from "../components/BrandMark";
import { Button } from "../components/Button";
import { Field, TextInput } from "../components/Field";
import { HealthStatus } from "../components/HealthStatus";
import { texts } from "../content/texts";
import { useSession } from "../features/auth/useSession";

export function LoginPage() {
  const session = useSession();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [pending, setPending] = useState(false);

  if (session.isLoading) {
    return (
      <>
        <Backdrop />
        <main className="grid min-h-screen place-items-center">
          <p role="status">{texts.splash.loading}</p>
        </main>
      </>
    );
  }
  if (session.data?.debe_cambiar_password) {
    return <Navigate to="/contrasena" replace />;
  }
  if (session.data) {
    return <Navigate to="/" replace />;
  }

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setPending(true);
    try {
      const user = await login(email, password);
      queryClient.setQueryData(["session"], user);
      await navigate(user.debe_cambiar_password ? "/contrasena" : "/");
    } catch (caught) {
      setError(
        caught instanceof ApiError ? caught.message : texts.errors.generic,
      );
    } finally {
      setPending(false);
    }
  }

  return (
    <>
      <Backdrop />
      <main className="grid min-h-screen place-items-center p-4">
        <section className="panel w-full max-w-md px-7 py-8">
          <BrandMark large />
          <h1 className="mt-6 text-3xl font-semibold">{texts.login.title}</h1>
          <p className="mt-2 text-cyan-50/80">{texts.login.subtitle}</p>
          <form
            className="mt-6 flex flex-col gap-4"
            onSubmit={(event) => void onSubmit(event)}
          >
            <Field id="email" label={texts.login.email}>
              <TextInput
                id="email"
                type="email"
                autoComplete="username"
                required
                value={email}
                onChange={(event) => setEmail(event.target.value)}
              />
            </Field>
            <Field id="password" label={texts.login.password}>
              <TextInput
                id="password"
                type="password"
                autoComplete="current-password"
                required
                value={password}
                onChange={(event) => setPassword(event.target.value)}
              />
            </Field>
            {error ? (
              <p role="alert" className="text-sm text-rose-200">
                {error}
              </p>
            ) : null}
            <Button type="submit" disabled={pending}>
              {pending ? texts.login.pending : texts.login.submit}
            </Button>
          </form>
          <div className="mt-5">
            <HealthStatus />
          </div>
        </section>
      </main>
    </>
  );
}
