import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import Products from "./Products";
import type { Role } from "../types";

let roles: Role[] = [];
vi.mock("../auth/AuthContext", () => ({
  useAuth: () => ({ hasRole: (...r: Role[]) => r.some((x) => roles.includes(x)) }),
}));
vi.mock("../api/client", () => ({
  api: {
    get: vi.fn((url: string) =>
      Promise.resolve({ data: url.includes("categories") ? [] : { count: 0, next: null, previous: null, results: [] } })),
    post: vi.fn(),
  },
}));

function renderProducts(r: Role[]) {
  roles = r;
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  render(
    <QueryClientProvider client={qc}>
      <MemoryRouter><Products /></MemoryRouter>
    </QueryClientProvider>,
  );
}

const activeFilter = () => screen.queryByRole("option", { name: "Inactive" });

describe("Products active/inactive filter", () => {
  it.each<[Role]>([["Admin"], ["Inventory Manager"]])("is shown to %s (sees inactive products)", (role) => {
    renderProducts([role]);
    expect(activeFilter()).toBeInTheDocument();
  });

  it("is hidden from Sales User (only ever sees active products)", () => {
    renderProducts(["Sales User"]);
    expect(activeFilter()).not.toBeInTheDocument();
  });
});
