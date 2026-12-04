from faq_suggestion_service import PaymentEvent, decide_action


def test_pending_payment_requires_review() -> None:
    event = PaymentEvent(event_id="pay_184", status="pending", amount_minor=1299, currency="USD")

    assert decide_action(event) == "review"
