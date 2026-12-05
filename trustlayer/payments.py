"""Optional $1 TEST payment for a detailed report. Real Stripe keys are refused."""

import time

import stripe
from uagents_core.contrib.protocols.payment import Funds, RequestPayment

from . import config

PRICE_CENTS = 100


class PaymentError(Exception):
    """The message is safe to show the user."""


def _keys() -> tuple[str, str]:
    secret, public = config.get("STRIPE_SECRET_KEY"), config.get("STRIPE_PUBLISHABLE_KEY")
    if not secret.startswith("sk_test_") or not public.startswith("pk_test_"):
        raise PaymentError("Only Stripe test keys (sk_test_ and pk_test_) are allowed")
    return secret, public


def request_payment(run_id: str, recipient: str) -> tuple[str, RequestPayment]:
    """Return (checkout id, message that asks the user to pay)."""
    secret, public = _keys()
    try:
        session = stripe.checkout.Session.create(
            api_key=secret,
            ui_mode="embedded",
            redirect_on_completion="if_required",
            payment_method_types=["card"],
            mode="payment",
            return_url="https://agentverse.ai/payment-success?session_id={CHECKOUT_SESSION_ID}",
            expires_at=int(time.time()) + 1860,
            line_items=[{"quantity": 1, "price_data": {
                "currency": "usd",
                "unit_amount": PRICE_CENTS,
                "product_data": {"name": "TrustLayer detailed report (test)"},
            }}],
            metadata={"run": run_id},
        )
    except stripe.StripeError as error:
        raise PaymentError("Stripe couldn't start the test payment") from error
    return session.id, RequestPayment(
        accepted_funds=[Funds(currency="USD", amount="1.00", payment_method="stripe")],
        recipient=recipient,
        deadline_seconds=1800,
        reference=run_id,
        description="Test payment for a detailed TrustLayer report. No real money is charged.",
        metadata={"stripe": {
            "ui_mode": "embedded",
            "publishable_key": public,
            "client_secret": session.client_secret,
            "checkout_session_id": session.id,
            "currency": "usd",
            "amount_cents": str(PRICE_CENTS),
        }},
    )


def is_paid(checkout_id: str) -> bool:
    secret, _ = _keys()
    try:
        return stripe.checkout.Session.retrieve(checkout_id, api_key=secret).payment_status == "paid"
    except stripe.StripeError:
        return False
