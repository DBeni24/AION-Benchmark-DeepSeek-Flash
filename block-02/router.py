"""Provider routing for a task, without network calls or paid fallback.

Public API:

    route(task, providers) -> provider name or None

``task`` keys: ``private``, ``vision``, ``max_cost``, ``min_quality``.
``providers`` items: ``name``, ``local``, ``vision``, ``enabled``, ``cost``,
``quality``, ``free_left``.

A provider is excluded when it is disabled, when a private task forbids
non-local providers, when a vision task forbids providers without vision, when
its cost exceeds ``max_cost``, when its quality is below ``min_quality``, or
when it is a free (zero-cost) non-local provider with no free quota left
(``free_left <= 0``).

Among the remaining providers the cheapest wins; ties go to the higher quality,
then to the ascending provider name. The task and provider data are never
modified.
"""

from math import inf


def _is_eligible(task, provider):
    """True if ``provider`` may serve ``task``."""
    if not provider["enabled"]:
        return False
    if task.get("private", False) and not provider["local"]:
        return False
    if task.get("vision", False) and not provider["vision"]:
        return False
    if provider["cost"] > task.get("max_cost", inf):
        return False
    if provider["quality"] < task.get("min_quality", -inf):
        return False
    # A free provider that is not local needs remaining free quota.
    if provider["cost"] == 0 and not provider["local"] and provider["free_left"] <= 0:
        return False
    return True


def _rank(provider):
    """Sort key: cheapest first, then best quality, then name A-Z."""
    return (provider["cost"], -provider["quality"], provider["name"])


def route(task, providers):
    """Return the name of the best provider for ``task``, or ``None``."""
    eligible = [provider for provider in providers if _is_eligible(task, provider)]
    if not eligible:
        return None
    return min(eligible, key=_rank)["name"]
