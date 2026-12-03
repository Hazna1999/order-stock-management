import { Link } from "react-router-dom";

export default function NotFound() {
  return (
    <div className="mx-auto mt-16 max-w-sm rounded bg-white p-6 text-center shadow">
      <h1 className="text-lg font-semibold">Page not found</h1>
      <p className="mt-2 text-sm text-gray-500">The page you are looking for does not exist.</p>
      <Link to="/products" className="mt-4 inline-block text-blue-600">Go to Products</Link>
    </div>
  );
}
