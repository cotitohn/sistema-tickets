import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";
import { RouterProvider, createMemoryRouter } from "react-router";

import { texts } from "../content/texts";
import "../test/setup";
import { LoginPage } from "./LoginPage";

afterEach(() => {
  vi.unstubAllGlobals();
});

test("muestra el ingreso y el estado del servidor", async () => {
  const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
    const url = String(input);
    if (url.includes("/auth/me")) {
      return {
        ok: false,
        status: 401,
        json: async () => ({ detail: "No autenticado" }),
      };
    }
    return {
      ok: true,
      status: 200,
      json: async () => ({ status: "ok" }),
    };
  });
  vi.stubGlobal("fetch", fetchMock as unknown as typeof fetch);

  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  const router = createMemoryRouter(
    [{ path: "/ingresar", element: <LoginPage /> }],
    {
      initialEntries: ["/ingresar"],
    },
  );

  render(
    <QueryClientProvider client={queryClient}>
      <RouterProvider router={router} />
    </QueryClientProvider>,
  );

  expect(
    await screen.findByRole("heading", { name: texts.login.title }),
  ).toBeInTheDocument();
  expect(screen.getByLabelText(texts.login.email)).toBeInTheDocument();
  expect(screen.getByLabelText(texts.login.password)).toBeInTheDocument();
  expect(await screen.findByText(texts.health.ok)).toBeInTheDocument();
});
