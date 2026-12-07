#!/usr/bin/env python3
"""
Prints run=true if a finished week isn't on the website yet, otherwise run=false.
The workflow uses this on Monday nights to wait for the last game to end.
"""
import json
import os

import standings as S


def main():
    cfg = S.load_config("config.json")
    path = os.path.join(cfg.get("tools_json_dir") or "../static", "weekly-standings.json")
    league = S.get(f"/league/{cfg['league_id']}")
    weeks = S.weeks_to_score(league, cfg)
    try:
        with open(path) as f:
            site = json.load(f)
    except (OSError, ValueError):
        site = {}
    done = site.get("weeks", []) if str(site.get("season")) == str(league.get("season")) else []
    new = bool(weeks) and weeks[-1] > max(done, default=0)
    print(f"run={'true' if new else 'false'}")


if __name__ == "__main__":
    main()
