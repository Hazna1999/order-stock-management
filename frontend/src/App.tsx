import { Navigate, Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import RequireRole from "./components/RequireRole";
import Login from "./pages/Login";
import Products from "./pages/Products";
import Customers from "./pages/Customers";
import Orders from "./pages/Orders";
import OrderBuilder from "./pages/OrderBuilder";
import OrderDetail from "./pages/OrderDetail";
import Users from "./pages/Users";
import NotFound from "./pages/NotFound";
import type { Role } from "./types";

const SALES_ROLES: Role[] = ["Admin", "Sales User"];

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route element={<Layout />}>
        <Route path="/products" element={<Products />} />
        <Route path="/customers" element={<RequireRole roles={SALES_ROLES}><Customers /></RequireRole>} />
        <Route path="/orders" element={<Orders />} />
        <Route path="/orders/new" element={<RequireRole roles={SALES_ROLES}><OrderBuilder /></RequireRole>} />
        <Route path="/orders/:id" element={<OrderDetail />} />
        <Route path="/orders/:id/edit" element={<RequireRole roles={SALES_ROLES}><OrderBuilder /></RequireRole>} />
        <Route path="/users" element={<RequireRole roles={["Admin"]}><Users /></RequireRole>} />
        <Route path="*" element={<NotFound />} />
      </Route>
      <Route path="/" element={<Navigate to="/products" replace />} />
    </Routes>
  );
}
