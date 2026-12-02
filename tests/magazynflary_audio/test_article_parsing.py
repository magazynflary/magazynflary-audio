import dataclasses
import re
from typing import NamedTuple

import pytest

from magazynflary_audio.article_parsing import ArticleParserImpl
from magazynflary_audio.types import ArticleParser, MarkdownText, ParsedArticle, ParsedArticleSection, ParserError


class ParsingTestCase(NamedTuple):
    markdown: MarkdownText
    expected: ParsedArticle


TEST_CASE_LEAD = ParsingTestCase(
    markdown="""
---
edition: 2020-2
author: żelisław-wój
title: "Lorem Ipsum"
date: 2020-09-01T20:00:00
draft: false
tags:
  - foo
  - bar
image: images/uploads/lorem_ipsum.jpg
image_focus_banner: 50% 50%
image_focus_card: 52% 50%
image_credit_author: ewa-uważna
description: Co jeżeli
  Lorem Ipsum ma sens
noindex: false
---

**Lorem ipsum dolor sit amet consectetur adipiscing elit. Quisque faucibus ex sapien vitae pellentesque sem placerat.**

In id cursus mi pretium tellus duis convallis. Tempus leo eu aenean sed diam urna tempor.
Pulvinar vivamus fringilla lacus nec metus bibendum egestas.

Iaculis massa nisl malesuada lacinia integer nunc posuere. Ut hendrerit semper vel class aptent taciti sociosqu.

## Ad litora torquent per conubia nostra inceptos himenaeos.

Maecenas vitae vehicula velit, a *bibendum metus*. Suspendisse mattis dui ac metus consectetur iaculis.
Nunc vulputate vel odio ut accumsan. Maecenas quis lorem sed purus placerat luctus.

{{< pullquote >}}
Curabitur at urna dictum, dictum odio eget, tempus arcu. Maecenas luctus risus non sapien gravida,
eget aliquet elit congue. Aliquam in velit id enim vestibulum maximus. Aliquam pellentesque accumsan vestibulum.
Curabitur auctor fermentum magna, nec tempus dolor venenatis eu.
{{< /pullquote >}}

Aenean ac lorem ex. Donec mattis tortor quis posuere suscipit. Curabitur **semper** tincidunt diam a vestibulum.
Nullam rutrum nisl ut pharetra convallis.

Fusce facilisis, nunc rhoncus tristique porta, ex dolor elementum nunc, et elementum arcu ligula quis ante.
Morbi mauris urna, maximus sed ligula eu, fringilla elementum odio. Nulla facilisi.

## Mauris non nunc blandit, commodo mauris sit amet, blandit odio.

Cras a dolor justo. Ut interdum pulvinar nibh ac porta.
Vestibulum ante ipsum primis in faucibus orci luctus et ultrices posuere cubilia curae;
Praesent pretium molestie mauris [in interdum](https://lipsum.com/).
""",
    expected=ParsedArticle(
        author_slugs=["żelisław-wój"],
        title="Lorem Ipsum",
        intro_paragraphs=[
            (
                "Lorem ipsum dolor sit amet consectetur adipiscing elit. "
                "Quisque faucibus ex sapien vitae pellentesque sem placerat."
            ),
            (
                "In id cursus mi pretium tellus duis convallis. "
                "Tempus leo eu aenean sed diam urna tempor. "
                "Pulvinar vivamus fringilla lacus nec metus bibendum egestas."
            ),
            (
                "Iaculis massa nisl malesuada lacinia integer nunc posuere. "
                "Ut hendrerit semper vel class aptent taciti sociosqu."
            ),
        ],
        sections=[
            ParsedArticleSection(
                header="Ad litora torquent per conubia nostra inceptos himenaeos.",
                paragraphs=[
                    (
                        "Maecenas vitae vehicula velit, a bibendum metus. "
                        "Suspendisse mattis dui ac metus consectetur iaculis. "
                        "Nunc vulputate vel odio ut accumsan. "
                        "Maecenas quis lorem sed purus placerat luctus."
                    ),
                    (
                        "Curabitur at urna dictum, dictum odio eget, tempus arcu. "
                        "Maecenas luctus risus non sapien gravida, eget aliquet elit congue. "
                        "Aliquam in velit id enim vestibulum maximus. "
                        "Aliquam pellentesque accumsan vestibulum. "
                        "Curabitur auctor fermentum magna, nec tempus dolor venenatis eu."
                    ),
                    (
                        "Aenean ac lorem ex. Donec mattis tortor quis posuere suscipit. "
                        "Curabitur semper tincidunt diam a vestibulum. "
                        "Nullam rutrum nisl ut pharetra convallis."
                    ),
                    (
                        "Fusce facilisis, nunc rhoncus tristique porta, "
                        "ex dolor elementum nunc, et elementum arcu ligula quis ante. "
                        "Morbi mauris urna, maximus sed ligula eu, fringilla elementum odio. "
                        "Nulla facilisi."
                    ),
                ],
            ),
            ParsedArticleSection(
                header="Mauris non nunc blandit, commodo mauris sit amet, blandit odio.",
                paragraphs=[
                    (
                        "Cras a dolor justo. Ut interdum pulvinar nibh ac porta. "
                        "Vestibulum ante ipsum primis in faucibus orci luctus et ultrices "
                        "posuere cubilia curae; Praesent pretium molestie mauris in interdum."
                    ),
                ],
            ),
        ],
    ),
)

