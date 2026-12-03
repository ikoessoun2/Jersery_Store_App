"""Record simulated payment results without contacting an external provider."""

from .models import Payment


class MockPaymentService:
    """Provide a local payment boundary for the checkout coordinator."""

    @staticmethod
    def record(*, order_reference, amount, currency, outcome):
        """Persist the simulated result. Checkout locks the order before calling."""
        if outcome not in Payment.Outcome.values:
            raise ValueError("Unsupported mock payment outcome.")
        return Payment.objects.create(
            order_reference=order_reference, amount=amount, currency=currency, outcome=outcome,
        )
