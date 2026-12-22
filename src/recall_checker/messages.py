"""Human-readable text for notifications and Homebox maintenance entries."""

from __future__ import annotations

import re

from .config import Tier
from .sources.base import Recall

MAX_IN_NOTIFICATION = 20
# Only characters every markdown reader lets a backslash escape: "<" isn't one (_plain).
_MARKDOWN = re.compile(r"[\\`*_\[\]]|^[#>]")


def _plain(text: str) -> str:
    """Feed or Homebox text for a markdown message: one line, shown as typed."""
    return _MARKDOWN.sub(r"\\\g<0>", " ".join(text.split())).replace("<", "&lt;")


def _link(text: str, url: str) -> str:
    # A bracket or space in the URL would end the link early.
    for char, code in ((" ", "%20"), ("(", "%28"), (")", "%29"), ("<", "%3C"), (">", "%3E")):
        url = url.replace(char, code)
    return f"[{_plain(text)}]({url})"


def maintenance_text(recall: Recall, tier: Tier, ui_link: str = "") -> str:
    lines = [recall.title, ""]
    if recall.hazards:
        lines += ["Hazard: " + " ".join(recall.hazards), ""]
    if recall.remedies:
        lines += ["Remedy: " + " ".join(recall.remedies), ""]
    if recall.consumer_contact:
        lines += ["Contact: " + recall.consumer_contact, ""]
    if recall.manufactured_from or recall.manufactured_to:
        lines += [
            f"Affected units made: {recall.manufactured_from or '?'} to "
            f"{recall.manufactured_to or '?'}",
            "",
        ]
    if recall.models:
        lines += ["Models/parts: " + ", ".join(recall.models[:30]), ""]
    lines.append(f"Recall date: {recall.recall_date}  ·  Match confidence: {tier.name}")
    if recall.link:
        lines.append(recall.link)
    if ui_link:
        lines.append(f"Review: {ui_link}")
    return "\n".join(lines)


def notification(entries: list[dict], ui_base: str = "") -> tuple[str, str]:
    """entries: dicts with item, recall, tier, item_link, match_id."""
    n = len(entries)
    title = (
        f"Recall alert: {entries[0]['item']['name']}"
        if n == 1
        else f"Recall alert: {n} possible recalls on your Homebox items"
    )
    parts = []
    for e in entries[:MAX_IN_NOTIFICATION]:
        item, recall, tier = e["item"], e["recall"], e["tier"]
        block = [f"**{_plain(item['name'])}** ({tier.name} confidence)"]
        if item.get("location"):
            block[0] += f" — {_plain(item['location'])}"
        block.append(_link(recall.title, recall.link) if recall.link else _plain(recall.title))
        if recall.hazards:
            block.append(f"Hazard: {_plain(' '.join(recall.hazards)[:300])}")
        if recall.remedies:
            block.append(f"Remedy: {_plain(' '.join(recall.remedies)[:300])}")
        links = [f"[Homebox item]({e['item_link']})"]
        if ui_base:
            links.append(f"[Review match]({ui_base}/match/{e['match_id']})")
        block.append(" · ".join(links))
        parts.append("\n".join(block))
    if n > MAX_IN_NOTIFICATION:
        more = f"…and {n - MAX_IN_NOTIFICATION} more."
        if ui_base:
            more += f" See {ui_base}"
        parts.append(more)
    return title, "\n\n".join(parts)
