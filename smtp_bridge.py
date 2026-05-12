"""SMTP-til-exe.dev-gateway-bru.

Tek imot vanleg SMTP frå Moodle på port 2525 og POST-ar til exe.dev sin
e-post-gateway. Alle meldingar blir rerouta til OWNER_EMAIL, uavhengig
av kva Moodle sin envelope-mottakar var (gateway-en aksepterer kun
adresser knytt til VM-eigaren).
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import re
import urllib.request
from email import message_from_bytes
from email.policy import default

from aiosmtpd.controller import Controller

GATEWAY = os.environ.get("GATEWAY_URL", "http://169.254.169.254/gateway/email/send")
OWNER_EMAIL = os.environ["OWNER_EMAIL"]
PORT = int(os.environ.get("BRIDGE_PORT", "2525"))

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("smtp-bridge")


def extract_body(msg) -> str:
    if msg.is_multipart():
        for part in msg.walk():
            if part.get_content_type() == "text/plain" and not part.is_multipart():
                try:
                    return part.get_content()
                except Exception:
                    continue
        for part in msg.walk():
            if part.get_content_type() == "text/html":
                try:
                    return re.sub(r"<[^>]+>", "", part.get_content())
                except Exception:
                    continue
        return ""
    try:
        return msg.get_content()
    except Exception:
        return msg.as_string()


class Handler:
    async def handle_DATA(self, server, session, envelope):  # noqa: ARG002
        try:
            msg = message_from_bytes(envelope.content, policy=default)
        except Exception as exc:
            log.error("parse error: %s", exc)
            return "554 5.6.0 Parse error"

        subject = msg.get("Subject", "(uten emne)")
        body = extract_body(msg) or "(tom)"
        original_to = ", ".join(envelope.rcpt_tos) or "(ukjent)"

        payload = json.dumps(
            {
                "to": OWNER_EMAIL,
                "subject": f"[orig: {original_to}] {subject}",
                "body": body,
            }
        ).encode()
        req = urllib.request.Request(
            GATEWAY,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                log.info("forwarded orig=%s subject=%r http=%s", original_to, subject, resp.status)
        except Exception as exc:
            log.error("gateway error: %s", exc)
            return "554 5.7.0 Gateway error"
        return "250 OK"


def main() -> None:
    controller = Controller(Handler(), hostname="0.0.0.0", port=PORT)
    controller.start()
    log.info("smtp bridge listening on 0.0.0.0:%d", PORT)
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        loop.run_forever()
    except KeyboardInterrupt:
        controller.stop()


if __name__ == "__main__":
    main()
