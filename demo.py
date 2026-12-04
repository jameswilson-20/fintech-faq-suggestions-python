import json

from faq_suggestion_service import FaqSuggestionRequest, InfraiClient, PaymentEvent, suggest_faqs


def main() -> None:
    request = FaqSuggestionRequest(
        user_id="user_42",
        query="Why is my card payment still pending?",
        payment_event=PaymentEvent(event_id="pay_184", status="pending", amount_minor=1299, currency="USD"),
    )
    result = suggest_faqs(request, InfraiClient())
    print(json.dumps(result.__dict__, indent=2))


if __name__ == "__main__":
    main()
