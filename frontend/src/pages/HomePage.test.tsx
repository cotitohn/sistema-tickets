import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";

import { texts } from "../content/texts";
import "../test/setup";
import { HomePage } from "./HomePage";

afterEach(() => {
  vi.unstubAllGlobals();
});

test("muestra el título y el estado del servidor", async () => {
  const fetchMock = vi.fn(async () => ({
    ok: true,
    json: async () => ({ status: "ok" }),
  }));
  vi.stubGlobal("fetch", fetchMock as unknown as typeof fetch);

  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });

  render(
    <QueryClientProvider client={queryClient}>
      <HomePage />
    </QueryClientProvider>,
  );

  expect(
    screen.getByRole("heading", { name: texts.home.title }),
  ).toBeInTheDocument();
  expect(await screen.findByText(texts.health.ok)).toBeInTheDocument();
});