TEST_CASE_NO_LEAD = ParsingTestCase(
    markdown="""
---
author: żelisław-wój
title: "Dolor Sit Amet"
---

Lorem ipsum dolor sit amet consectetur adipiscing elit.
Quisque faucibus ex sapien vitae pellentesque sem placerat.

In id cursus mi pretium tellus duis convallis. Tempus leo eu aenean sed diam urna tempor.

## Ad litora torquent per conubia nostra inceptos himenaeos.

Maecenas vitae vehicula velit, a *bibendum metus*. Suspendisse mattis dui ac metus consectetur iaculis.

{{< pullquote >}}
Curabitur at urna dictum, dictum odio eget, tempus arcu.
{{< /pullquote >}}

Aenean ac lorem ex. Donec mattis tortor quis posuere suscipit.
""",
    expected=ParsedArticle(
        author_slugs=["żelisław-wój"],
        title="Dolor Sit Amet",
        intro_paragraphs=[
            (
                "Lorem ipsum dolor sit amet consectetur adipiscing elit. "
                "Quisque faucibus ex sapien vitae pellentesque sem placerat."
            ),
            ("In id cursus mi pretium tellus duis convallis. Tempus leo eu aenean sed diam urna tempor."),
        ],
        sections=[
            ParsedArticleSection(
                header="Ad litora torquent per conubia nostra inceptos himenaeos.",
                paragraphs=[
                    (
                        "Maecenas vitae vehicula velit, a bibendum metus. "
                        "Suspendisse mattis dui ac metus consectetur iaculis."
                    ),
                    ("Curabitur at urna dictum, dictum odio eget, tempus arcu."),
                    ("Aenean ac lorem ex. Donec mattis tortor quis posuere suscipit."),
                ],
            ),
        ],
    ),
)

TEST_CASE_HEADER_FIRST = ParsingTestCase(
    markdown="""
---
author: ewa-uważna
title: Consectetur Adipiscing
---

## Ad litora torquent per conubia nostra inceptos himenaeos.

Maecenas vitae vehicula velit, a bibendum metus.
Nunc vulputate vel odio ut accumsan.

## Mauris non nunc blandit, commodo mauris sit amet, blandit odio.

Cras a dolor justo. Ut interdum pulvinar nibh ac porta.

Praesent pretium molestie mauris [in interdum](https://lipsum.com/).
""",
    expected=ParsedArticle(
        author_slugs=["ewa-uważna"],
        title="Consectetur Adipiscing",
        intro_paragraphs=[],
        sections=[
            ParsedArticleSection(
                header="Ad litora torquent per conubia nostra inceptos himenaeos.",
                paragraphs=[
                    ("Maecenas vitae vehicula velit, a bibendum metus. Nunc vulputate vel odio ut accumsan."),
                ],
            ),
            ParsedArticleSection(
                header="Mauris non nunc blandit, commodo mauris sit amet, blandit odio.",
                paragraphs=[
                    ("Cras a dolor justo. Ut interdum pulvinar nibh ac porta."),
                    ("Praesent pretium molestie mauris in interdum."),
                ],
            ),
        ],
    ),
)

