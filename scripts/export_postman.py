from __future__ import annotations

import json
import sys
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from lensa.app.main import app


def main() -> None:
    openapi = app.openapi()
    base = "{{baseUrl}}"
    items_by_tag: dict[str, list] = {}
    for path, methods in openapi.get("paths", {}).items():
        for method, spec in methods.items():
            if method.lower() not in {"get", "post", "put", "patch", "delete"}:
                continue
            tag = (spec.get("tags") or ["default"])[0]
            url_path = path.lstrip("/").split("/")
            # convert {x} to :x for postman path vars
            path_vars = [p[1:-1] for p in url_path if p.startswith("{") and p.endswith("}")]
            item = {
                "name": spec.get("summary") or f"{method.upper()} {path}",
                "request": {
                    "method": method.upper(),
                    "header": [],
                    "url": {
                        "raw": base + path,
                        "host": ["{{baseUrl}}"],
                        "path": [(":" + p[1:-1]) if p.startswith("{") and p.endswith("}") else p for p in url_path],
                        "variable": [{"key": v, "value": ""} for v in path_vars],
                    },
                    "description": spec.get("description") or "",
                },
            }
            if method.lower() == "post":
                # add sample JSON body for known endpoints
                body = None
                if path in {"/api/cek-titik", "/api/zona-resmi"}:
                    body = {"lat": -7.4, "lon": 107.85}
                elif path == "/api/lembar-desa/titik":
                    body = {"lat": -7.4, "lon": 107.85, "nama": "Titik contoh", "radius_km": 10}
                if body is not None:
                    item["request"]["header"].append({"key": "Content-Type", "value": "application/json"})
                    item["request"]["body"] = {"mode": "raw", "raw": json.dumps(body, ensure_ascii=False, indent=2), "options": {"raw": {"language": "json"}}}
            items_by_tag.setdefault(tag, []).append(item)

    collection = {
        "info": {
            "name": "Lensa MAGMA API",
            "_postman_id": str(uuid4()),
            "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json",
            "description": "Koleksi API backend Lensa MAGMA. Bukan kanal peringatan resmi PVMBG.",
        },
        "variable": [{"key": "baseUrl", "value": "http://127.0.0.1:8000"}],
        "item": [{"name": tag, "item": items} for tag, items in sorted(items_by_tag.items())],
    }
    out = ROOT / "docs" / "postman_collection.json"
    out.write_text(json.dumps(collection, ensure_ascii=False, indent=2))
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
