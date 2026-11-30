from django.db import IntegrityError
from rest_framework import status
from rest_framework.exceptions import APIException, ValidationError
from rest_framework.response import Response
from rest_framework.views import exception_handler, set_rollback


class BusinessError(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_code = "business_error"
    default_detail = "Business rule violated."

    def __init__(self, code=None, message=None, details=None):
        self.code = code or self.default_code
        self.message = message or self.default_detail
        self.details = details or []
        super().__init__(detail=self.message, code=self.code)


class InsufficientStock(BusinessError):
    def __init__(self, shortages):
        super().__init__(
            code="insufficient_stock",
            message="Not enough stock to confirm the order.",
            details=shortages,
        )


class InvalidTransition(BusinessError):
    def __init__(self, current, target):
        super().__init__(
            code="invalid_status_transition",
            message=f"Cannot change order status from {current} to {target}.",
            details=[{"from": str(current), "to": str(target)}],
        )


class OrderNotEditable(BusinessError):
    def __init__(self):
        super().__init__(
            code="order_not_editable",
            message="Only DRAFT orders can be modified.",
        )


# Unique constraints that the serializers also check. If two requests pass the
# serializer check at the same instant, the database still rejects the second
# insert; we turn that into a clear 409 instead of a 500.
UNIQUE_CONSTRAINT_ERRORS = {
    "uniq_product_sku_ci": ("duplicate_sku", "sku", "A product with this SKU already exists."),
    "uniq_customer_email_ci": ("duplicate_email", "email", "A customer with this email already exists."),
}


def _integrity_error_response(exc):
    constraint = getattr(getattr(exc.__cause__, "diag", None), "constraint_name", None) or ""
    if constraint not in UNIQUE_CONSTRAINT_ERRORS:
        constraint = next((name for name in UNIQUE_CONSTRAINT_ERRORS if name in str(exc)), "")
    code, field, message = UNIQUE_CONSTRAINT_ERRORS.get(
        constraint, ("conflict", None, "The request conflicts with existing data.")
    )
    set_rollback()
    return Response(
        {"code": code, "message": message, "details": [{"field": field}] if field else []},
        status=status.HTTP_409_CONFLICT,
    )


def custom_exception_handler(exc, context):
    if isinstance(exc, IntegrityError):
        return _integrity_error_response(exc)

    response = exception_handler(exc, context)
    if response is None:
        return None

    if isinstance(exc, BusinessError):
        body = {"code": exc.code, "message": exc.message, "details": exc.details}
    elif isinstance(exc, ValidationError):
        body = {
            "code": "validation_error",
            "message": "Invalid input.",
            "details": response.data,
        }
    else:
        message = response.data.get("detail", "Request failed.") if isinstance(response.data, dict) else "Request failed."
        body = {
            "code": getattr(exc, "default_code", "error"),
            "message": str(message),
            "details": [],
        }
    response.data = body
    return response