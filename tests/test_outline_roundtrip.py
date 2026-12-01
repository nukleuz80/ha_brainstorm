"""Random trees read back from Markdown and OPML unchanged (2.0)."""

from __future__ import annotations

import random
from xml.sax.saxutils import quoteattr

import pytest
from homeassistant.core import HomeAssistant

from custom_components.brainstorm.outline import parse_outline

from .conftest import SetupEntry

WORDS = ["Milch", "Garage", "Äpfel & Birnen", "<b>fett</b>", '"zitiert"', "50 %"]
WORDS += ["#tag", "Größe 1,5 kg", "C++", "a > b", "Haus-Garten", "😀 Party"]


def _tree(rnd: random.Random) -> list[tuple[str, int, bool, str | None]]:
    nodes: list[tuple[str, int, bool, str | None]] = []
    depth = 0
    for number in range(rnd.randint(1, 25)):
        depth = rnd.randint(0, depth + 1) if nodes else 0
        text = f"{rnd.choice(WORDS)} {number}"
        description = rnd.choice([None, None, f"Notiz {rnd.choice(WORDS)}"])
        nodes.append((text, depth, rnd.random() < 0.3, description))
    return nodes


def _markdown(nodes: list[tuple[str, int, bool, str | None]]) -> str:
    lines = []
    for text, depth, done, description in nodes:
        lines.append(f"{'  ' * depth}- [{'x' if done else ' '}] {text}")
        if description:
            lines.append(f"{'  ' * depth}  > {description}")
    return "\n".join(lines)


def _opml(nodes: list[tuple[str, int, bool, str | None]]) -> str:
    out = ['<?xml version="1.0" encoding="UTF-8"?>', '<opml version="2.0"><body>']
    open_depth = -1
    for text, depth, done, description in nodes:
        while open_depth >= depth:
            out.append("</outline>")
            open_depth -= 1
        attrs = f"text={quoteattr(text)}"
        if description:
            attrs += f" _note={quoteattr(description)}"
        if done:
            attrs += ' _complete="true"'
        out.append(f"<outline {attrs}>")
        open_depth = depth
    out.extend(["</outline>"] * (open_depth + 1))
    out.append("</body></opml>")
    return "\n".join(out)


@pytest.mark.parametrize("seed", range(200))
@pytest.mark.parametrize("writer", [_markdown, _opml])
def test_a_random_tree_reads_back_the_same(seed: int, writer: object) -> None:
    """Text, depth, ticked state and description survive the round trip."""
    nodes = _tree(random.Random(seed))

    parsed = parse_outline(writer(nodes))

    assert [(n.text, n.depth, n.done, n.description) for n in parsed] == nodes


@pytest.mark.parametrize("seed", range(30))
async def test_an_imported_tree_keeps_its_shape(
    hass: HomeAssistant, setup_entry: SetupEntry, seed: int
) -> None:
    """Notes come in below the right parent, in the order of the outline."""
    entry = await setup_entry()
    store = entry.runtime_data
    nodes = _tree(random.Random(seed))

    added = await store.async_import_outline(parse_outline(_opml(nodes)), "Alltag")

    assert [idea["text"] for idea in added] == [text for text, *_ in nodes]
    ideas = {idea["id"]: idea for idea in store.ideas}

    def depth_of(idea: dict) -> int:
        depth = 0
        while idea.get("parent_id"):
            idea = ideas[idea["parent_id"]]
            depth += 1
        return depth

    for idea, (_, depth, done, description) in zip(added, nodes, strict=True):
        stored = ideas[idea["id"]]
        assert depth_of(stored) == depth
        assert (stored["status"] == "completed") == done
        assert stored.get("description") == description
        assert stored["category"] == "Alltag"
    # Siblings keep the outline's order
    for parent in [None, *ideas]:
        children = [i for i in added if ideas[i["id"]].get("parent_id") == parent]
        orders = [ideas[i["id"]]["order"] for i in children]
        assert orders == sorted(orders), parent
