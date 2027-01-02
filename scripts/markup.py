"""HTML built from values: a string is text until this module has escaped it, so no plugin's
text can become markup by being forgotten."""

from __future__ import annotations

import html
import re
import unicodedata
from urllib.parse import urlsplit

from scripts import store

VOID = {"meta", "link", "input", "br", "img", "hr"}
NAME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9:-]*\Z")
# what the site itself puts in an attribute that carries an address
OWN_RE = re.compile(r"^(?:/(?![/\\])|\?|#)")
ADDRESSES = ("href", "src", "action", "xlink:href")


class Html(str):
    """Markup this module wrote."""


JOINER, AS_EMOJI = "\u200d", "\ufe0f"
# what Unicode tells a reader to ignore, or draws as nothing, outside the categories of hidden()
IGNORED = (
    (0x34F, 0x34F),
    (0x115F, 0x1160),
    (0x17B4, 0x17B5),
    (0x180B, 0x180F),
    (0x2065, 0x2065),
    (0x2800, 0x2800),
    (0x3164, 0x3164),
    (0xFDD0, 0xFDEF),
    (0xFE00, 0xFE0F),
    (0xFFA0, 0xFFA0),
    (0xFFF0, 0xFFF8),
    (0xE0000, 0xE0FFF),
)


def hidden(c: str) -> bool:
    """What does not show, reorders the text around it or is no character at all."""
    point = ord(c)
    return (
        unicodedata.category(c) in ("Cc", "Cf", "Cs", "Co", "Zl", "Zp")
        or point & 0xFFFE == 0xFFFE
        or any(first <= point <= last for first, last in IGNORED)
    )


def in_emoji(text: str, at: int) -> bool:
    """Whether this joiner or variation selector makes an emoji with its neighbours: anywhere
    else, it would carry what nobody sees."""
    before = text[:at][-2:]
    if text[at] == JOINER:
        before = before.removesuffix(AS_EMOJI)
        if unicodedata.category(text[at + 1 : at + 2] or " ") != "So":
            return False
    elif text[at] != AS_EMOJI:
        return False
    return before[-1:] > "\x7f" and unicodedata.category(before[-1]) in ("So", "Sk", "Sm", "Po")


def plain(value: str) -> str:
    """Free text on one line, without what does not show."""
    spaced = " ".join(value.split())
    return "".join(c for i, c in enumerate(spaced) if not hidden(c) or in_emoji(spaced, i))


def code(value: str) -> str:
    """A command or a configuration: what does not show is written out, a JSON string stays the
    same string."""
    return "".join(
        c if c == "\n" or not hidden(c) else json_escape(c) for c in value.replace("\r\n", "\n")
    )


def json_escape(c: str) -> str:
    units = c.encode("utf-16-be", "surrogatepass")
    return "".join(f"\\u{units[i]:02x}{units[i + 1]:02x}" for i in range(0, len(units), 2))


def https(value: object) -> str | None:
    """The address when it is a plain https one, which every reader parses alike, else None."""
    if not isinstance(value, str) or not store.URL_RE.match(value) or not value.isascii():
        return None
    if any(c in "\\\"'`<>{}|^" or not c.isprintable() for c in value):
        return None
    try:
        parts = urlsplit(value)
        port = parts.port
    except ValueError:
        return None
    host = parts.hostname or ""
    if parts.scheme != "https" or parts.username is not None or port not in (None, 443):
        return None
    return value if re.match(r"^[a-z0-9-]+(\.[a-z0-9-]+)+\Z", host) else None


def h(tag: str, attributes: dict | None = None, *children: object) -> Html:
    """One element. An attribute at None or False is left out, at True it stands alone; a child
    that is not Html is text, and is escaped."""
    if not NAME_RE.match(tag) or tag.lower() in ("script", "style") and any(children):
        raise ValueError(f"not a tag this site writes: {tag}")
    written = []
    for name, value in (attributes or {}).items():
        if value is None or value is False:
            continue
        # an inline handler or style would need a looser policy than the site's
        if not NAME_RE.match(name) or name.lower().startswith("on") or name.lower() == "style":
            raise ValueError(f"not an attribute this site writes: {name}")
        if value is True:
            written.append(f" {name}")
            continue
        value = str(value)
        if name in ADDRESSES and not (OWN_RE.match(value) or https(value)):
            raise ValueError(f"{name}: neither the site's own nor https: {value!r}")
        written.append(f' {name}="{html.escape(value, quote=True)}"')
    opening = f"<{tag}{''.join(written)}>"
    if tag in VOID:
        return Html(opening)
    return Html(f"{opening}{join(*children)}</{tag}>")


def join(*children: object) -> Html:
    parts = []
    for child in children:
        if child is None or child is False:
            continue
        if isinstance(child, (list, tuple)):
            parts.append(join(*child))
        else:
            parts.append(child if isinstance(child, Html) else html.escape(str(child), quote=True))
    return Html("".join(parts))


def link(address: object, *children: object, **attributes: str) -> Html:
    """A link out of the site when the address is https, its text alone when it is not."""
    safe = https(address)
    if safe is None:
        return h("span", None, *children)
    return h("a", {"href": safe, "rel": "noopener nofollow", **attributes}, *children)
