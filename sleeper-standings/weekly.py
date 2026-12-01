#!/usr/bin/env python3
"""
Week-by-week breakdown of the custom VP standings.

Writes weekly-standings.json for the website (default folder: ../static).
For every completed week it records each team's score, opponent, head-to-head
result, how many non-opponents they outscored, the VP each part earned, and
their running VP total and place in the standings after that week.

Uses the same config.json and scoring rules as standings.py, so the running
totals always end up matching the main standings table.
"""
import datetime
import json
import os
import statistics
from collections import defaultdict

import standings as S


def week_breakdown(scores, opponent, sc):
    """VP earned by each team in one week, split into its parts."""
    median = statistics.median(scores.values())
    high = max(scores.values())
    ranked = sorted(scores.values(), reverse=True)
    top_cut = ranked[sc["top_n"] - 1] if sc["top_n"] and sc["top_n"] <= len(ranked) else None

    rows = {}
    for rid, pts in scores.items():
        opp = opponent.get(rid)
        opp_pts, result, h2h_vp = None, None, 0.0
        if opp is not None:
            opp_pts = scores.get(opp, 0.0)
            if pts > opp_pts:
                result, h2h_vp = "W", sc["h2h_win"]
            elif pts < opp_pts:
                result = "L"
            else:
                result, h2h_vp = "T", sc["h2h_tie"]

        # Everyone except this week's opponent
        non_opp = [p for o, p in scores.items() if o not in (rid, opp)]
        nw = sum(pts > p for p in non_opp)
        nt = sum(pts == p for p in non_opp)
        non_opp_vp = nw * sc["non_opponent_win"] + nt * sc["non_opponent_tie"]

        # Anything else the config turns on (all zero in this league today)
        others = [p for o, p in scores.items() if o != rid]
        bonus = 0.0
        if pts > median:
            bonus += sc["median_win"]
        elif pts == median:
            bonus += sc["median_tie"]
        bonus += sum(pts > p for p in others) * sc["all_play_win"]
        if top_cut is not None and pts >= top_cut:
            bonus += sc["top_n_bonus"]
        if pts == high:
            bonus += sc["high_score_bonus"]
        bonus += pts * sc["points_for_multiplier"]

        rows[rid] = {
            "roster_id": rid,
            "points": round(pts, 2),
            "score_rank": 1 + sum(p > pts for p in scores.values()),
            "opponent": opp,
            "opp_points": round(opp_pts, 2) if opp_pts is not None else None,
            "result": result,
            "h2h_vp": h2h_vp,
            "non_opp": {"w": nw, "l": len(non_opp) - nw - nt, "t": nt},
            "non_opp_vp": non_opp_vp,
            "bonus_vp": round(bonus, 3),
            "vp": round(h2h_vp + non_opp_vp + bonus, 3),
        }
    return rows, median, high


def main():
    cfg = S.load_config("config.json")
    sc = cfg["scoring"]
    out_dir = cfg.get("tools_json_dir") or "../static"
    lid = cfg["league_id"]

    league = S.get(f"/league/{lid}")
    users = S.get(f"/league/{lid}/users") or []
    rosters = S.get(f"/league/{lid}/rosters") or []
    names = S.team_names(users, rosters)
    rids = [r["roster_id"] for r in rosters]

    # Running totals used for the standings after each week
    run = {r: {"custom_points": 0.0, "points_for": 0.0, "h2h_wins": 0,
               "ap_w": 0, "ap_g": 0, "all_play_pct": 0.0} for r in rids}
    prev_place = {}
    weekly, weeks = [], []

    for wk in S.weeks_to_score(league, cfg):
        m = S.get(f"/league/{lid}/matchups/{wk}") or []
        scores = {x["roster_id"]: S.score_of(x) for x in m if x["roster_id"] in names}
        if not scores or not any(scores.values()):
            continue  # week not played yet
        weeks.append(wk)

        pairs = defaultdict(list)
        for x in m:
            if x.get("matchup_id") is not None and x["roster_id"] in scores:
                pairs[x["matchup_id"]].append(x["roster_id"])
        opponent = {}
        for ids in pairs.values():
            if len(ids) == 2:
                a, b = ids
                opponent[a], opponent[b] = b, a

        rows, median, high = week_breakdown(scores, opponent, sc)

        for rid, row in rows.items():
            r = run[rid]
            r["custom_points"] += row["vp"]
            pts = scores[rid]
            r["points_for"] += pts
            r["h2h_wins"] += row["result"] == "W"
            r["ap_w"] += sum(pts > p for o, p in scores.items() if o != rid)
            r["ap_g"] += len(scores) - 1
            r["all_play_pct"] = r["ap_w"] / r["ap_g"] if r["ap_g"] else 0.0

        order = sorted(rids, key=lambda rid: tuple(run[rid].get(t, 0) for t in cfg["tiebreakers"]),
                       reverse=True)
        place = {rid: i for i, rid in enumerate(order, 1)}

        out_rows = []
        for rid in order:
            if rid not in rows:
                continue
            row = rows[rid]
            row["total_vp"] = round(run[rid]["custom_points"], 3)
            row["place"] = place[rid]
            row["place_change"] = (prev_place[rid] - place[rid]) if rid in prev_place else 0
            out_rows.append(row)
        # Best week first: most VP, then highest score
        out_rows.sort(key=lambda r: (-r["vp"], -r["points"]))
        weekly.append({"week": wk, "median": round(median, 2), "high": round(high, 2),
                       "rows": out_rows})
        prev_place = place

    final = sorted(rids, key=lambda rid: tuple(run[rid].get(t, 0) for t in cfg["tiebreakers"]),
                   reverse=True)
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "weekly-standings.json"), "w") as f:
        json.dump({
            "league": league.get("name"), "season": league.get("season"),
            "weeks": weeks, "updated": now, "scoring": sc,
            "teams": [{"roster_id": r, **names[r]} for r in final],
            "weekly": weekly,
        }, f, indent=1)

    print(f"Wrote weekly-standings.json to {out_dir} ({len(weeks)} weeks)")


if __name__ == "__main__":
    main()
