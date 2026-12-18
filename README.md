# magazynflary audio

Turns [Magazyn Flary](https://github.com/magazynflary/prod) articles into audio. It parses an article's
Hugo markdown, reads it out loud in Polish with [ElevenLabs](https://elevenlabs.io/) text-to-speech and
wraps it in the magazine's piano jingle.

Layout of a recording (`compose()` in `article_reading.py`, timing and levels in `JingleMix`):

- intro: the jingle (`data/jingle/v2/fortepian.flac`, lossless master); over its decaying tail: "Magazyn Flary",
  the title, the author and "Czyta głos syntetyczny." ("Read by a synthetic voice."),
- the article, sections separated by pauses,
- outro: 2 s after the article, "Magazyn Flary" alone, without the jingle.

"Magazyn Flary" is a recording in another voice (`data/jingle/v2/magazyn-flary.flac`: the first 2 s of
`data/jingle/v0/magazyn-flary.mp3`, as in the jingle's REAPER project), not the TTS voice. The disclosure sentence is
there because Apple Podcasts requires a synthetic voice to be disclosed in the audio itself.

The recorded "Magazyn Flary" was generated in the ElevenLabs web app, not by this tool:

| Setting    | Value                                                             |
|------------|-------------------------------------------------------------------|
| Voice      | Ksawery - Cold, Guttural, and Steady (`bX8ZXtFbQtanSpI1KPZ1`)     |
| Model      | Eleven v4                                                         |
| Stability  | 28%                                                               |
| Similarity | 75%                                                               |
| Text       | `[głębokim głosem] Magazyn Flary` (the tag asks for a deep voice) |

To change it, generate it there with these settings (or new ones, then update this table), cut the name out of the
download and replace `data/jingle/v2/magazyn-flary.flac`.

Output: 44.1 kHz stereo, each voice part and the whole recording normalized to -16 LUFS with true peaks at most
-1 dBTP. The voice's rare peaks (plosives; ElevenLabs speech peaks 14-18 dB over its loudness) are brought down by a
look-ahead limiter, by at most 3 dB (`SPEECH_MAX_LIMITING_DB`), and so are the few spots where the voice over the
jingle peaks higher, by at most 1.5 dB (`MIX_MAX_LIMITING_DB`); the jingle alone is never limited. `.mp3` at a
constant 128 kbit/s (Apple Podcasts and Spotify recommend at least 128; constant, because apps derive duration and
seek positions from the file size).

## Usage

Requires [uv](https://docs.astral.sh/uv/). Install dependencies:

```sh
uv sync
```

Set your ElevenLabs API key (see `.env.example`); it is read from the environment:

```sh
export ELEVENLABS_API_KEY=...
```

Read an article and save it to a file:

```sh
uv run python -m magazynflary_audio read-single-article --article path/to/article.md --output article.mp3
```

`read-single-article` options:

| Option                | Description                                                                                      |
|-----------------------|--------------------------------------------------------------------------------------------------|
| `--article PATH`      | Article markdown file. Defaults to `data/article/example-1-lorem-ipsum.md`.                      |
| `--output PATH`       | Save the audio to a `.wav` or `.mp3` file.                                                       |
| `--paplay`            | Play the audio through PulseAudio/PipeWire with `paplay`.                                        |
| `--tts-cache`         | Cache TTS results in `data/cache/` so re-running on the same text does not call ElevenLabs again. |
| `--tts-dummy`         | Read every TTS chunk as 1 s of silence at 24 kHz instead of calling ElevenLabs (no API key needed). |

ElevenLabs usage is paid per character, so use `--tts-cache` while iterating. The cache is keyed by the TTS
configuration (model, voice, stitching, …) as well as the text, so changing the configuration does not return stale
audio. With request stitching, audio also depends on what was read before it, so after editing a section, that
section and the ones after it are synthesized again, but the ones before it still come from the cache.

### Supported article markdown

Articles use the format of the prod repo: YAML front matter with at least `title` and `author` (an author slug),
followed by a CommonMark body. The body may contain only:

- paragraphs (bold, italics and links are read as plain text),
- `##` section headers, each followed by at least one paragraph,
- blockquotes containing paragraphs,
- `{{< pullquote >}}` … `{{< /pullquote >}}` shortcodes (the markers are dropped and the content is read as
  normal text).

A Markdown image (`![alt](address "title")`, also inside a link) is read as its alt text, in the place where it
stands, separated from the text around it by single spaces, with no word added; its title and its address are never
read. An image without alt text is skipped: a paragraph that has nothing to read besides such images is dropped
(a known limit: also when it holds other empty content, such as `&nbsp;`, which alone is refused), and a `##`
section header with nothing to read is refused.

Footnotes are not read. Articles write them as Markdown footnotes `[^label]` (a label without whitespace, like
`[^1]` or `[^nota]`; `\[^1]` in the Markdown Decap writes works too). A footnote marker is removed from the text
together with any whitespace before it (also the space after an image's alt text and a `&nbsp;`). A paragraph that
starts with a marker and a colon (`[^1]: …`, the footnote's text) is skipped whole, including the lines after it in
the same paragraph (indented or not, after a line break or a hard break, without a blank line). A section in which
every paragraph is a footnote's text is skipped with its header. Other square brackets (`[sic]`, `[...]`, `[2008]`,
`[^ 1]`, and digits such as `[12]`) are read as text. A footnote typed by hand - a paragraph or a `##` header that
starts with one to three digits in square brackets and a colon (`[12]: …`, `\[12]: …`) - makes the parser fail,
asking for it to be written as a Markdown footnote `[^12]: …`.

Known limits: every `[^…]` without whitespace counts as a marker, so prose such as a regular expression `[^a-z]`
loses it too, and so does a link whose whole text is `^…` (`[^tutaj](https://…)`). A footnote whose text has a
single word on its first line (an address, or a word like `Tamże.`) written without the backslash is a link
reference definition for CommonMark: that line gives no text. Its marker `[^1]` is then a link with the text `^1`,
which is removed like a marker (a hand-typed `[1]: Tamże.` is not refused for the same reason, and its marker `[1]`
is read as `1`). The lines after such a first line are not part of the footnote for CommonMark: they are read as an
ordinary paragraph, or refused if indented. A footnote of several paragraphs (a blank line, then indented text) is
refused, as its indented part is a code block for CommonMark.

Anything else (other heading levels, lists, raw HTML such as `<img>`, other shortcodes, …) makes the parser fail
with a `ParserError` pointing at the offending line, rather than silently reading something wrong.

### Reading prod articles

Read all articles published in the prod repo within a date range (inclusive, by the front matter `date`;
without `--since-date` or `--to-date` there is no limit on that side). Drafts are included unless
`--skip-drafts` is given. It clones `magazynflary/prod` and saves one file per article, named
`YYYY-MM-DD-slug.<format>`: the publication date (front matter `date`) followed by the article file name with Polish
letters transliterated and any run of characters other than `a-z0-9` turned into `-`, e.g. the article
`samotni-wśród-ludzi.md` dated 2026-05-07 is saved to `out/2026-05-07-samotni-wsrod-ludzi.mp3`, the name format
required for publishing on the audio server:

```sh
uv run python -m magazynflary_audio read-prod-articles --since-date 2026-05-01 --to-date 2026-09-30 \
    --output-dir out --output-format mp3 --skip-drafts --tts-cache
```

An article that cannot be read (invalid front matter, e.g. a missing `date` or a `draft` that is not
`true`/`false`, one the parser does not support, an author missing from `data/authors.yaml`, or one the article reader
splits into a chunk too long for the TTS) is logged as an error and skipped. An article with invalid front matter counts
as failed even if it might be outside the date range, since its date cannot be known.

`read-prod-articles` also takes `--tts-dummy`, as `read-single-article` does.
Any other error, e.g. ElevenLabs being unreachable, stops the run. An article whose output file already exists is not read again
(and nothing is overwritten); it is logged as an error and counted as a separate kind of failure. Articles that
would be saved under the same name (same date, file names equal after transliteration) are all errors: none of them is
read, since choosing one would be arbitrary. At the end it logs how many articles were read fine and how
many failed, and exits with 1 if any failed.

With `--dry-run` it only logs which articles would be read and the file names they would be saved under, without
calling ElevenLabs or writing anything. Existing output files and invalid front matter are reported as errors in a
dry run too.

### Updating authors

Author names and genders (`is_female`) are stored in `data/authors.yaml`. To add new authors from the
prod repo (it clones `magazynflary/prod` and reads `content/autorzy/*.md`):

```sh
uv run python -m magazynflary_audio.authors
```

It asks about the gender of every new author, suggesting female when the first name ends with -a.
It fails if an existing author's name has changed, so such changes need to be resolved by hand.

## Code overview

All code lives in `src/magazynflary_audio/`:

- `types.py`: data types and protocols (`ArticleParser`, `TextToSpeechSystem`, `ArticleReader`),
- `article_parsing.py`: markdown to `ParsedArticle`,
- `article_reading.py`: `ParsedArticle` to `Audio` – chunking text for TTS, the intro over the jingle, the outro,
  pauses,
- `elevenlabs.py`: ElevenLabs TTS client (with retries and request stitching for consistent intonation),
- `audio.py`: helpers for reading, concatenating, resampling, overlaying audio and loudness,
- `prod_repo.py`: cloning the prod repo and finding articles by publication date,
- `audio_naming.py`: names of the published audio files (`YYYY-MM-DD-slug.mp3`),
- `authors.py`: author slug to name and gender lookup and the authors file updater,
- `cli.py`: the command line interface.

## Development

Install dependencies (including dev tools):

```sh
uv sync
```

Set up the git hooks (ruff, mypy, uv lock check):

```sh
pre-commit install
```

Run all hooks manually:

```sh
pre-commit run --all-files
```

Run tests:

```sh
uv run pytest
```

CI (`.github/workflows/ci.yml`) runs the same checks: `uv lock --check`, ruff check, ruff format, mypy and pytest.

Code metrics (information, not a gate; config in `code-metrics.toml`): `uvx --from git+https://github.com/magazynflary/code-metrics@v0.1.0 code-metrics .`
