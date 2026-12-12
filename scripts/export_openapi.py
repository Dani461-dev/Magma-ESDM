from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from lensa.app.main import app


def main() -> None:
    out = ROOT / 'docs' / 'openapi.json'
    out.write_text(json.dumps(app.openapi(), ensure_ascii=False, indent=2))
    print(f'wrote {out}')


if __name__ == '__main__':
    main()
