"""Alert hooks: Telegram / generic webhook. DRY-RUN BY DEFAULT — nothing
is sent unless you explicitly construct with dry_run=False and your own
credentials. Credentials are read from environment variables only."""
from __future__ import annotations

import json
import os
import urllib.request
from dataclasses import dataclass, field
from typing import Protocol


class AlertHook(Protocol):
    def send(self, message: str) -> bool: ...


@dataclass
class NullAlert:
    messages: list[str] = field(default_factory=list)

    def send(self, message: str) -> bool:
        self.messages.append(message)
        return True


@dataclass
class WebhookAlert:
    url: str = ""
    dry_run: bool = True
    sent: list[str] = field(default_factory=list)

    def send(self, message: str) -> bool:
        self.sent.append(message)
        if self.dry_run or not self.url:
            return False  # recorded locally, nothing transmitted
        request = urllib.request.Request(
            self.url, data=json.dumps({"text": message}).encode(),
            headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=10) as response:
            return response.status < 300


@dataclass
class TelegramAlert:
    """Reads TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID from the environment."""
    dry_run: bool = True
    sent: list[str] = field(default_factory=list)

    def send(self, message: str) -> bool:
        self.sent.append(message)
        token, chat_id = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
        if self.dry_run or not token or not chat_id:
            return False
        url = f"https://api.telegram.org/bot{token}/sendMessage"
        return WebhookAlert(url=url, dry_run=False).send(message)
