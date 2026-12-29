#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2007-2026 Sebastien Rousseau
# SPDX-License-Identifier: Apache-2.0 OR MIT
"""Write the Lighthouse CI config for one shard of ``lighthouserc.json``.

ci.yml audits the pages in parallel jobs. Each job gets every Nth URL and
the whole of the rest of the config, so the run count and every assertion
stay defined once, in ``lighthouserc.json``.
"""

from __future__ import annotations

import argparse
import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

__all__ = ["main", "shard_config"]


def shard_config(config: dict[str, Any], shard: int, total: int) -> dict[str, Any]:
    """Return ``config`` with only the URLs of ``shard`` (1-based) of ``total``."""
    if not 1 <= shard <= total:
        raise ValueError(f"shard {shard} is not between 1 and {total}")
    collect = config["ci"]["collect"]
    urls = collect["url"][shard - 1 :: total]
    if not urls:
        raise ValueError(f"shard {shard} of {total} has no URL to audit")
    return {**config, "ci": {**config["ci"], "collect": {**collect, "url": urls}}}


def main(argv: Sequence[str] | None = None) -> int:
    """Read the config, write the shard's config, print its URLs."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("lighthouserc.json"))
    parser.add_argument("--shard", type=int, required=True)
    parser.add_argument("--total", type=int, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    config = json.loads(args.config.read_text(encoding="utf-8"))
    sharded = shard_config(config, args.shard, args.total)
    args.out.write_text(json.dumps(sharded, indent=2) + "\n", encoding="utf-8")
    print("\n".join(sharded["ci"]["collect"]["url"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
