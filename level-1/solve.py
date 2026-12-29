import json
import math
from pathlib import Path

HERE = Path(__file__).parent

GRAVITY = 9.8


with open(HERE / "input.txt", "r") as f:
    level = json.load(f)

car = level["car"]
race = level["race"]
track = level["track"]["segments"]
tyre_props = level["tyres"]["properties"]
available_sets = level["available_sets"]
weather = level["weather"]["conditions"]

print("Track:", level["track"]["name"])
print("Laps:", race["laps"])
print("Car max speed:", car["max_speed_m/s"])

weather_condition = level["weather"]["conditions"][0]["condition"]
best_tyre_id = None
best_friction = -1

for tyre_set in available_sets:
    compound = tyre_set["compound"]
    props = tyre_props[compound]
    life_span = props["life_span"]

    friction = life_span * props["dry_friction_multiplier"]
    print(f"{compound}: friction = {friction:.4f}")

    if friction > best_friction:
        best_friction = friction
        best_tyre_id = tyre_set["ids"][0]
        best_compound = compound

print(f"\nBest tyre: {best_compound} (id={best_tyre_id}) with friction {best_friction:.4f}")

crawl_speed = car["crawl_constant_m/s"]
print("---Corner Max Speed")

for seg in track:
    if seg["type"] == "corner":
        radius = seg["radius_m"]
        max_corner_speed = math.sqrt(best_friction*GRAVITY*radius) + crawl_speed
        seg["max_corner_speed"] = max_corner_speed
        print(f"Corner {seg['id']}: radius={radius}m -> max speed = {max_corner_speed:.2f} m/s")

accel = car["accel_m/se2"]
brake_rate = car["brake_m/se2"]
max_speed = car["max_speed_m/s"]

corner_speeds = {seg["id"]: seg["max_corner_speed"] for seg in track if seg["type"] == "corner"}

def find_next_corner_speed(track, i, corner_speeds):
    for j in range(i + 1, len(track)):
        if track[j]["type"] == "corner":
            return corner_speeds[track[j]["id"]]
    return None

print("---Straight Braking Points")
for i, seg in enumerate(track):
    if seg["type"] == "straight":
        exit_speed = find_next_corner_speed(track, i, corner_speeds)
        braking_dist = (max_speed**2 - exit_speed**2) / (2 * brake_rate)
        seg["target_speed"] = max_speed
        seg["brake_m_before_next"] = round(braking_dist, 2)
        print(f"Straight {seg['id']}: target={max_speed} m/s, brake={braking_dist:.2f}m before next")

def make_lap(lap_num):
    segments = []
    for seg in track:
        if seg["type"] == "straight":
            segments.append({
                "id": seg["id"],
                "type": "straight",
                "target_m/s": seg["target_speed"],
                "brake_start_m_before_next": seg["brake_m_before_next"]
            })
        else:
            segments.append({
                "id": seg["id"],
                "type": "corner"
            })
    
    return {
        "lap": lap_num,
        "segments": segments,
        "pit": {"enter": False}
    }

submission = {
    "initial_tyre_id": best_tyre_id,
    "laps": [make_lap(i) for i in range(1, race["laps"] + 1)]
}

with open(HERE / "submission.txt", "w") as f:
    json.dump(submission, f, indent=2)
