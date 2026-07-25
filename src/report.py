import sys
import webbrowser
from html import escape
from pathlib import Path
from urllib.parse import quote

from src.clients.wikipedia_client import ArticleNotFoundError
from src.models import RankedImage, SignalScore
from src.pipeline import CurationResult, curate

OUTPUT_PATH = Path(__file__).resolve().parent.parent / "report.html"
THUMBNAIL_WIDTH = 400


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
    cards = "\n".join(_render_card(index, item) for index, item in enumerate(result.ranking.images, start=1))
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
  <p class="meta">Lead image: {"yes" if result.article.has_lead_image else "no"}
     · {len(result.ranking.images)} ranked candidates</p>
</header>
<main>
{cards}
</main>
</body>
</html>
"""


def _render_card(index: int, item: RankedImage) -> str:
    signals = "\n".join(_render_signal(signal) for signal in item.signals)
    return f"""<article class="card">
  <a class="thumb" href="{escape(item.image.description_url)}" target="_blank" rel="noopener">
    <img src="{escape(_thumbnail_url(item.image.filename))}" alt="{escape(item.image.filename)}" loading="lazy">
  </a>
  <div class="body">
    <div class="rank"><span class="score">{item.total_score:.2f}</span> #{index}</div>
    <a class="filename" href="{escape(item.image.description_url)}" target="_blank" rel="noopener">{escape(_display_name(item.image.filename))}</a>
    <div class="signals">{signals}</div>
  </div>
</article>"""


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
.meta { margin: 0; font-size: 14px; opacity: .6; }
main { max-width: 1100px; margin: 0 auto; display: grid; gap: 16px;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); }
.card { border: 1px solid color-mix(in srgb, CanvasText 15%, transparent); border-radius: 12px;
  overflow: hidden; display: flex; flex-direction: column; }
.thumb { display: block; background: color-mix(in srgb, CanvasText 6%, transparent); }
.thumb img { display: block; width: 100%; height: 200px; object-fit: contain; }
.body { padding: 12px; direction: ltr; text-align: left; }
.rank { display: flex; align-items: baseline; gap: 8px; font-size: 13px; opacity: .6; }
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
