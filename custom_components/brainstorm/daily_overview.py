"""Read the day's visible tasks and reminders without changing their state."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import TYPE_CHECKING

from homeassistant.util import dt as dt_util

from .const import ATTR_DUE, ATTR_TEXT, ATTR_WASTE
from .voice_done import spoken_text
from .waste import pickup_name

if TYPE_CHECKING:
    from .languages import LanguagePack
    from .store import BrainstormStore


def daily_overview(
    store: BrainstormStore,
    user_id: str | None,
    pack: LanguagePack,
    category: str | None = None,
    date: str = "today",
) -> str:
    """Summarize one local day. Tomorrow's preview omits today's backlog."""
    today = dt_util.now().date()
    tomorrow = today + timedelta(days=1)
    target = today if date == "today" else tomorrow
    scheduled: list[tuple[datetime, str]] = []
    overdue: list[tuple[datetime, str]] = []
    pickups: dict[str, list[str]] = {"today": [], "tomorrow": []}

    # None means unrestricted system access. With no assigned voice owner
    # only entries shared with everyone may be spoken in private mode.
    for idea in store.get_ideas_by_category(category, user_id=user_id or ""):
        if waste := idea.get(ATTR_WASTE):
            # The task is due the evening before the actual collection.
            for label, day in (("today", today), ("tomorrow", tomorrow)):
                if day >= target and waste.get("date") == day.isoformat():
                    name = pickup_name(idea[ATTR_TEXT], waste.get("key", ""))
                    if name and name not in pickups[label]:
                        pickups[label].append(name)
            continue

        # Timed reminders and regular deadlines share the same due field.
        if not idea.get(ATTR_DUE):
            continue
        due = dt_util.parse_datetime(idea[ATTR_DUE])
        if due is None:
            continue
        due = dt_util.as_local(due)
        title = spoken_text(idea[ATTR_TEXT])[:100]
        if due.date() == target:
            scheduled.append((due, title))
        elif date == "today" and due.date() < today:
            overdue.append((due, title))

    parts: list[str] = []
    for due, title in sorted(scheduled)[:5]:
        when = pack.format_due(due, today)
        parts.append(
            pack.msg("daily_due", when=when[:1].upper() + when[1:], title=title)
        )
    if overdue:
        titles = [title for _, title in sorted(overdue)[:3]]
        parts.append(pack.msg("daily_overdue", items=pack.join(titles)))
    remaining = max(0, len(scheduled) - 5) + max(0, len(overdue) - 3)
    if remaining:
        parts.append(pack.msg("daily_more", count=remaining))
    for label, names in pickups.items():
        if names:
            parts.append(pack.msg(f"daily_waste_{label}", items=pack.join(names)))
    return " ".join(parts) or pack.msg(f"daily_empty_{date}")
