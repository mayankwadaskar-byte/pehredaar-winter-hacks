"""Amazon Connect calls this first: is the caller on the family allowlist?

Returns flat strings, as Connect expects. In the contact flow they are $.External.known, .name and .caller.
"""

from __future__ import annotations

import logging

from ..phones import normalise
from ..store import CallStore

log = logging.getLogger(__name__)

_store: CallStore | None = None


def _default_store() -> CallStore:
    global _store
    if _store is None:
        _store = CallStore()
    return _store


def handler(event, context=None, *, store: CallStore | None = None) -> dict:
    contact = (event.get("Details") or {}).get("ContactData") or {}
    caller = normalise((contact.get("CustomerEndpoint") or {}).get("Address") or "")
    name = None
    if caller:
        try:
            name = (store or _default_store()).family_name(caller)
        except Exception:
            # Fail safe: an unknown caller is screened, never dropped.
            log.exception("Allowlist lookup failed; the call will be screened")
    log.info("Allowlist: %s", "family" if name else "unknown caller")
    return {"known": "true" if name else "false", "name": name or "", "caller": caller}