TEST_CASE_BLOCKQUOTE = ParsingTestCase(
    markdown="""
---
author: żelisław-wój
title: "Quisque Faucibus"
---

Lorem ipsum dolor sit amet consectetur adipiscing elit.

> **Lorem:** Quisque faucibus ex sapien vitae pellentesque. \\[...] Sem placerat
> in id cursus mi pretium tellus duis convallis.

Tempus leo eu aenean sed diam urna tempor.

## Ad litora torquent per conubia nostra inceptos himenaeos.

> Maecenas vitae vehicula velit, a *bibendum metus*.
>
> Suspendisse mattis dui ac metus consectetur iaculis.

(Lorem, 1987, s. 277)
""",
    expected=ParsedArticle(
        author_slugs=["żelisław-wój"],
        title="Quisque Faucibus",
        intro_paragraphs=[
            "Lorem ipsum dolor sit amet consectetur adipiscing elit.",
            (
                "Lorem: Quisque faucibus ex sapien vitae pellentesque. [...] Sem placerat "
                "in id cursus mi pretium tellus duis convallis."
            ),
            "Tempus leo eu aenean sed diam urna tempor.",
        ],
        sections=[
            ParsedArticleSection(
                header="Ad litora torquent per conubia nostra inceptos himenaeos.",
                paragraphs=[
                    "Maecenas vitae vehicula velit, a bibendum metus.",
                    "Suspendisse mattis dui ac metus consectetur iaculis.",
                    "(Lorem, 1987, s. 277)",
                ],
            ),
        ],
    ),
)


TEST_CASE_PULLQUOTE_MID_SENTENCE = ParsingTestCase(
    markdown="""
---
author: żelisław-wój
title: "Pellentesque Sem"
---

Lorem ipsum dolor sit amet consectetur adipiscing elit.

{{< pullquote >}}
Quisque faucibus ex sapien vitae pellentesque sem placerat
{{< /pullquote >}}
in id cursus mi pretium tellus duis convallis.

## Ad litora torquent per conubia nostra inceptos himenaeos.

Maecenas vitae vehicula velit,
{{< pullquote >}}
a bibendum metus suspendisse mattis dui
{{< /pullquote >}}
ac metus consectetur iaculis.
""",
    expected=ParsedArticle(
        author_slugs=["żelisław-wój"],
        title="Pellentesque Sem",
        intro_paragraphs=[
            "Lorem ipsum dolor sit amet consectetur adipiscing elit.",
            (
                "Quisque faucibus ex sapien vitae pellentesque sem placerat "
                "in id cursus mi pretium tellus duis convallis."
            ),
        ],
        sections=[
            ParsedArticleSection(
                header="Ad litora torquent per conubia nostra inceptos himenaeos.",
                paragraphs=[
                    (
                        "Maecenas vitae vehicula velit, "
                        "a bibendum metus suspendisse mattis dui "
                        "ac metus consectetur iaculis."
                    ),
                ],
            ),
        ],
    ),
)

TEST_CASES = {
    "lead": TEST_CASE_LEAD,
    "no-lead": TEST_CASE_NO_LEAD,
    "header-first": TEST_CASE_HEADER_FIRST,
    "blockquote": TEST_CASE_BLOCKQUOTE,
    "pullquote-mid-sentence": TEST_CASE_PULLQUOTE_MID_SENTENCE,
    "multiple-authors": ParsingTestCase(
        markdown=TEST_CASE_LEAD.markdown.replace(
            "author: żelisław-wój\n", "author:\n  - żelisław-wój\n  - ' ewa-uważna '\n", 1
        ),
        expected=dataclasses.replace(TEST_CASE_LEAD.expected, author_slugs=["żelisław-wój", "ewa-uważna"]),
    ),
    "single-author-in-list": ParsingTestCase(
        markdown=TEST_CASE_LEAD.markdown.replace("author: żelisław-wój\n", "author: [żelisław-wój]\n", 1),
        expected=TEST_CASE_LEAD.expected,
    ),
}

ARTICLE_PARSER_IMPLEMENTATIONS: list[type[ArticleParser]] = [ArticleParserImpl]


@pytest.fixture(params=ARTICLE_PARSER_IMPLEMENTATIONS, ids=lambda cls: cls.__name__)
def parser(request: pytest.FixtureRequest) -> ArticleParser:
    parser: ArticleParser = request.param()
    return parser


@pytest.mark.parametrize("test_case", TEST_CASES.values(), ids=TEST_CASES.keys())
def test_parse_article(parser: ArticleParser, test_case: ParsingTestCase) -> None:
    assert parser.parse_article_markdown(test_case.markdown) == test_case.expected


