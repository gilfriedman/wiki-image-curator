import sys
import webbrowser
from html import escape
from pathlib import Path
from urllib.parse import quote

from src.clients.wikipedia_client import ArticleNotFoundError
from src.models import (
    ArticleInfo,
    CandidateImages,
    DiscoveryStrategy,
    RankedImage,
    SignalScore,
    WikidataEntity,
)
from src.pipeline import CurationResult, curate

OUTPUT_PATH = Path(__file__).resolve().parent.parent / "report.html"
THUMBNAIL_WIDTH = 400

STRATEGY_LABELS = {
    DiscoveryStrategy.COMMONS_CATEGORY: "Commons category",
    DiscoveryStrategy.TEXT_SEARCH: "Text search",
    DiscoveryStrategy.GEOSEARCH: "Geo",
}


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python -m src.report <article title>")
        sys.exit(1)

    try:
        result = curate(sys.argv[1])
    except ArticleNotFoundError as error:
        print(error)
        sys.exit(1)

    OUTPUT_PATH.write_text(render_report(result), encoding="utf-8")
    print(f"Wrote {OUTPUT_PATH}")
    webbrowser.open(OUTPUT_PATH.as_uri())


def render_report(result: CurationResult) -> str:
    cards = "\n".join(
        _render_card(index, item)
        for index, item in enumerate(result.ranking.images, start=1)
    )
    if not result.ranking.images:
        cards = '<p class="empty">No candidate images found.</p>'
    return f"""<!doctype html>
<html lang="he" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(result.article.title)} — Wiki Image Curator</title>
<style>{_STYLES}</style>
</head>
<body>
<header>
  <h1><a href="{escape(result.article.url)}" target="_blank" rel="noopener">{escape(result.article.title)}</a></h1>
  <p class="summary">{escape(result.article.summary)}</p>
</header>
<section class="meta-panel">
{_render_article_meta(result.article, len(result.ranking.images))}
{_render_entity_meta(result.entity)}
</section>
{_render_discovery_summary(result.candidates, len(result.ranking.images))}
<main>
{cards}
</main>
</body>
</html>
"""


def _render_discovery_summary(candidates: CandidateImages, shown_count: int) -> str:
    items = [_render_discovery_item(candidates, strategy) for strategy in DiscoveryStrategy]
    total = f'<span class="disc-total">{shown_count} shown</span>'
    return f'<section class="discovery"><span class="disc-label">Discovery</span>{"".join(items)}{total}</section>'


def _render_discovery_item(candidates: CandidateImages, strategy: DiscoveryStrategy) -> str:
    label = STRATEGY_LABELS.get(strategy, strategy.value)
    attempt = next((item for item in candidates.attempts if item.strategy == strategy), None)
    if attempt is None or attempt.query is None:
        return f'<span class="disc-item skipped">{escape(label)} <b>—</b></span>'
    return f'<span class="disc-item">{escape(label)} <b>{attempt.count}</b></span>'


def _render_article_meta(article: ArticleInfo, ranked_count: int) -> str:
    rows = [
        _row("Page ID", escape(str(article.page_id))),
        _row("Wikidata", _wikidata_link(article.wikidata_id)),
        _row("Lead image", "yes" if article.has_lead_image else "no"),
        _row("Candidates", escape(str(ranked_count))),
        _row("URL", _external_link(article.url, "article page")),
    ]
    return f'<div class="meta-block"><h2>Article</h2><dl>{"".join(rows)}</dl></div>'


def _render_entity_meta(entity: WikidataEntity | None) -> str:
    if entity is None:
        return ""
    rows = [
        _row("Label", escape(entity.label or "(none)")),
        _row("Description", escape(entity.description or "(none)")),
        _row("Aliases", escape(", ".join(entity.aliases) or "(none)")),
        _row("Instance of", escape(_format_instance_of(entity))),
        _row("Coordinates", escape(_format_coordinates(entity))),
        _row("Image (P18)", _commons_file_link(entity.image)),
        _row("Commons cat", _commons_category_link(entity.commons_category)),
    ]
    return f'<div class="meta-block"><h2>Wikidata entity</h2><dl>{"".join(rows)}</dl></div>'


def _row(label: str, value_html: str) -> str:
    return f"<dt>{escape(label)}</dt><dd>{value_html}</dd>"


def _format_instance_of(entity: WikidataEntity) -> str:
    if not entity.instance_of:
        return "(none)"
    return ", ".join(
        f"{item.label} ({item.id})" if item.label else item.id for item in entity.instance_of
    )


def _format_coordinates(entity: WikidataEntity) -> str:
    if entity.coordinates is None:
        return "(none)"
    return f"{entity.coordinates.latitude}, {entity.coordinates.longitude}"


def _wikidata_link(wikidata_id: str | None) -> str:
    if not wikidata_id:
        return "(none)"
    return _external_link(f"https://www.wikidata.org/wiki/{wikidata_id}", wikidata_id)


def _commons_file_link(image: str | None) -> str:
    if not image:
        return "(none)"
    return _external_link(
        f"https://commons.wikimedia.org/wiki/File:{quote(image)}", image
    )


