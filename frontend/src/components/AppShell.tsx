import { useQueryClient } from "@tanstack/react-query";
import { useState, type FormEvent } from "react";
import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router";

import { logout } from "../api/auth";
import { texts } from "../content/texts";
import { useSession } from "../features/auth/useSession";
import { Backdrop } from "./Backdrop";
import { initials } from "./Badges";
import { BrandMark } from "./BrandMark";
import { Button } from "./Button";
import { HealthStatus } from "./HealthStatus";

function sectionName(pathname: string, rol: "tecnico" | "cliente"): string {
  if (pathname === "/tickets/nuevo") {
    return texts.create.title;
  }
  if (/^\/tickets\/\d+$/.test(pathname)) {
    return texts.tickets.detail;
  }
  if (pathname === "/tickets") {
    return rol === "tecnico" ? texts.nav.tickets : texts.nav.mine;
  }
  if (pathname === "/asignados") {
    return texts.nav.assigned;
  }
  if (pathname === "/sin-asignar") {
    return texts.nav.unassigned;
  }
  if (pathname === "/usuarios") {
    return texts.nav.users;
  }
  return texts.nav.home;
}

export function AppShell() {
  const session = useSession();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [open, setOpen] = useState(false);
  const [search, setSearch] = useState("");
  const { pathname } = useLocation();
  const user = session.data;
  if (!user) {
    return null;
  }

  const links =
    user.rol === "tecnico"
      ? [
          { to: "/", label: texts.nav.home, end: true },
          { to: "/tickets", label: texts.nav.tickets, end: true },
          { to: "/asignados", label: texts.nav.assigned, end: false },
          { to: "/sin-asignar", label: texts.nav.unassigned, end: false },
          { to: "/usuarios", label: texts.nav.users, end: false },
        ]
      : [
          { to: "/", label: texts.nav.home, end: true },
          { to: "/tickets", label: texts.nav.mine, end: true },
        ];

  async function onLogout() {
    await logout();
    queryClient.setQueryData(["session"], null);
    await navigate("/ingresar");
  }

  function onSearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const value = search.trim();
    setOpen(false);
    void navigate(
      value ? `/tickets?q=${encodeURIComponent(value)}` : "/tickets",
    );
  }

  return (
    <>
      <Backdrop />
      <div className="mx-auto flex min-h-screen max-w-[1500px] gap-4 p-3 md:p-5">
        <aside
          className={`panel shrink-0 flex-col p-4 ${
            open ? "flex w-full md:w-72" : "hidden md:flex md:w-72"
          }`}
        >
          <div className="mb-3 flex justify-end md:hidden">
            <Button variant="ghost" onClick={() => setOpen(false)}>
              {texts.nav.closeMenu}
            </Button>
          </div>
          <BrandMark />
          <div className="mt-6 flex items-center gap-3 rounded-3xl bg-white/10 px-3 py-3">
            <span className="grid h-11 w-11 place-items-center rounded-full bg-sky-400/30 text-sm font-semibold">
              {initials(user.nombre)}
            </span>
            <span>
              <span className="block font-medium">{user.nombre}</span>
              <span className="text-sm text-cyan-100/80">
                {texts.roles[user.rol]}
              </span>
            </span>
          </div>
          <nav
            className="mt-6 flex flex-1 flex-col gap-1"
            aria-label={texts.brand.area}
          >
            {links.map((link) => (
              <NavLink
                key={link.to}
                to={link.to}
                end={link.end}
                onClick={() => setOpen(false)}
                className={({ isActive }) =>
                  `rounded-2xl px-4 py-3 text-sm ${
                    isActive
                      ? "clay-button"
                      : "text-cyan-50/85 hover:bg-white/10"
                  }`
                }
              >
                {link.label}
              </NavLink>
            ))}
          </nav>
          <div className="mt-4 px-2">
            <HealthStatus compact />
          </div>
          <Button
            variant="ghost"
            className="mt-4 w-full"
            onClick={() => void onLogout()}
          >
            {texts.nav.logout}
          </Button>
        </aside>
        <div
          className={`${open ? "hidden md:flex" : "flex"} min-w-0 flex-1 flex-col gap-4`}
        >
          <header className="panel flex flex-wrap items-center gap-3 px-4 py-3 md:px-5">
            <Button
              variant="ghost"
              className="md:hidden"
              aria-expanded={open}
              onClick={() => setOpen((value) => !value)}
            >
              {open ? texts.nav.closeMenu : texts.nav.menu}
            </Button>
            <div className="min-w-0 flex-1">
              <p className="text-xs uppercase tracking-[0.16em] text-cyan-100/70">
                {texts.brand.area} / {sectionName(pathname, user.rol)}
              </p>
              <h1 className="truncate text-2xl font-semibold">
                {texts.dashboard.title}
              </h1>
            </div>
            <form
              onSubmit={onSearch}
              className="flex min-w-[220px] flex-1 gap-2"
              role="search"
            >
              <label className="sr-only" htmlFor="buscar">
                {texts.shell.search}
              </label>
              <input
                id="buscar"
                value={search}
                onChange={(event) => setSearch(event.target.value)}
                placeholder={texts.shell.search}
                className="field px-4 py-2"
              />
              <Button type="submit" variant="ghost">
                {texts.shell.searchAction}
              </Button>
            </form>
            <Link
              to="/tickets/nuevo"
              className="clay-button px-5 py-2.5 font-semibold"
            >
              {texts.shell.newTicket}
            </Link>
          </header>
          <Outlet />
        </div>
      </div>
    </>
  );
}