@pytest.mark.parametrize(
    "article_markdown",
    [
        pytest.param("", id="empty"),
        pytest.param(TEST_CASE_LEAD.markdown.split("---", 2)[2], id="no-front-matter"),
        pytest.param(TEST_CASE_LEAD.markdown.rsplit("---", 1)[0] + "---\n", id="empty-body"),
        pytest.param(TEST_CASE_LEAD.markdown.replace("\n---\n\n", "\n\n", 1), id="unclosed-front-matter"),
        pytest.param(TEST_CASE_LEAD.markdown.replace('title: "Lorem Ipsum"\n', ""), id="no-title"),
        pytest.param(TEST_CASE_LEAD.markdown.replace("author: żelisław-wój\n", ""), id="no-author"),
        pytest.param(TEST_CASE_LEAD.markdown.replace("author: żelisław-wój\n", "author: ' '\n"), id="blank-author"),
        pytest.param(TEST_CASE_LEAD.markdown.replace("author: żelisław-wój\n", "author: []\n"), id="empty-authors"),
        pytest.param(
            TEST_CASE_LEAD.markdown.replace("author: żelisław-wój\n", "author: [żelisław-wój, 123]\n"),
            id="non-string-author",
        ),
        pytest.param(
            TEST_CASE_LEAD.markdown.replace("author: żelisław-wój\n", "author: [żelisław-wój, '']\n"),
            id="blank-author-in-list",
        ),
        pytest.param(TEST_CASE_LEAD.markdown.replace("author: żelisław-wój\n", "author: 123\n"), id="author-number"),
        pytest.param(TEST_CASE_LEAD.markdown + "\n> ## Lorem\n", id="header-in-blockquote"),
        pytest.param(TEST_CASE_LEAD.markdown + "\n> > Lorem\n", id="nested-blockquote"),
        pytest.param(TEST_CASE_LEAD.markdown + "\n> - Lorem\n", id="list-in-blockquote"),
    ],
)
def test_parse_article_invalid(parser: ArticleParser, article_markdown: str) -> None:
    with pytest.raises(ParserError):
        parser.parse_article_markdown(article_markdown)


IMAGE_ARTICLE_FRONT_MATTER = """
---
author: ewa-uważna
title: Tempus Leo
---

"""


class Image(NamedTuple):
    markdown: str

    replacement: str
    """What stands in its place, with a space on each side, in the same Markdown without images: the alt text as
    written (inside the link or the emphasis that wraps the image); nothing at all when the image has no alt text"""


FIRST_ALT = "Tabula prima (12 lorem): dolor 34%, sit 66%. Fons: amet"
MARKED_ALT = "Tabula *sexta* **cum** [nexu](https://example.com/nexus)  et \\[spatiis\\] &amp; signis"

IMAGES = {
    "image": Image(f"![{FIRST_ALT}](images/uploads/imago.jpg)", FIRST_ALT),
    "titled": Image('![Tabula secunda](images/uploads/imago.jpg "TITULUS ipsum")', "Tabula secunda"),
    "linked": Image(
        "[![Tabula tertia](images/uploads/imago.jpg)](https://example.com/nexus)",
        "[Tabula tertia](https://example.com/nexus)",
    ),
    "emphasised": Image("*![Tabula quarta](images/uploads/imago.jpg)*", "*Tabula quarta*"),
    "reference": Image("![Tabula quinta][imago]", "Tabula quinta"),
    "marked": Image(f"![{MARKED_ALT}](images/uploads/imago.jpg)", MARKED_ALT),
    "two_lines": Image(
        "![Tabula septima\nin duabus lineis](images/uploads/imago.jpg)", "Tabula septima\nin duabus lineis"
    ),
    "nested": Image(
        "![Tabula ![octava](images/uploads/imago.jpg) interna](images/uploads/imago.jpg)", "Tabula octava interna"
    ),
    "no_alt": Image("![](images/uploads/imago.jpg)", ""),
    "titled_no_alt": Image('![](images/uploads/imago.jpg "TITULUS ipsum")', ""),
    "linked_no_alt": Image("[![](images/uploads/imago.jpg)](https://example.com/nexus)", ""),
    "emphasised_no_alt": Image("*![](images/uploads/imago.jpg)*", ""),
    "blank_alt": Image("![ ](images/uploads/imago.jpg)", ""),
}
"""Images by placeholder name"""

