"""Duplicates that slip past the serializer check (two requests at the same
instant) are stopped by the database constraint and must come back as a clean
409, never a 500."""
from catalog.serializers import ProductSerializer
from customers.serializers import CustomerSerializer


def test_duplicate_sku_race_returns_409(admin_client, product, monkeypatch):
    # Pretend the serializer check ran before the other request committed.
    monkeypatch.setattr(ProductSerializer, "validate_sku", lambda self, value: value.strip())
    response = admin_client.post(
        "/api/v1/products/",
        {"name": "Copy", "sku": "w-1", "unit_price": "1.00"}, format="json",
    )
    assert response.status_code == 409
    assert response.data == {
        "code": "duplicate_sku",
        "message": "A product with this SKU already exists.",
        "details": [{"field": "sku"}],
    }


def test_duplicate_email_race_returns_409(sales_client, customer, monkeypatch):
    monkeypatch.setattr(CustomerSerializer, "validate_email", lambda self, value: value.strip())
    response = sales_client.post(
        "/api/v1/customers/", {"name": "Copy", "email": "A@ACME.com"}, format="json",
    )
    assert response.status_code == 409
    assert response.data["code"] == "duplicate_email"
    assert response.data["details"] == [{"field": "email"}]
