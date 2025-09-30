#!/usr/bin/env python3
import json
import os
from typing import Any

import container_api  # reuses build_tools_catalog()


def main() -> int:
    catalog: dict[str, Any] = container_api.build_tools_catalog()
    out_path = os.environ.get("TOOLS_CATALOG_PATH", "/app/tools_catalog.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(catalog, f, indent=2, ensure_ascii=False)
    print(f"Wrote tools catalog to {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

