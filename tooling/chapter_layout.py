"""Adapt existing document sections to the shared reader without editing sources.

Only presentation wrappers and section-anchor ownership change. Original text,
tables, figures, controls and links remain in the same order within each chapter.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import html
from html.parser import HTMLParser
import re


@dataclass
class Element:
    tag: str
    attrs: dict
    start: int
    opening_end: int
    closing_start: int = 0
    end: int = 0
    children: list["Element"] = field(default_factory=list)

    def descendants(self):
        yield self
        for child in self.children:
            yield from child.descendants()


class Structure(HTMLParser):
    VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input",
            "link", "meta", "param", "source", "track", "wbr"}

    def __init__(self, text):
        super().__init__(convert_charrefs=False)
        self.text, self.roots, self.stack = text, [], []
        self.offsets = [0]
        # HTMLParser advances its line counter only for LF, not the other
        # separators recognized by str.splitlines (for example U+2028 or CR).
        self.offsets.extend(match.end() for match in re.finditer("\n", text))
        self.feed(text)
        self.close()
        if self.stack:
            raise ValueError("Unclosed document element: " + self.stack[-1].tag)

    def source_position(self):
        line, column = self.getpos()
        return self.offsets[line - 1] + column

    def handle_starttag(self, tag, attrs):
        start = self.source_position()
        node = Element(tag, dict(attrs), start, start + len(self.get_starttag_text()))
        (self.stack[-1].children if self.stack else self.roots).append(node)
        if tag in self.VOID:
            node.closing_start = node.end = node.opening_end
        else:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in self.VOID:
            node = self.stack.pop()
            node.closing_start = node.end = node.opening_end

    def handle_endtag(self, tag):
        if not self.stack or self.stack[-1].tag != tag:
            raise ValueError("Mismatched document closing tag: " + tag)
        node = self.stack.pop()
        node.closing_start = self.source_position()
        node.end = self.text.index(">", node.closing_start) + 1


def label(text):
    return html.unescape(re.sub(r"<[^>]+>", "", text)).strip()


def _opens(root: Element, heading: Element) -> bool:
    """Whether `heading` is the root itself or sits directly in it, or in cards nested at its start."""
    if heading is root:
        return True
    for child in root.children:
        if child is heading:
            return True
        if child.tag == "section" and child.start <= heading.start < child.end:
            return _opens(child, heading)
    return False


_ATTRIBUTE = re.compile(r"""\s+([^\s=>/]+)(?:\s*=\s*("[^"]*"|'[^']*'|[^\s>]*))?""")


def _without_attribute(markup: str, name: str) -> str:
    """Remove attribute `name` from the opening tag that `markup` starts with. What follows that tag is not read."""
    tag = re.match(r"<[^\s>/]+", markup)
    position = tag.end() if tag else len(markup)
    while found := _ATTRIBUTE.match(markup, position):
        if found[1].lower() == name:
            return markup[:found.start()] + markup[found.end():]
        position = found.end()
    return markup


def adapt_sections(content: str, toc: list, *, group: str | None = None, reserved_ids: set | None = None,
                   opening: str = "warn"):
    """Return wrapped chapters, generated TOC entries and the original page title."""
    return _adapt_sections(content, toc, group=group, reserved_ids=reserved_ids, opening=opening, lift_about=False)[:3]


