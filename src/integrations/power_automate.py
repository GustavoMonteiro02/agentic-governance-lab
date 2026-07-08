import os
from typing import Any, Dict

import requests


class PowerAutomateConnector:
    """Real Power Automate webhook connector.

    Configure POWER_AUTOMATE_WEBHOOK_URL with a Power Automate HTTP trigger URL.
    The connector never simulates execution; if the URL is missing, it reports
    itself as disabled and execute() raises a clear configuration error.
    """

    def __init__(self, webhook_url: str = "") -> None:
        self.webhook_url = webhook_url or os.getenv("POWER_AUTOMATE_WEBHOOK_URL", "")
        self.timeout = int(os.getenv("POWER_AUTOMATE_TIMEOUT_SECONDS", "20"))

    def status(self) -> Dict[str, Any]:
        return {
            "connector": "power_automate_webhook",
            "configured": bool(self.webhook_url),
            "mode": "real_http_webhook" if self.webhook_url else "disabled_missing_POWER_AUTOMATE_WEBHOOK_URL",
        }

    def execute(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        if not self.webhook_url:
            raise RuntimeError("POWER_AUTOMATE_WEBHOOK_URL is not configured; refusing to simulate execution.")
        response = requests.post(self.webhook_url, json=payload, timeout=self.timeout)
        response.raise_for_status()
        body: Any
        try:
            body = response.json()
        except Exception:
            body = response.text
        return {
            "mode": "real_http_webhook",
            "connector": "power_automate_webhook",
            "status_code": response.status_code,
            "external_reference": response.headers.get("x-ms-workflow-run-id") or response.headers.get("x-ms-request-id"),
            "response": body,
        }
