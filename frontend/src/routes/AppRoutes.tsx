import { Navigate, createBrowserRouter } from "react-router";

import { AppShell } from "../components/AppShell";
import { DashboardPage } from "../pages/DashboardPage";
import { LoginPage } from "../pages/LoginPage";
import { PasswordPage } from "../pages/PasswordPage";
import { TicketCreatePage } from "../pages/TicketCreatePage";
import { TicketDetailPage } from "../pages/TicketDetailPage";
import { TicketsPage } from "../pages/TicketsPage";
import { UsersPage } from "../pages/UsersPage";
import { RequireReady, RequireTecnico, RequireUser } from "./guards";

export const router = createBrowserRouter([
  { path: "/ingresar", element: <LoginPage /> },
  {
    element: <RequireUser />,
    children: [{ path: "/contrasena", element: <PasswordPage /> }],
  },
  {
    element: <RequireReady />,
    children: [
      {
        element: <AppShell />,
        children: [
          { path: "/", element: <DashboardPage /> },
          { path: "/tickets", element: <TicketsPage vista="todos" /> },
          { path: "/tickets/nuevo", element: <TicketCreatePage /> },
          { path: "/tickets/:ticketId", element: <TicketDetailPage /> },
          {
            element: <RequireTecnico />,
            children: [
              {
                path: "/asignados",
                element: <TicketsPage vista="asignados" />,
              },
              {
                path: "/sin-asignar",
                element: <TicketsPage vista="sin-asignar" />,
              },
              { path: "/usuarios", element: <UsersPage /> },
            ],
          },
        ],
      },
    ],
  },
  { path: "*", element: <Navigate to="/" replace /> },
]);