def _adapt_sections(content: str, toc: list, *, group: str | None = None, reserved_ids: set | None = None,
                    opening: str = "warn", lift_about: bool = True):
    """As `adapt_sections`, and the page's own About box as a fourth value, cut out of the chapters when lifted."""
    structure = Structure(content)
    roots = structure.roots
    # Some legacy pages have a single styling host around the whole document.
    # Retain it as a display-contents host; neither its selectors nor content move.
    if len(roots) == 1 and roots[0].tag in {"div", "article"}:
        host = roots[0]
        # The host's selectors reach an About box written inside it, so that box stays where it is.
        inside, entries, title, _ = _adapt_sections(
            content[host.opening_end:host.closing_start], toc, group=group, reserved_ids=reserved_ids, opening=opening,
            lift_about=False)
        opening = content[host.start:host.opening_end]
        opening = opening[:-1] + ' data-reader-host="">'
        return opening + inside + content[host.closing_start:host.end], entries, title, ""

    main = {href[1:]: text for text, href in toc
            if not text.startswith("-") and href.startswith("#") and href != "#top"}
    has_flat_headings = any(node.tag == "h2" for node in roots)
    boundaries = []
    for index, root in enumerate(roots):
        # Headings inside a slide face never name or anchor a chapter.
        faces = [node for node in root.descendants() if "data-slide-face" in node.attrs]
        nodes = [node for node in root.descendants()
                 if not any(face is not node and face.start <= node.start < face.end for face in faces)]
        anchor = next((node for node in nodes if node.attrs.get("id") in main), None)
        is_card = root.tag == "section" and "card" in root.attrs.get("class", "").split()
        if root.tag == "h2" or is_card and (not has_flat_headings or anchor):
            heading = next((node for node in nodes if node.tag in {"h2", "h3"}), None)
            anchor = anchor or (root if root.attrs.get("id") else heading)
            if anchor is None or not anchor.attrs.get("id"):
                raise ValueError("A chapter needs a section or heading anchor")
            identifier = anchor.attrs["id"]
            title = main.get(identifier)
            if title is None:
                title = label(content[heading.opening_end:heading.closing_start]) if heading else identifier
            # A slide face written directly before a flat heading opens that chapter.
            previous = roots[index - 1] if index else None
            start = root.start
            if root.tag == "h2" and previous is not None and "data-slide-face" in previous.attrs \
                    and not content[previous.end:root.start].strip():
                start = previous.start
            # Where a page's opening joins this chapter: after its heading, or at the start of a card without one.
            # A heading deeper inside, in a fold or a grid, is not the place: the text would hide or sit in a column.
            join = heading.end if heading is not None and _opens(root, heading) else \
                root.opening_end if root.tag == "section" else root.end
            # A group label written on the section itself names the group this chapter opens.
            own_group = root.attrs.get("data-reader-group") if root.tag == "section" else None
            boundaries.append((start, anchor, title, join, own_group))

    title_node = next((node for node in roots if node.tag == "h1"), None)
    page_title = content[title_node.start:title_node.end] if title_node else ""
    first = boundaries[0][0] if boundaries else len(content)
    introduction = content[:first]
    # A page's own About box, written before its first chapter, is the reader's About box: it is no opening
    # text of the first chapter. The first such box is taken, as the reader shows one.
    about_node = next((node for node in roots if node.start < first and node.tag == "details"
                       and "topic-overview" in node.attrs.get("class", "").split()), None) if lift_about else None
    about = content[about_node.start:about_node.end] if about_node else ""
    for node in sorted((node for node in (title_node, about_node) if node), key=lambda node: node.start, reverse=True):
        introduction = introduction[:node.start] + introduction[node.end:]
    existing_ids = {node.attrs["id"] for root in roots for node in root.descendants()
                    if node.attrs.get("id")}
    existing_ids.update(reserved_ids or ())
    intro_id = "reader-introduction"
    while intro_id in existing_ids:
        intro_id += "-intro"
    chapters, entries = [], []

    def wrap(identifier, title, body, own_group=None):
        nonlocal group
        attrs = f' id="{html.escape(identifier, quote=True)}" data-reader-chapter=""'
        # The label on the section wins over the marker's: it is the nearer one.
        opened = own_group or group
        if opened:
            attrs += f' data-reader-group="{html.escape(opened, quote=True)}"'
        group = None  # A group heading appears once in the navigation rail.
        chapters.append('<section class="card reader-adapted"' + attrs + '>\n' + body + '\n</section>\n')
        entries.append([title, "#" + identifier])

    # Text before the first chapter is never hidden. It joins the first chapter, after that chapter's
    # heading: as a chapter of its own it was a thin card of text alone. The block keeps the id such a
    # chapter had, and says how many words it holds unless the page keeps it on purpose or is a record.
    # A page without any chapter keeps its text as its one chapter. Only the redundant page-title heading
    # moves into About beside the shared header.
    meaningful = re.sub(r"<!--[\s\S]*?-->", "", introduction).strip()
    joined = ""
    # An opening with a slide face of its own is a built chapter and stays one: joined, its face would no
    # longer open a chapter, and the first chapter could hold two.
    faced = any("data-slide-face" in node.attrs for root in roots if root.start < first for node in root.descendants())
    if meaningful and boundaries and not faced:
        text = re.sub(r"<[^>]+>", " ", re.sub(r"<(script|style)\b[\s\S]*?</\1>", " ", meaningful))
        words = len(html.unescape(text).split())
        mark = (' data-reader-opening-kept=""' if opening == "keep" else
                f' data-reader-opening="{words}"' if opening == "warn" and words else "")
        joined = (f'<div class="reader-opening" id="{html.escape(intro_id, quote=True)}"{mark}>\n'
                  + introduction.strip() + "\n</div>\n")
    elif meaningful:
        intro_label = next((text for text, href in toc if href == "#top"), "Introduction")
        wrap(intro_id, intro_label,
             '<h2 data-reader-generated="">' + html.escape(intro_label) + '</h2>\n' + introduction)
    else:
        chapters.append(introduction)
    for i, (start, anchor, title, join, own_group) in enumerate(boundaries):
        end = boundaries[i + 1][0] if i + 1 < len(boundaries) else len(content)
        body = content[start:end]
        moved = len(joined) if i == 0 else 0  # the opening goes into the first chapter and shifts what follows it
        if moved:
            body = body[:join - start] + joined + body[join - start:]
        # Transfer the original public anchor to its containing chapter. Keep
        # the inner element, heading, all other attributes and relative paths.
        aliases = [node for root in roots for node in root.descendants()
                   if start <= node.start < end and node.attrs.get("id") == anchor.attrs["id"]]
        for node in reversed(aliases):
            shift = moved if node.start >= join else 0
            a, b = node.start - start + shift, node.opening_end - start + shift
            opening = re.sub(r'\s+id=("[^"]*"|\x27[^\x27]*\x27)', "", body[a:b], count=1)
            body = body[:a] + opening + body[b:]
        if own_group:
            # The chapter around the section carries the label now; one element owns it.
            body = _without_attribute(body, "data-reader-group")
        wrap(anchor.attrs["id"], title, body, own_group)
    if not entries:
        raise ValueError("No readable chapters found")
    return "".join(chapters), entries, page_title, about