def _commons_category_link(category: str | None) -> str:
    if not category:
        return "(none)"
    return _external_link(
        f"https://commons.wikimedia.org/wiki/Category:{quote(category)}", category
    )


def _external_link(url: str, label: str) -> str:
    return f'<a href="{escape(url)}" target="_blank" rel="noopener">{escape(label)}</a>'


def _render_card(index: int, item: RankedImage) -> str:
    signals = "\n".join(_render_signal(signal) for signal in item.signals)
    return f"""<article class="card">
  <a class="thumb" href="{escape(item.image.description_url)}" target="_blank" rel="noopener">
    <img src="{escape(_thumbnail_url(item.image.filename))}" alt="{escape(item.image.filename)}" loading="lazy">
  </a>
  <div class="body">
    <div class="rank"><span class="score">{item.total_score:.2f}</span> #{index}{_render_sources(item)}</div>
    <a class="filename" href="{escape(item.image.description_url)}" target="_blank" rel="noopener">{escape(_display_name(item.image.filename))}</a>
    <div class="signals">{signals}</div>
  </div>
</article>"""


def _render_sources(item: RankedImage) -> str:
    badges = "".join(
        f'<span class="source">{escape(STRATEGY_LABELS.get(source, source.value))}</span>'
        for source in item.image.sources
    )
    return f'<span class="sources">{badges}</span>' if badges else ""


def _render_signal(signal: SignalScore) -> str:
    return f"""<div class="signal">
    <div class="signal-head"><span>{escape(signal.name)}</span><span>{signal.score:.2f}</span></div>
    <div class="bar"><div class="fill" style="width:{signal.score * 100:.0f}%"></div></div>
    <div class="explanation">{escape(signal.explanation)}</div>
  </div>"""


def _thumbnail_url(filename: str) -> str:
    name = _display_name(filename)
    return f"https://commons.wikimedia.org/wiki/Special:FilePath/{quote(name)}?width={THUMBNAIL_WIDTH}"


def _display_name(filename: str) -> str:
    return filename.split(":", 1)[-1]


_STYLES = """
:root { color-scheme: light dark; }
body { font-family: system-ui, sans-serif; margin: 0; padding: 24px; background: Canvas; color: CanvasText; }
header { max-width: 1100px; margin: 0 auto 24px; }
h1 { margin: 0 0 8px; }
h1 a { color: inherit; text-decoration: none; }
h1 a:hover { text-decoration: underline; }
.summary { margin: 0 0 8px; opacity: .85; line-height: 1.5; }
.meta-panel { max-width: 1100px; margin: 0 auto 24px; display: grid; gap: 16px;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); }
.meta-block { border: 1px solid color-mix(in srgb, CanvasText 15%, transparent);
  border-radius: 12px; padding: 12px 16px; }
.meta-block h2 { margin: 0 0 8px; font-size: 13px; text-transform: uppercase;
  letter-spacing: .05em; opacity: .55; }
.meta-block dl { margin: 0; display: grid; grid-template-columns: max-content 1fr;
  gap: 4px 12px; font-size: 14px; }
.meta-block dt { opacity: .55; }
.meta-block dd { margin: 0; word-break: break-word; }
.discovery { max-width: 1100px; margin: 0 auto 16px; display: flex; flex-wrap: wrap;
  align-items: center; gap: 8px; font-size: 13px; }
.disc-label { text-transform: uppercase; letter-spacing: .05em; opacity: .55; font-size: 12px; }
.disc-item { padding: 4px 10px; border-radius: 999px;
  background: color-mix(in srgb, CanvasText 8%, transparent); }
.disc-item b { font-weight: 700; }
.disc-item.skipped { opacity: .45; }
.disc-total { margin-inline-start: auto; opacity: .6; }
main { max-width: 1100px; margin: 0 auto; display: grid; gap: 16px;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); }
.card { border: 1px solid color-mix(in srgb, CanvasText 15%, transparent); border-radius: 12px;
  overflow: hidden; display: flex; flex-direction: column; }
.thumb { display: block; background: color-mix(in srgb, CanvasText 6%, transparent); }
.thumb img { display: block; width: 100%; height: 200px; object-fit: contain; }
.body { padding: 12px; direction: ltr; text-align: left; }
.rank { display: flex; align-items: baseline; gap: 8px; font-size: 13px; opacity: .6; }
.sources { margin-inline-start: auto; display: flex; gap: 4px; }
.source { font-size: 11px; opacity: 1; padding: 2px 8px;
  border-radius: 999px; background: color-mix(in srgb, CanvasText 10%, transparent); }
.score { font-size: 22px; font-weight: 700; opacity: 1; color: CanvasText; }
.filename { display: block; margin: 4px 0 10px; font-size: 13px; word-break: break-word; color: LinkText; }
.signal { margin-bottom: 8px; }
.signal-head { display: flex; justify-content: space-between; font-size: 12px; margin-bottom: 2px; }
.bar { height: 6px; border-radius: 3px; background: color-mix(in srgb, CanvasText 12%, transparent); overflow: hidden; }
.fill { height: 100%; background: #3b82f6; }
.explanation { font-size: 11px; opacity: .6; margin-top: 2px; }
.empty { text-align: center; opacity: .6; padding: 40px; }
"""


if __name__ == "__main__":
    main()