NEVER_READ = ["TITULUS", "imago", "uploads", "nexus", "![", "]("]
"""Pieces of the titles and addresses in IMAGES, and of the image syntax itself"""


class ImageTestCase(NamedTuple):
    body: str
    """Body of the article with placeholders named as in IMAGES"""

    intro_paragraphs: list[str]
    sections: list[ParsedArticleSection]


IMAGE_TEST_CASES = {
    "only-image-paragraph": ImageTestCase(
        body="Lorem ipsum dolor sit amet.\n\n{image}\n\nConsectetur adipiscing elit.\n",
        intro_paragraphs=["Lorem ipsum dolor sit amet.", FIRST_ALT, "Consectetur adipiscing elit."],
        sections=[],
    ),
    "only-images-paragraph": ImageTestCase(
        body="Lorem ipsum.\n\n{image} {titled}  \n{linked}\n\nDolor sit amet.\n",
        intro_paragraphs=["Lorem ipsum.", f"{FIRST_ALT} Tabula secunda Tabula tertia", "Dolor sit amet."],
        sections=[],
    ),
    "only-emphasised-image-paragraph": ImageTestCase(
        body="Lorem ipsum.\n\n{emphasised}\n\nDolor sit amet.\n",
        intro_paragraphs=["Lorem ipsum.", "Tabula quarta", "Dolor sit amet."],
        sections=[],
    ),
    "image-mid-sentence": ImageTestCase(
        body="Lorem ipsum {titled} dolor sit amet.\n",
        intro_paragraphs=["Lorem ipsum Tabula secunda dolor sit amet."],
        sections=[],
    ),
    "image-at-start-and-at-end": ImageTestCase(
        body="{titled} Lorem ipsum dolor.\n\nSit amet consectetur {image}\n",
        intro_paragraphs=["Tabula secunda Lorem ipsum dolor.", f"Sit amet consectetur {FIRST_ALT}"],
        sections=[],
    ),
    "image-next-to-punctuation": ImageTestCase(
        body="Lorem ipsum{titled}, dolor ({linked}) sit amet.\n",
        intro_paragraphs=["Lorem ipsum Tabula secunda , dolor ( Tabula tertia ) sit amet."],
        sections=[],
    ),
    "image-glued-between-words": ImageTestCase(
        body="Lorem.{titled}Dolor sit{image}amet.\n\n{titled}{linked}\n",
        intro_paragraphs=[f"Lorem. Tabula secunda Dolor sit {FIRST_ALT} amet.", "Tabula secunda Tabula tertia"],
        sections=[],
    ),
    "image-without-alt-glued-between-words": ImageTestCase(
        body="Lorem.{no_alt}Dolor sit{blank_alt}amet.\n",
        intro_paragraphs=["Lorem.Dolor sitamet."],
        sections=[],
    ),
    "pullquote-of-image": ImageTestCase(
        body="Lorem ipsum.\n\n{{{{< pullquote >}}}}\n{image}\n{{{{< /pullquote >}}}}\n\nDolor sit amet.\n",
        intro_paragraphs=["Lorem ipsum.", FIRST_ALT, "Dolor sit amet."],
        sections=[],
    ),
    "pullquote-of-image-inside-paragraph": ImageTestCase(
        body="Lorem ipsum\n{{{{< pullquote >}}}}\n{titled}\n{{{{< /pullquote >}}}}\ndolor sit amet.\n",
        intro_paragraphs=["Lorem ipsum Tabula secunda dolor sit amet."],
        sections=[],
    ),
    "pullquote-of-image-without-alt": ImageTestCase(
        body="Lorem ipsum.\n\n{{{{< pullquote >}}}}\n{no_alt}\n{{{{< /pullquote >}}}}\n\nDolor sit amet.\n",
        intro_paragraphs=["Lorem ipsum.", "Dolor sit amet."],
        sections=[],
    ),
    "linked-image": ImageTestCase(
        body="Lorem ipsum {linked} dolor.\n\n{linked}\n\nSit amet.\n",
        intro_paragraphs=["Lorem ipsum Tabula tertia dolor.", "Tabula tertia", "Sit amet."],
        sections=[],
    ),
    "image-inside-link-text-and-emphasis": ImageTestCase(
        body="Lorem [ipsum {titled} dolor](https://example.com/nexus) sit *amet {titled} consectetur* elit.\n",
        intro_paragraphs=["Lorem ipsum Tabula secunda dolor sit amet Tabula secunda consectetur elit."],
        sections=[],
    ),
    "reference-image": ImageTestCase(
        body='Lorem ipsum {reference} dolor.\n\n{reference}\n\n[imago]: images/uploads/imago.jpg "TITULUS ipsum"\n',
        intro_paragraphs=["Lorem ipsum Tabula quinta dolor.", "Tabula quinta"],
        sections=[],
    ),
    "markup-in-alt": ImageTestCase(
        body="Lorem ipsum.\n\n{marked}\n\nDolor {marked} sit.\n",
        intro_paragraphs=[
            "Lorem ipsum.",
            "Tabula sexta cum nexu et [spatiis] & signis",
            "Dolor Tabula sexta cum nexu et [spatiis] & signis sit.",
        ],
        sections=[],
    ),
    "alt-in-two-lines": ImageTestCase(
        body="Lorem ipsum.\n\n{two_lines}\n",
        intro_paragraphs=["Lorem ipsum.", "Tabula septima in duabus lineis"],
        sections=[],
    ),
    "image-in-alt": ImageTestCase(
        body="Lorem {nested} ipsum.\n",
        intro_paragraphs=["Lorem Tabula octava interna ipsum."],
        sections=[],
    ),
    "image-on-its-own-line": ImageTestCase(
        body="Lorem ipsum\n{image}\ndolor sit amet,\n{linked}  \nconsectetur.\n",
        intro_paragraphs=[f"Lorem ipsum {FIRST_ALT} dolor sit amet, Tabula tertia consectetur."],
        sections=[],
    ),
    "blockquote": ImageTestCase(
        body=(
            "Lorem ipsum.\n\n"
            "> {image}\n>\n> Dolor sit {titled} amet.\n>\n> {linked}\n\n"
            "> {no_alt}\n\n"
            "Consectetur adipiscing.\n"
        ),
        intro_paragraphs=[
            "Lorem ipsum.",
            FIRST_ALT,
            "Dolor sit Tabula secunda amet.",
            "Tabula tertia",
            "Consectetur adipiscing.",
        ],
        sections=[],
    ),
    "sections": ImageTestCase(
        body=(
            "Lorem ipsum.\n\n"
            "## Dolor {titled} sit\n\n{image}\n\n"
            "## {linked}\n\nElit {titled} sed.\n\n"
            "## {emphasised}\n\n{reference}\n\n"
            '[imago]: images/uploads/imago.jpg "TITULUS ipsum"\n'
        ),
        intro_paragraphs=["Lorem ipsum."],
        sections=[
            ParsedArticleSection(header="Dolor Tabula secunda sit", paragraphs=[FIRST_ALT]),
            ParsedArticleSection(header="Tabula tertia", paragraphs=["Elit Tabula secunda sed."]),
            ParsedArticleSection(header="Tabula quarta", paragraphs=["Tabula quinta"]),
        ],
    ),
    "only-images-without-alt-paragraphs": ImageTestCase(
        body=(
            "Lorem ipsum.\n\n{no_alt}\n\n{titled_no_alt} {blank_alt}  \n{linked_no_alt}\n\n{emphasised_no_alt}\n\n"
            "Dolor sit amet.\n"
        ),
        intro_paragraphs=["Lorem ipsum.", "Dolor sit amet."],
        sections=[],
    ),
    "images-without-alt-in-text": ImageTestCase(
        body=(
            "Lorem ipsum {no_alt} dolor{titled_no_alt}, sit {linked_no_alt} amet.\n\n"
            "## Consectetur {no_alt}\n\n> {no_alt}\n>\n> Adipiscing {blank_alt} elit.\n"
        ),
        intro_paragraphs=["Lorem ipsum dolor, sit amet."],
        sections=[ParsedArticleSection(header="Consectetur", paragraphs=["Adipiscing elit."])],
    ),
    "image-without-alt-next-to-image-with-alt": ImageTestCase(
        body="{no_alt}{titled}\n\n{image} {linked_no_alt}\n",
        intro_paragraphs=["Tabula secunda", FIRST_ALT],
        sections=[],
    ),
}


