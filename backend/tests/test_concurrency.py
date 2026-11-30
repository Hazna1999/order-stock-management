import threading
import time

import pytest
from django.contrib.auth.models import User
from django.db import connection, transaction

from catalog.models import Product
from common.exceptions import InsufficientStock, OrderNotEditable
from customers.models import Customer
from orders import services
from orders.models import Order, OrderItem, OrderStatus
from orders.serializers import OrderSerializer


@pytest.mark.django_db(transaction=True)
def test_two_parallel_confirms_compete_for_last_units():
    user = User.objects.create_user("racer", password="x")
    customer = Customer.objects.create(name="Acme", email="a@acme.com")
    product = Product.objects.create(name="Widget", sku="W-1", unit_price="10.00", stock_quantity=5)

    order_ids = []
    for _ in range(2):
        order = Order.objects.create(customer=customer, created_by=user)
        OrderItem.objects.create(order=order, product=product, quantity=4,
                                 unit_price=product.unit_price, line_total=40)
        order_ids.append(order.id)

    barrier = threading.Barrier(2)
    results = []

    def worker(order_id):
        try:
            barrier.wait()
            services.confirm_order(order_id, user)
            results.append("ok")
        except InsufficientStock:
            results.append("insufficient")
        except Exception as exc:
            results.append(f"error: {exc!r}")
        finally:
            connection.close()

    threads = [threading.Thread(target=worker, args=(oid,)) for oid in order_ids]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert sorted(results) == ["insufficient", "ok"]
    product.refresh_from_db()
    assert product.stock_quantity == 1
    assert Order.objects.filter(status=OrderStatus.CONFIRMED).count() == 1


@pytest.mark.django_db(transaction=True)
def test_same_order_confirmed_in_parallel_deducts_once():
    user = User.objects.create_user("racer", password="x")
    customer = Customer.objects.create(name="Acme", email="a@acme.com")
    product = Product.objects.create(name="Widget", sku="W-1", unit_price="10.00", stock_quantity=10)
    order = Order.objects.create(customer=customer, created_by=user)
    OrderItem.objects.create(order=order, product=product, quantity=4,
                             unit_price=product.unit_price, line_total=40)

    barrier = threading.Barrier(2)
    errors = []

    def worker():
        try:
            barrier.wait()
            services.confirm_order(order.id, user)
        except Exception as exc:
            errors.append(repr(exc))
        finally:
            connection.close()

    threads = [threading.Thread(target=worker) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert errors == []
    product.refresh_from_db()
    assert product.stock_quantity == 6  # deducted once, not twice


@pytest.mark.django_db(transaction=True)
def test_edit_waits_for_confirm_and_is_then_rejected():
    """An edit that started from a DRAFT snapshot must not change items after a
    concurrent confirm has deducted stock for the original items."""
    user = User.objects.create_user("racer", password="x")
    customer = Customer.objects.create(name="Acme", email="a@acme.com")
    widget = Product.objects.create(name="Widget", sku="W-1", unit_price="10.00", stock_quantity=10)
    gadget = Product.objects.create(name="Gadget", sku="G-1", unit_price="5.00", stock_quantity=10)
    order = Order.objects.create(customer=customer, created_by=user)
    OrderItem.objects.create(order=order, product=widget, quantity=4,
                             unit_price=widget.unit_price, line_total=40)

    stale = Order.objects.get(pk=order.pk)  # the editor read the order while it was DRAFT
    confirm_holds_lock = threading.Event()
    results = {}

    def confirmer():
        try:
            with transaction.atomic():
                services.confirm_order(order.id, user)
                confirm_holds_lock.set()
                time.sleep(0.5)  # keep the row lock while the editor tries to write
            results["confirm"] = "ok"
        except Exception as exc:
            results["confirm"] = repr(exc)
        finally:
            connection.close()

    def editor():
        try:
            confirm_holds_lock.wait(timeout=5)
            s = OrderSerializer(stale, data={"items": [{"product": gadget.id, "quantity": 2}]}, partial=True)
            s.is_valid(raise_exception=True)
            s.save()
            results["edit"] = "ok"
        except OrderNotEditable:
            results["edit"] = "not_editable"
        except Exception as exc:
            results["edit"] = repr(exc)
        finally:
            connection.close()

    threads = [threading.Thread(target=confirmer), threading.Thread(target=editor)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert results == {"confirm": "ok", "edit": "not_editable"}
    order.refresh_from_db()
    assert order.status == OrderStatus.CONFIRMED
    assert list(order.items.values_list("product_id", "quantity")) == [(widget.id, 4)]
    widget.refresh_from_db()
    assert widget.stock_quantity == 6