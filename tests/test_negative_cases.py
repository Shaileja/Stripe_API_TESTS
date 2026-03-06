"""
Test suite: Negative & Edge Cases
Covers cross-resource error scenarios and boundary conditions.
"""
import pytest
from data import assert_stripe_error, TEST_PM_DECLINE, TEST_PM_INSUFFICIENT


@pytest.mark.negative
class TestNegativeCases:

    # ── Customer ──────────────────────────────────────────────────────────────

    def test_fetch_deleted_customer_returns_404(self, api, new_customer):
        """Stripe does not expose a delete endpoint in test mode without credentials;
        we verify that fetching a known-bad ID returns a structured error."""
        resp = api.customers.fetch("cus_deleted_00000000000")
        assert resp.status_code == 404
        assert_stripe_error(resp.json())

    # ── PaymentIntent ─────────────────────────────────────────────────────────

    def test_create_payment_intent_zero_amount_returns_error(self, api):
        resp = api.payment_intents.create(
            amount=0,
            currency="usd",
            **{"payment_method_types[]": "card"},
        )
        assert resp.status_code in (400, 402)
        assert_stripe_error(resp.json())

    def test_create_payment_intent_negative_amount_returns_error(self, api):
        resp = api.payment_intents.create(
            amount=-100,
            currency="usd",
            **{"payment_method_types[]": "card"},
        )
        assert resp.status_code in (400, 402)
        assert_stripe_error(resp.json())

    @pytest.mark.slow
    def test_confirm_already_succeeded_intent_returns_error(self, api, confirmed_payment_intent):
        """Double-confirm of an already-succeeded PI should return an error."""
        pi_id = confirmed_payment_intent["id"]
        if confirmed_payment_intent["status"] != "succeeded":
            pytest.skip("PI not in succeeded state – skipping double-confirm test")
        resp = api.payment_intents.confirm(pi_id, payment_method="pm_card_visa")
        assert resp.status_code in (400, 402)
        assert_stripe_error(resp.json())

    @pytest.mark.slow
    @pytest.mark.slow
    def test_decline_card_error_contains_decline_code(self, api, payment_intent):
        resp = api.payment_intents.confirm(
            payment_intent["id"], payment_method=TEST_PM_DECLINE
        )
        body = resp.json()
        assert_stripe_error(body)
        assert "decline_code" in body["error"] or "code" in body["error"], (
            "Expected decline_code or code in error response"
        )

    @pytest.mark.slow
    def test_insufficient_funds_card_returns_4xx(self, api, payment_intent):
        resp = api.payment_intents.confirm(
            payment_intent["id"], payment_method=TEST_PM_INSUFFICIENT
        )
        assert resp.status_code in (400, 402)

    @pytest.mark.slow
    def test_capture_without_confirm_returns_error(self, api):
        """Capture an unconfirmed PI – should fail with invalid_request_error."""
        from data import PAYMENT_INTENT_MANUAL_CAPTURE
        create_resp = api.payment_intents.create(**PAYMENT_INTENT_MANUAL_CAPTURE)
        assert create_resp.status_code == 200
        pi_id = create_resp.json()["id"]
        # Attempt capture without confirming first
        resp = api.payment_intents.capture(pi_id)
        assert resp.status_code in (400, 402)
        assert_stripe_error(resp.json())
