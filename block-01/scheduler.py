"""Job selection for a simple priority scheduler.

Public API:

    pick(jobs, available, remaining) -> job id or None

A job is a dict with the keys ``id``, ``priority``, ``cost`` and ``state``.
Only ``queued`` jobs with a non-negative integer cost that still fits into the
remaining budget are selectable. The highest priority wins; ties are resolved by
input order. The input list and its dicts are never modified.
"""


def _is_selectable(job, remaining):
    """True if ``job`` may run within ``remaining`` budget."""
    if job["state"] != "queued":
        return False
    cost = job["cost"]
    # ``bool`` is an ``int`` subclass, but a boolean is not a cost amount.
    if isinstance(cost, bool) or not isinstance(cost, int):
        return False
    if cost < 0:
        return False
    return cost <= remaining


def pick(jobs, available, remaining):
    """Return the id of the job to run next, or ``None`` if none fits."""
    if not available:
        return None

    best = None
    for job in jobs:
        if not _is_selectable(job, remaining):
            continue
        # Strict ``>`` keeps the first job on equal priority (input order).
        if best is None or job["priority"] > best["priority"]:
            best = job

    return best["id"] if best is not None else None
