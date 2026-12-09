"""One note per capability per process — the keyless boot stops shouting.

A fresh install has no provider row, so every capability resolves to nothing. That IS the honest
state of a machine nobody has configured yet, but it is read as breakage: `capabilities.resolve()`
runs several times per capability in one readiness/status read, so `capability 'x': nothing
resolved` printed 25–45 times per boot at WARNING. A WARNING that fires on the normal state teaches
the reader to ignore WARNING, which is the cost this module removes.

The rule: the FIRST unresolved resolution for a capability in this process says, at WARNING, that
nothing is configured yet and where that is fixed. Every later one is silent. The resolution itself
is unchanged — it still answers `reason='none'` and every caller still branches on that — because
this module changes how often a state is ANNOUNCED, never what it is.
"""

import logging
from typing import Set

logger = logging.getLogger(__name__)

# The capabilities this process has already spoken about.
_ANNOUNCED: Set[str] = set()


def note_nothing_configured(capability: str, reason: str = "") -> None:
    """Announce an unresolved capability once; silently ignore the repeats."""
    if capability in _ANNOUNCED:
        return
    _ANNOUNCED.add(capability)
    suffix = f" (reason={reason})" if reason else ""
    logger.warning(
        "capability '%s': nothing configured yet%s — no candidate and no default provider row, "
        "so nothing answers it. This is the fresh-install state, not a failure: set a model on "
        "the Setup page and it resolves. Printed once per capability per run.",
        capability,
        suffix,
    )


def reset_notes() -> None:
    """Forget what has been announced. For tests, and nothing else."""
    _ANNOUNCED.clear()
