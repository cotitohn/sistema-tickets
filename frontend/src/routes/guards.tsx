import { Navigate, Outlet } from "react-router";

import { Backdrop } from "../components/Backdrop";
import { BrandMark } from "../components/BrandMark";
import { texts } from "../content/texts";
import { useSession } from "../features/auth/useSession";

function Splash({ message = texts.splash.loading }: { message?: string }) {
  return (
    <>
      <Backdrop />
      <main className="grid min-h-screen place-items-center p-6">
        <section className="panel px-8 py-7 text-center">
          <BrandMark large />
          <p className="mt-4 text-cyan-50/80" role="status">
            {message}
          </p>
        </section>
      </main>
    </>
  );
}

export function RequireUser() {
  const session = useSession();
  if (session.isLoading) {
    return <Splash />;
  }
  if (session.isError) {
    return <Splash message={texts.errors.session} />;
  }
  if (!session.data) {
    return <Navigate to="/ingresar" replace />;
  }
  return <Outlet />;
}

export function RequireReady() {
  const session = useSession();
  if (session.isLoading) {
    return <Splash />;
  }
  if (session.isError) {
    return <Splash message={texts.errors.session} />;
  }
  if (!session.data) {
    return <Navigate to="/ingresar" replace />;
  }
  if (session.data.debe_cambiar_password) {
    return <Navigate to="/contrasena" replace />;
  }
  return <Outlet />;
}

export function RequireTecnico() {
  const session = useSession();
  if (session.data?.rol !== "tecnico") {
    return <Navigate to="/" replace />;
  }
  return <Outlet />;
}
