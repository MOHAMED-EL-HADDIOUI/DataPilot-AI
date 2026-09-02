"""Notification abstraction — in-app, email, webhook (Slack/Teams ready)"""
from typing import Protocol, Dict, Any, List, Optional
import logging
import json
import hmac
import hashlib
import httpx

logger = logging.getLogger(__name__)

class NotificationProvider(Protocol):
    async def send(self, recipient: str, subject: str, body: str, data: Dict[str, Any]) -> bool: ...

class InAppProvider:
    """Store in DB as AlertEvent / Insight — already in-app via DB"""
    async def send(self, recipient: str, subject: str, body: str, data: Dict[str, Any]) -> bool:
        logger.info(f"InApp notify {recipient}: {subject}")
        # In-app is already via DB (AlertEvent, Insight), so just log
        return True

class EmailProvider:
    """SMTP stub — logs, ready for real SMTP (e.g., ses, sendgrid)"""
    def __init__(self, smtp_url: str = None):
        self.smtp_url = smtp_url
    async def send(self, recipient: str, subject: str, body: str, data: Dict[str, Any]) -> bool:
        if not recipient or "@" not in recipient:
            logger.warning(f"Email invalid recipient {recipient}")
            return False
        # Stub: log HTML email
        html = f"<h2>{subject}</h2><p>{body}</p><pre>{json.dumps(data, indent=2)[:2000]}</pre>"
        logger.info(f"Email to {recipient}: {subject} ({len(html)} bytes)")
        # Real: would use aiosmtplib or httpx to SES
        return True

class WebhookProvider:
    """Outgoing webhook with signing, retry, timeout, delivery logs"""
    def __init__(self, timeout: int = 10, max_retries: int = 3):
        self.timeout = timeout
        self.max_retries = max_retries

    async def send(self, recipient: str, subject: str, body: str, data: Dict[str, Any]) -> bool:
        # recipient is webhook URL
        if not recipient.startswith("http"):
            logger.warning(f"Webhook invalid URL {recipient}")
            return False
        payload = {"subject": subject, "body": body, "data": data, "timestamp": __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat()}
        # Signing secret from env if available
        import os
        secret = os.getenv("WEBHOOK_SIGNING_SECRET", "")
        headers = {"Content-Type": "application/json", "User-Agent": "DataPilot-Webhook/1.0"}
        if secret:
            sig = hmac.new(secret.encode(), json.dumps(payload).encode(), hashlib.sha256).hexdigest()
            headers["X-DataPilot-Signature"] = f"sha256={sig}"
        # Retry with backoff
        for attempt in range(self.max_retries):
            try:
                async with httpx.AsyncClient(timeout=self.timeout) as client:
                    r = await client.post(recipient, json=payload, headers=headers)
                    r.raise_for_status()
                    logger.info(f"Webhook delivered to {recipient} attempt {attempt+1}")
                    return True
            except Exception as e:
                logger.warning(f"Webhook attempt {attempt+1} failed {recipient}: {e}")
                if attempt < self.max_retries - 1:
                    import asyncio
                    await asyncio.sleep(2 ** attempt)
                else:
                    logger.error(f"Webhook failed after {self.max_retries} retries: {recipient}")
                    return False
        return False

# Registry
PROVIDERS: Dict[str, NotificationProvider] = {
    "in_app": InAppProvider(),
    "email": EmailProvider(),
    "webhook": WebhookProvider(),
    # Slack/Teams are webhook-compatible (just different URLs)
    "slack": WebhookProvider(),
    "teams": WebhookProvider(),
}

async def notify(organization_id: str, user_id: str, channel: str, recipient: str, subject: str, body: str, data: Dict[str, Any] = None) -> bool:
    provider = PROVIDERS.get(channel, PROVIDERS["in_app"])
    try:
        ok = await provider.send(recipient, subject, body, data or {})
        # Log delivery (in-memory for now, could be DB WebhookDelivery)
        logger.info(f"Notify {channel} to {recipient} subject={subject} ok={ok}")
        return ok
    except Exception as e:
        logger.error(f"Notify failed {channel} {recipient}: {e}")
        return False

async def notify_alert_triggered(alert, event, organization_id: str):
    # Example: notify owner via in-app (already) + webhook if configured
    # For now, just in-app + log
    await notify(organization_id, alert.created_by, "in_app", alert.created_by, f"Alert triggered: {alert.name}", event.ai_explanation, {"alert_id": alert.id, "event_id": event.id})
    # If org has webhook URL in config (e.g., from ScheduledBrief config or env), send there too
    import os
    webhook_url = os.getenv("ALERT_WEBHOOK_URL", "")
    if webhook_url:
        await notify(organization_id, alert.created_by, "webhook", webhook_url, f"Alert: {alert.name}", event.ai_explanation, {"alert_id": alert.id})
