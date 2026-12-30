#!/usr/bin/env python3
"""Advance the loose A/B/C cycle after Codex adds a confirmed strength workout."""

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / "data" / "fitness.json"


def advance(data):
    plan = data["plan"]
    workouts = sorted(data["workouts"], key=lambda x: (x["date"], x.get("start") or "", x["id"]))
    ids = [x["id"] for x in workouts]
    if plan["based_on_workout_id"] not in ids:
        raise ValueError("Plan anchor workout does not exist")
    anchor = ids.index(plan["based_on_workout_id"])
    new_strength = [x for x in workouts[anchor + 1:] if x["type"] in data["cycle"]]
    for workout in new_strength:
        if workout["type"] != plan["next"]:
            raise ValueError(f"{workout['date']} was Day {workout['type']}, but Day {plan['next']} was planned. Record the user-confirmed change in plan before continuing.")
        pending = plan["sequence_before_regular_cycle"]
        if pending:
            pending.pop(0)
            if pending:
                plan["next"] = pending[0]
            else:
                plan["next"] = data["cycle"][0]
        else:
            idx = data["cycle"].index(workout["type"])
            plan["next"] = data["cycle"][(idx + 1) % len(data["cycle"])]
        plan["based_on_workout_id"] = workout["id"]
        plan["date"] = None
        plan["status"] = "待执行"
        plan["confirmed_at"] = workout["date"]
        plan["reason"] = f"{workout['date']} 已完成 Day {workout['type']}；按当前松散循环，下一练为 Day {plan['next']}。"
    return len(new_strength)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", choices=("natt", "ying"), default="natt")
    args = parser.parse_args()
    path = PATH if args.profile == "natt" else ROOT / "data" / "ying.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    count = advance(data)
    if count:
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Advanced {count} workout(s); next is Day {data['plan']['next']}")
