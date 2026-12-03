import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import App from "./App";
import type { Role } from "./types";

let roles: Role[] = [];
vi.mock("./auth/AuthContext", () => ({
  useAuth: () => ({
    user: { id: 1, username: "tester", roles },
    loading: false,
    logout: vi.fn(),
    hasRole: (...r: Role[]) => r.some((x) => roles.includes(x)),
  }),
}));
// Stand-in pages: these tests are about which page is allowed, not page content.
vi.mock("./pages/Customers", () => ({ default: () => <div>customers page</div> }));
vi.mock("./pages/Users", () => ({ default: () => <div>users page</div> }));
vi.mock("./pages/OrderBuilder", () => ({ default: () => <div>order builder page</div> }));

function visit(path: string, r: Role[]) {
  roles = r;
  render(<MemoryRouter initialEntries={[path]}><App /></MemoryRouter>);
}

describe("route guards", () => {
  it.each([
    ["/customers", "customers page"],
    ["/users", "users page"],
    ["/orders/new", "order builder page"],
    ["/orders/1/edit", "order builder page"],
  ])("Inventory Manager typing %s gets No access", (path, page) => {
    visit(path, ["Inventory Manager"]);
    expect(screen.getByText("No access")).toBeInTheDocument();
    expect(screen.queryByText(page)).not.toBeInTheDocument();
  });

  it("Sales User can open Customers", () => {
    visit("/customers", ["Sales User"]);
    expect(screen.getByText("customers page")).toBeInTheDocument();
  });

  it("Sales User typing /users gets No access", () => {
    visit("/users", ["Sales User"]);
    expect(screen.getByText("No access")).toBeInTheDocument();
  });

  it("Admin can open Users", () => {
    visit("/users", ["Admin"]);
    expect(screen.getByText("users page")).toBeInTheDocument();
  });
});

describe("unknown URLs", () => {
  it("show Page not found instead of redirecting", () => {
    visit("/does-not-exist", ["Sales User"]);
    expect(screen.getByText("Page not found")).toBeInTheDocument();
  });
});