def reader_page(chunks: list[tuple[str | None, str]], toc: list, title: str, toolbar: str, *, opening: str = "warn",
                reader_title: str | None = None, unit: str | None = None):
    sections, entries, titles, about = [], [], [], ""
    reserved = {identifier for _, content in chunks for identifier in re.findall(r'\bid="([^"]+)"', content)}
    for group, content in chunks:
        if not content.strip():
            continue
        markup, links, heading, own_about = _adapt_sections(content, toc, group=group, reserved_ids=reserved,
                                                            opening=opening, lift_about=not about)
        about = about or own_about
        reserved.update(href[1:] for _, href in links)
        reserved.update(re.findall(r'class="reader-opening" id="([^"]+)"', markup))  # a joined opening has no entry
        sections.append(markup)
        entries.extend(links)
        if heading:
            titles.append(heading)
    public = {href for _, href in entries}
    # Keep subchapter navigation and any legacy aliases alongside generated
    # chapter links. The controller puts each under its containing chapter.
    entries.extend([text if text.startswith("-") else "-" + text, href]
                   for text, href in toc if href not in public and href != "#top")
    if about:
        # The page wrote its own About box. A page title outside it joins it, after its summary.
        summary = re.search(r"</summary\s*>", about)
        cut = summary.end() if summary else about.index(">") + 1
        overview = about[:cut] + "".join("\n" + heading for heading in titles) + about[cut:] + "\n"
    else:
        overview = ('<details class="topic-overview" open>\n'
                    '<summary data-reader-generated="">' + html.escape(title) + ' · About this page</summary>\n'
                    + "\n".join(titles) + '\n</details>\n')
    config = ('<div hidden data-reader-adapted="" data-reader-title="' + html.escape(reader_title or title, quote=True) + '"'
              + (' data-reader-unit="section"' if unit == "section" else "") + '></div>\n')
    return config + overview + toolbar + "\n".join(sections), entries