def _image_article(body: str) -> MarkdownText:
    return IMAGE_ARTICLE_FRONT_MATTER + body.format(**{name: image.markdown for name, image in IMAGES.items()})


@pytest.mark.parametrize("test_case", IMAGE_TEST_CASES.values(), ids=IMAGE_TEST_CASES.keys())
def test_parse_article_reads_image_as_its_alt_text(parser: ArticleParser, test_case: ImageTestCase) -> None:
    """An image is read as its alt text, where it stands; its title and address never; without alt text it is nothing"""
    parsed = parser.parse_article_markdown(_image_article(test_case.body))

    assert parsed == ParsedArticle(
        author_slugs=["ewa-uważna"],
        title="Tempus Leo",
        intro_paragraphs=test_case.intro_paragraphs,
        sections=test_case.sections,
    )
    texts = parsed.intro_paragraphs + [text for s in parsed.sections for text in [s.header, *s.paragraphs]]
    assert [(piece, text) for text in texts for piece in NEVER_READ if piece in text] == []
    assert [text for text in texts if text != " ".join(text.split())] == []


@pytest.mark.parametrize("test_case", IMAGE_TEST_CASES.values(), ids=IMAGE_TEST_CASES.keys())
def test_parse_article_with_images_equals_article_with_images_replaced_by_alt_text(
    parser: ArticleParser, test_case: ImageTestCase
) -> None:
    """The guarantee of reading images

    The parser's result equals the unchanged parser's result on the Markdown in which every image is replaced by
    its alt text with a space on each side (an image with an empty alt: deleted, together with a wrapper or a
    paragraph that then holds nothing); nothing else is added, dropped or changed, and no other refusal is loosened.

    ("The unchanged parser" is the one that refused images: an article without images is parsed as it always was.)
    """
    without_images = IMAGE_ARTICLE_FRONT_MATTER + test_case.body.format(
        **{name: f" {image.replacement} " if image.replacement else "" for name, image in IMAGES.items()}
    )
    assert "![" not in without_images

    assert parser.parse_article_markdown(_image_article(test_case.body)) == parser.parse_article_markdown(
        without_images
    )


