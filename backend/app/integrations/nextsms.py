"""NEXT-SMS v2 transport; never log request or response bodies."""

import re
from dataclasses import dataclass

import httpx

BASE = "https://messaging-service.co.tz"
SEND = "/api/sms/v2/text/single"
TEST = "/api/sms/v2/test/text/single"


class ProviderFailure(Exception):
    """The outcome of a request is uncertain. Do not resend it."""


@dataclass(frozen=True)
class Result:
    state: str
    message_id: str | None = None
    status: str | None = None


def message_id(value):
    if isinstance(value, bool) or not isinstance(value, (int, str)):
        raise ProviderFailure("invalid_message_id")
    raw = str(value)
    if not re.fullmatch(r"[0-9]{1,32}", raw):
        raise ProviderFailure("invalid_message_id")
    return raw


def safe_status(status):
    if not isinstance(status, str) or not re.fullmatch(r"[A-Z0-9_ ()-]{1,80}", status):
        raise ProviderFailure("invalid_status")
    return status


def delivery_state(status):
    status = safe_status(status)
    if status == "DELIVERED":
        return "delivered"
    if status in {
        "EXPIRED",
        "DELETED",
        "UNDELIVERABLE",
        "REJECTED",
        "SKIPPED",
        "FAILED",
        "DISCARDED",
    } or status.startswith("REJECTED_"):
        return "failed"
    if status in {"ACCEPTED", "PENDING_WAITING_DELIVERY", "ENROUTE (SENT)", "DISPATCHED", "SENT"}:
        return "accepted"
    return "unknown"


class NextSMS:
    def __init__(self, token, sender, transport=None):
        self.sender = sender
        self.client = httpx.Client(
            base_url=BASE,
            headers={"Authorization": "Bearer " + token, "Accept": "application/json"},
            timeout=httpx.Timeout(10, connect=5),
            follow_redirects=False,
            trust_env=False,
            transport=transport,
        )

    def close(self):
        self.client.close()

    def request(self, method, path, **kw):
        try:
            response = self.client.request(method, path, **kw)
            response.raise_for_status()
            data = response.json()
            if not isinstance(data, dict):
                raise ValueError()
            return data
        except (httpx.HTTPError, ValueError) as exc:
            raise ProviderFailure("provider_unavailable") from exc

    def send(self, phone, body, reference, mode):
        if mode not in {"test", "live"}:
            raise ProviderFailure("invalid_mode")
        data = self.request(
            "POST",
            TEST if mode == "test" else SEND,
            json={"from": self.sender, "to": phone, "text": body, "reference": reference},
        )
        try:
            entries = data["messages"]
            if len(entries) != 1 or str(entries[0]["to"]) != phone:
                raise ValueError()
            message = entries[0]
            group = message["status"]["groupName"]
            state = safe_status(message["status"]["name"])
            if group in {"REJECTED", "FAILED"}:
                return Result("rejected", status=state)
            if group not in {"PENDING", "DELIVERED", "DELIVERY"}:
                raise ValueError()
            identifier = message_id(message["messageId"])
            if mode == "test":
                return Result("tested", status="TESTED")
            result = delivery_state(state)
            return Result(result, identifier, state)
        except (ValueError, TypeError, KeyError, IndexError) as exc:
            raise ProviderFailure("unexpected_response") from exc

    def report(self, reference, identifier=None):
        # The logs query is repeatable and can recover a lost send response.
        query = {"messageId": identifier} if identifier else {"reference": reference}
        data = self.request(
            "GET", "/api/v2/reports" if identifier else "/api/v2/logs", params=query
        )
        try:
            items = data["results"]
            if not items:
                return None
            exact = [
                row
                for row in items
                if (
                    message_id(row["messageId"]) == identifier
                    if identifier
                    else row.get("reference") == reference
                )
            ]
            if len(exact) != 1:
                return None
            row = exact[0]
            state = safe_status(row.get("delivery") or row["status"]["name"])
            return Result(delivery_state(state), message_id(row["messageId"]), state)
        except (ValueError, TypeError, KeyError, IndexError) as exc:
            raise ProviderFailure("report_unavailable") from exc
