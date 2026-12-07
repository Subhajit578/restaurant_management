from decimal import Decimal, ROUND_HALF_UP

from app.errors import InvalidRequestError

CENT = Decimal("0.01")


def money(x):
    return Decimal(str(x)).quantize(CENT, rounding=ROUND_HALF_UP)


def calculate_total(lines, tax_percent, discount_percent=0):
    """Discount first, then tax on the discounted amount."""
    tax_percent = Decimal(str(tax_percent))
    discount_percent = Decimal(str(discount_percent))
    if not 0 <= tax_percent <= 100:
        raise InvalidRequestError("tax_percent must be between 0 and 100")
    if not 0 <= discount_percent <= 100:
        raise InvalidRequestError("discount_percent must be between 0 and 100")

    subtotal = Decimal("0")
    for line in lines:
        if line["price"] is None or line["price"] < 0:
            raise InvalidRequestError(f"invalid price for {line['item']}")
        if line["quantity"] < 1:
            raise InvalidRequestError(f"invalid quantity for {line['item']}")
        subtotal += Decimal(str(line["price"])) * line["quantity"]

    subtotal = money(subtotal)
    discount = money(subtotal * discount_percent / 100)
    taxable = subtotal - discount
    tax = money(taxable * tax_percent / 100)
    return {
        "subtotal": float(subtotal),
        "discount": float(discount),
        "tax": float(tax),
        "total": float(taxable + tax),
    }