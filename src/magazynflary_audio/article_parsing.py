import dataclasses
import enum
import re
import typing
from collections.abc import Sequence

from markdown_it import MarkdownIt
from markdown_it.token import Token

from magazynflary_audio.markdown_frontmatter import required_string, required_strings, split_front_matter
from magazynflary_audio.types import (
    ArticleParser,
    CleanText,
    MarkdownText,
    ParsedArticle,
    ParsedArticleSection,
    ParserError,
)

PULLQUOTE_OPEN_RE = re.compile(r"^\s*\{\{<\s*pullquote\s*>\}\}\s*$")
PULLQUOTE_CLOSE_RE = re.compile(r"^\s*\{\{<\s*/pullquote\s*>\}\}\s*$")
SECTION_HEADER_TAG = "h2"
TEXT_INLINE_TOKENS = {"text"}
SPACE_INLINE_TOKENS = {"softbreak", "hardbreak"}
IGNORED_INLINE_TOKENS = {"strong_open", "strong_close", "em_open", "em_close", "link_open", "link_close"}
IMAGE_INLINE_TOKENS = {"image"}
"""Read as their alt text, which is the token's own children; the title and the address are attributes, never read"""
ALT_TEXT_INLINE_TOKENS = {"text_special"}
"""A backslash escape or an entity, its content the character it stands for; markdown-it turns it into "text"
everywhere but inside an alt text"""
CARET_LABEL_RE = re.compile(r"\^[^\s\]]+")
"""Label of a Markdown footnote, like ^1 in [^1]: one or more characters without whitespace and without ]"""
FOOTNOTE_MARKER_RE = re.compile(rf"\s*\[{CARET_LABEL_RE.pattern}\]")
"""A Markdown footnote marker like [^12] in the text of a block, with any whitespace before it; never read"""
FOOTNOTE_TEXT_RE = re.compile(rf"\[{CARET_LABEL_RE.pattern}\]:")
"""Start of the text of a paragraph that is a Markdown footnote's text, like "[^12]: Some book, p. 7"; never read,
with the lines after it in the same paragraph"""
HAND_TYPED_FOOTNOTE_TEXT_RE = re.compile(r"\[(?P<number>[0-9]{1,3})\]:")
"""Start of the text of a paragraph that is a footnote's text typed by hand, like "[12]: Some book"; refused"""


class BlockKind(enum.Enum):
    """Kind of a top-level markdown block, the value is markdown-it token type prefix"""

    PARAGRAPH = "paragraph"
    HEADING = "heading"


@dataclasses.dataclass(frozen=True, slots=True)
class Block:
    """Top-level markdown block"""

    kind: BlockKind
    inline: Token
    """Inline token holding the block's content"""


@dataclasses.dataclass(frozen=True, slots=True)
class Body:
    intro_paragraphs: list[CleanText]
    sections: list[ParsedArticleSection]


class NotRead(enum.Enum):
    """Why a block gives no text to read"""

    FOOTNOTE_TEXT = enum.auto()
    """The block is the text of a footnote: it starts with a footnote marker and a colon"""

    NOTHING_TO_READ = enum.auto()
    """The block holds only images without alt text and footnote markers (and content without text)"""


@dataclasses.dataclass(slots=True)
class SectionDraft:
    """Section while the body is parsed"""

    header: CleanText
    paragraphs: list[CleanText] = dataclasses.field(default_factory=list)
    has_footnote_text: bool = False
    has_paragraph_with_nothing_to_read: bool = False


class ArticleParserImpl(ArticleParser):
    def __init__(self) -> None:
        self._markdown = MarkdownIt("commonmark")

    def parse_article_markdown(self, article_markdown: MarkdownText) -> ParsedArticle:
        front_matter, body_markdown = split_front_matter(article_markdown)
        tokens = self._markdown.parse(_remove_pullquote_markers(body_markdown))
        body = _parse_body(tokens)
        return ParsedArticle(
            author_slugs=required_strings(front_matter, "author"),
            title=_clean(required_string(front_matter, "title")),
            intro_paragraphs=body.intro_paragraphs,
            sections=body.sections,
        )


def _remove_pullquote_markers(body: MarkdownText) -> MarkdownText:
    """Removes pullquote markers; without blank lines around it, the pullquote joins the surrounding paragraph"""
    in_lines = body.splitlines()
    out_lines = []
    in_pullquote = False
    for i, line in enumerate(in_lines):
        if PULLQUOTE_OPEN_RE.match(line):
            if in_pullquote:
                raise ParserError(f"Nested pullquote in line {i + 1} of the body")
            in_pullquote = True
        elif PULLQUOTE_CLOSE_RE.match(line):
            if not in_pullquote:
                raise ParserError(f"Unopened pullquote closed in line {i + 1} of the body")
            in_pullquote = False
        elif "{{" in line or "}}" in line:
            raise ParserError(f"Unsupported shortcode in line {i + 1} of the body: {line!r}")
        else:
            out_lines.append(line)
    if in_pullquote:
        raise ParserError("Pullquote is not closed")
    return "\n".join(out_lines)


