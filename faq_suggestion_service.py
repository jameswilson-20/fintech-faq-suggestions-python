from __future__ import annotations

import json
import os
import time
import uuid
from dataclasses import asdict, dataclass
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


@dataclass(frozen=True)
class PaymentEvent:
    event_id: str
    status: str
    amount_minor: int
    currency: str


@dataclass(frozen=True)
class FaqSuggestionRequest:
    user_id: str
    query: str
    payment_event: PaymentEvent


@dataclass(frozen=True)
class SuggestionResponse:
    action: str
    suggestions: list[dict[str, Any]]
    notification: dict[str, str]


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: dict[str, Any], status: int):
        super().__init__(f"Infrai request rejected: {code}")
        self.code = code
        self.detail = detail
        self.status = status


class InfraiClient:
    def __init__(self, api_key: str | None = None, base_url: str = "https://api.infrai.cc"):
        self.api_key = api_key or os.environ["INFRAI_API_KEY"]
        self.base_url = base_url.rstrip("/")

    def _post(self, path: str, body: dict[str, Any]) -> dict[str, Any]:
        payload = json.dumps(body).encode("utf-8")
        for attempt in range(3):
            request = Request(
                self.base_url + path,
                data=payload,
                headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json", "X-Request-Id": str(uuid.uuid4())},
                method="POST",
            )
            try:
                with urlopen(request, timeout=20) as response:
                    status = response.status
                    envelope = json.loads(response.read().decode("utf-8"))
            except HTTPError as error:
                status = error.code
                envelope = json.loads(error.read().decode("utf-8"))
            except URLError as error:
                raise RuntimeError(f"Infrai transport error: {error.reason}") from error
            if not envelope.get("ok"):
                if status == 429 and attempt < 2:
                    time.sleep(2**attempt)
                    continue
                raise InfraiError(envelope.get("error", {}).get("code", "REQUEST_REJECTED"), envelope.get("error", {}), status)
            return envelope["data"]
        raise RuntimeError("Infrai request did not complete")

    def embedding(self, text: str) -> list[float]:
        from openai import OpenAI
        client = OpenAI(api_key=self.api_key, base_url="https://api.infrai.cc/v1")
        result = client.embeddings.create(input=text, model="text-embedding-3-small")
        return list(result.data[0].embedding)

    def query_faqs(self, embedding: list[float], top_k: int = 8) -> list[dict[str, Any]]:
        data = self._post("/v1/vector/query", {"collection": "fintech-faq", "embedding": embedding, "top_k": top_k, "filter": {}, "include_metadata": True})
        return list(data.get("matches", data.get("results", [])))

    def rerank(self, query: str, candidates: list[dict[str, Any]], top_k: int = 3) -> list[dict[str, Any]]:
        data = self._post("/v1/ai/rerank", {"query": query, "candidates": candidates, "top_k": top_k, "model": "auto", "vendor": "cohere"})
        return list(data.get("results", []))


def decide_action(event: PaymentEvent) -> str:
    return "review" if event.status in {"pending", "disputed", "blocked"} else "answer"


def suggest_faqs(request: FaqSuggestionRequest, client: InfraiClient) -> SuggestionResponse:
    matches = client.query_faqs(client.embedding(request.query))
    suggestions = client.rerank(request.query, matches)
    action = decide_action(request.payment_event)
    notification = {"event_id": request.payment_event.event_id, "user_id": request.user_id, "message": f"FAQ suggestions prepared; action={action}"}
    return SuggestionResponse(action=action, suggestions=suggestions, notification=notification)


def request_as_dict(request: FaqSuggestionRequest) -> dict[str, Any]:
    return asdict(request)