@pytest.mark.parametrize(
    "body",
    [
        pytest.param("Lorem ipsum\n{no_alt}\ndolor sit amet,\n{linked_no_alt}  \nconsectetur.\n", id="lines"),
        pytest.param(
            "Lorem ipsum\n{{{{< pullquote >}}}}\n{no_alt}\n{{{{< /pullquote >}}}}\ndolor sit amet, consectetur.\n",
            id="pullquote",
        ),
    ],
)
def test_parse_article_image_without_alt_on_its_own_line_does_not_split_the_paragraph(
    parser: ArticleParser, body: str
) -> None:
    """Without blank lines around it, the image is part of the paragraph, so its whole line goes"""
    parsed = parser.parse_article_markdown(_image_article(body))

    assert parsed.intro_paragraphs == ["Lorem ipsum dolor sit amet, consectetur."]


@pytest.mark.parametrize(
    "paragraph",
    [
        pytest.param("&nbsp; {no_alt}", id="blank"),
        pytest.param("[](https://example.com/nexus) {no_alt}", id="empty-link"),
        pytest.param("> {linked_no_alt} &nbsp;", id="blank-in-blockquote"),
    ],
)
def test_parse_article_drops_paragraph_of_image_without_alt_and_nothing_to_read(
    parser: ArticleParser, paragraph: str
) -> None:
    """A known limit: without the image, the paragraph is refused with `Empty text`; nothing that can be read is lost"""
    parsed = parser.parse_article_markdown(_image_article(f"Lorem ipsum.\n\n{paragraph}\n\nDolor sit amet.\n"))

    assert parsed.intro_paragraphs == ["Lorem ipsum.", "Dolor sit amet."]
    assert parsed.sections == []


@pytest.mark.parametrize(
    ("alt", "expected"),
    [
        pytest.param("1. Lorem ipsum", "1. Lorem ipsum", id="ordered-list"),
        pytest.param("- Lorem ipsum", "- Lorem ipsum", id="bullet-list"),
        pytest.param("# Lorem ipsum", "# Lorem ipsum", id="header"),
        pytest.param("> Lorem ipsum", "> Lorem ipsum", id="blockquote"),
    ],
)
def test_parse_article_alt_text_is_text_of_its_paragraph_even_if_it_starts_like_a_block(
    parser: ArticleParser, alt: str, expected: str
) -> None:
    """The alt text never becomes a list, a header or a blockquote, which it would as a line of its own"""
    parsed = parser.parse_article_markdown(
        IMAGE_ARTICLE_FRONT_MATTER + f"Dolor sit amet.\n\n![{alt}](images/uploads/imago.jpg)\n"
    )

    assert parsed.intro_paragraphs == ["Dolor sit amet.", expected]
    assert parsed.sections == []


