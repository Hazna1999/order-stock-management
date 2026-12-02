import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { AuthProvider, useAuth } from "./AuthContext";

vi.mock("../api/client", () => ({ api: { get: vi.fn(), post: vi.fn() } }));

function LogoutButton() {
  const { logout } = useAuth();
  return <button onClick={logout}>Logout</button>;
}

describe("AuthContext", () => {
  it("logout clears cached server data so the next user never sees it", () => {
    const qc = new QueryClient();
    qc.setQueryData(["orders", { page: 1 }], { count: 3, results: ["admin's orders"] });
    render(
      <QueryClientProvider client={qc}>
        <AuthProvider><LogoutButton /></AuthProvider>
      </QueryClientProvider>,
    );

    fireEvent.click(screen.getByRole("button", { name: "Logout" }));

    expect(qc.getQueryData(["orders", { page: 1 }])).toBeUndefined();
    expect(qc.getQueryCache().getAll()).toHaveLength(0);
  });
});
