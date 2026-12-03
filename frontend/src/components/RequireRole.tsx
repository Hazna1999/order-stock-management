import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import type { Role } from "../types";

// Route guard: renders the page only for the given roles. Hiding a menu link is
// not enough, because anyone can type the URL. The backend still enforces every
// permission; this keeps the UI from showing pages a role cannot use.
export default function RequireRole({ roles, children }: { roles: Role[]; children: ReactNode }) {
  const { hasRole } = useAuth();
  if (hasRole(...roles)) return <>{children}</>;
  return (
    <div className="mx-auto mt-16 max-w-md rounded bg-white p-6 text-center shadow">
      <h1 className="text-lg font-semibold">No access</h1>
      <p className="mt-2 text-sm text-gray-600">Your role does not have permission to open this page.</p>
      <Link to="/products" className="mt-4 inline-block text-sm text-blue-600">Go to Products</Link>
    </div>
  );
}