@pytest.mark.parametrize(
    ("body", "error"),
    [
        pytest.param("{no_alt}\n", "Article body is empty", id="only-image-without-alt"),
        pytest.param(
            "{no_alt}\n\n{linked_no_alt}\n\n> {titled_no_alt}\n", "Article body is empty", id="only-images-without-alt"
        ),
        pytest.param(
            "Lorem ipsum.\n\n## Dolor\n\n{no_alt}\n\n## Sit\n\nAmet.\n",
            "Section 'Dolor' has no paragraphs",
            id="only-image-without-alt-in-section",
        ),
        pytest.param(
            "Lorem ipsum.\n\n## Dolor\n\nSit amet.\n\n## Consectetur\n\n> {linked_no_alt}\n",
            "Section 'Consectetur' has no paragraphs",
            id="only-image-without-alt-in-last-section",
        ),
        pytest.param(
            "Lorem ipsum.\n\n## {no_alt}\n\nDolor sit amet.\n",
            "Section header has no text to read: '![](images/uploads/imago.jpg)'",
            id="header-of-image-without-alt",
        ),
        pytest.param(
            "Lorem ipsum.\n\n## {blank_alt} {linked_no_alt}\n\nDolor sit amet.\n",
            "Section header has no text to read",
            id="header-of-images-without-alt",
        ),
        pytest.param(
            "Lorem ipsum.\n\n## &nbsp; {no_alt}\n\nDolor sit amet.\n",
            "Section header has no text to read: '&nbsp; ![](images/uploads/imago.jpg)'",
            id="header-of-image-without-alt-and-blank",
        ),
        pytest.param(
            "Lorem ![ipsum `dolor`](images/uploads/imago.jpg) sit.\n",
            "Unsupported inline markdown element 'code_inline'",
            id="code-in-alt",
        ),
        pytest.param(
            "Lorem ![ipsum <b>dolor</b>](images/uploads/imago.jpg) sit.\n",
            "Unsupported inline markdown element 'html_inline'",
            id="html-in-alt",
        ),
        pytest.param("Lorem ipsum.\n\n&nbsp;\n\nDolor sit amet.\n", "Empty text in '&nbsp;'", id="blank-paragraph"),
        pytest.param("Lorem ipsum.\n\n[](https://example.com/nexus)\n", "Empty text in", id="empty-link"),
        pytest.param("Lorem ipsum.\n\n> &nbsp;\n", "Empty text in '&nbsp;'", id="blank-paragraph-in-blockquote"),
        pytest.param(
            'Lorem ipsum <img src="images/uploads/imago.jpg" alt="ALTERNATIVUS"> dolor.\n',
            "Unsupported inline markdown element 'html_inline'",
            id="html-image-inline",
        ),
        pytest.param(
            'Lorem ipsum.\n\n<img src="images/uploads/imago.jpg" alt="ALTERNATIVUS">\n\nDolor.\n',
            "Unsupported element 'html_block'",
            id="html-image-block",
        ),
        pytest.param(
            'Lorem ipsum.\n\n<figure><img src="images/uploads/imago.jpg"></figure>\n',
            "Unsupported element 'html_block'",
            id="html-figure",
        ),
        pytest.param(
            'Lorem ipsum.\n\n{{{{< figure src="images/uploads/imago.jpg" >}}}}\n',
            "Unsupported shortcode in line 4 of the body",
            id="figure-shortcode",
        ),
        pytest.param("Lorem ipsum.\n\n- {image}\n", "Unsupported element 'bullet_list_open'", id="image-in-list"),
        pytest.param("Lorem ipsum.\n\n- Dolor\n- Sit\n", "Unsupported element 'bullet_list_open'", id="bullet-list"),
        pytest.param(
            "Lorem ipsum.\n\n1. Dolor\n2. Sit\n", "Unsupported element 'ordered_list_open'", id="ordered-list"
        ),
        pytest.param("Lorem `ipsum` {image}\n", "Unsupported inline markdown element 'code_inline'", id="code"),
    ],
)
def test_parse_article_with_images_refuses_as_before(parser: ArticleParser, body: str, error: str) -> None:
    """Reading images loosens nothing else: what is left empty, raw HTML, shortcodes and lists are refused"""
    with pytest.raises(ParserError, match=re.escape(error)):
        parser.parse_article_markdown(_image_article(body))