def _parse_body(tokens: Sequence[Token]) -> Body:
    intro_paragraphs: list[CleanText] = []
    drafts: list[SectionDraft] = []
    for block in _blocks(tokens):
        clean_text = _inline_text(block.inline)
        match block.kind:
            case BlockKind.HEADING:
                if clean_text is NotRead.FOOTNOTE_TEXT:
                    raise ParserError(f"Section header is a footnote text: {block.inline.content!r}")
                if clean_text is NotRead.NOTHING_TO_READ:
                    raise ParserError(f"Section header has no text to read: {block.inline.content!r}")
                drafts.append(SectionDraft(header=clean_text))
            case BlockKind.PARAGRAPH:
                draft = drafts[-1] if drafts else None
                if clean_text is NotRead.FOOTNOTE_TEXT:
                    if draft:
                        draft.has_footnote_text = True
                elif clean_text is NotRead.NOTHING_TO_READ:
                    if draft:
                        draft.has_paragraph_with_nothing_to_read = True
                else:
                    (draft.paragraphs if draft else intro_paragraphs).append(clean_text)
            case _:
                typing.assert_never(block.kind)

    sections: list[ParsedArticleSection] = []
    for draft in drafts:
        if draft.paragraphs:
            sections.append(ParsedArticleSection(draft.header, draft.paragraphs))
        elif not draft.has_footnote_text or draft.has_paragraph_with_nothing_to_read:
            raise ParserError(f"Section {draft.header!r} has no paragraphs")
        # else all paragraphs of the section were footnote texts: it is not read, with its header
    if not intro_paragraphs and not sections:
        raise ParserError("Article body is empty")
    return Body(intro_paragraphs=intro_paragraphs, sections=sections)


def _blocks(tokens: Sequence[Token]) -> list[Block]:
    """Returns each top-level block, raising on unsupported blocks; blockquote paragraphs are normal paragraphs"""
    blocks: list[Block] = []
    in_blockquote = False
    i = 0
    while i < len(tokens):
        opening = tokens[i]
        line = opening.map[0] + 1 if opening.map else "?"
        if opening.type == "blockquote_open" and not in_blockquote:
            in_blockquote = True
            i += 1
            continue
        elif opening.type == "blockquote_close" and in_blockquote:
            in_blockquote = False
            i += 1
            continue
        elif opening.type == "paragraph_open":
            kind = BlockKind.PARAGRAPH
        elif opening.type == "heading_open" and opening.tag == SECTION_HEADER_TAG and not in_blockquote:
            kind = BlockKind.HEADING
        else:
            where = " inside blockquote" if in_blockquote else ""
            raise ParserError(f"Unsupported element {opening.type!r} ({opening.tag}){where} in line {line} of the body")
        if i + 2 >= len(tokens) or tokens[i + 1].type != "inline" or tokens[i + 2].type != f"{kind.value}_close":
            raise ParserError(f"Unexpected token structure of {kind.value}")
        blocks.append(Block(kind=kind, inline=tokens[i + 1]))
        i += 3
    if in_blockquote:
        raise ParserError("Blockquote is not closed")
    return blocks


def _inline_text(inline: Token) -> CleanText | NotRead:
    """Returns the text of a block, each image read as its alt text between spaces, without footnote markers

    Footnotes are found in the whole text of the block, alt texts included. A block with nothing to read that holds
    an image (one without alt text) or a footnote marker is not refused with "Empty text" - a known limit: also when
    it holds other content without text.
    """
    children = inline.children or []
    text_with_footnotes = _clean(_children_text(children, inline.content))
    if FOOTNOTE_TEXT_RE.match(text_with_footnotes):
        return NotRead.FOOTNOTE_TEXT
    if hand_typed := HAND_TYPED_FOOTNOTE_TEXT_RE.match(text_with_footnotes):
        raise ParserError(
            f"Footnote text typed by hand in {inline.content!r}: "
            f"write it as a Markdown footnote [^{hand_typed['number']}]: ..."
        )
    text = _clean(FOOTNOTE_MARKER_RE.sub("", text_with_footnotes))
    if text:
        return text
    if text_with_footnotes or any(child.type in IMAGE_INLINE_TOKENS for child in children):
        return NotRead.NOTHING_TO_READ
    raise ParserError(f"Empty text in {inline.content!r}")


def _children_text(children: Sequence[Token], block_content: str, *, in_alt: bool = False) -> str:
    parts: list[str] = []
    skip_to = 0
    for i, child in enumerate(children):
        if i < skip_to:
            continue
        if (
            child.type == "link_open"
            and i + 2 < len(children)
            and children[i + 1].type in TEXT_INLINE_TOKENS
            and CARET_LABEL_RE.fullmatch(children[i + 1].content)
            and children[i + 2].type == "link_close"
        ):
            # A footnote marker [^1] that CommonMark made a link (its footnote text is a link reference definition)
            parts.append(f"[{children[i + 1].content}]")
            skip_to = i + 3
        elif child.type in TEXT_INLINE_TOKENS or (in_alt and child.type in ALT_TEXT_INLINE_TOKENS):
            parts.append(child.content)
        elif child.type in SPACE_INLINE_TOKENS:
            parts.append(" ")
        elif child.type in IMAGE_INLINE_TOKENS:
            alt = _children_text(child.children or [], block_content, in_alt=True)
            if alt.strip():
                parts.append(f" {alt} ")
        elif child.type not in IGNORED_INLINE_TOKENS:
            raise ParserError(f"Unsupported inline markdown element {child.type!r} in {block_content!r}")
    return "".join(parts)


def _clean(text: str) -> CleanText:
    return " ".join(text.split())
