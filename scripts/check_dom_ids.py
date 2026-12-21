"""Cross-check getElementById references in app.js against index.html."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
APP_JS = ROOT / "app" / "static" / "app.js"
INDEX_HTML = ROOT / "app" / "static" / "index.html"
_ID_RE = re.compile(r'getElementById\("([^"]+)"\)')


def main() -> None:
    js = APP_JS.read_text(encoding="utf-8")
    html = INDEX_HTML.read_text(encoding="utf-8")
    ids = sorted(set(_ID_RE.findall(js)))
    missing = [element_id for element_id in ids if f'id="{element_id}"' not in html]
    print(f"{len(ids)} ids referenced, {len(missing)} missing")
    if missing:
        print(missing)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
