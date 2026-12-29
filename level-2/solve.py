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

K_BASE = 0.0005
K_DRAG = 0.0000000015

def fuel_for_segment(entry_speed, exit_speed, distance):
    avg_speed = (entry_speed + exit_speed) / 2
    return (K_BASE + K_DRAG * avg_speed**2) * distance

def simulate_lap_fuel(track, corner_speeds, max_speed):
    total_fuel = 0
    current_speed = max_speed  # assume cruising for simplicity
    
    for seg in track:
        if seg["type"] == "straight":
            fuel = fuel_for_segment(current_speed, seg["target_speed"], seg["length_m"])
            total_fuel += fuel
            current_speed = find_next_corner_speed(track, track.index(seg), corner_speeds)
        else:
            fuel = fuel_for_segment(current_speed, current_speed, seg["length_m"])
            total_fuel += fuel
            current_speed = seg["max_corner_speed"]
    
    return total_fuel

fuel_per_lap = simulate_lap_fuel(track, corner_speeds, max_speed)
total_fuel_needed = fuel_per_lap * race["laps"]

print(f"\nFuel per lap: {fuel_per_lap:.4f} L")
print(f"Total fuel needed ({race['laps']} laps): {total_fuel_needed:.4f} L")
print(f"Soft cap: {race['fuel_soft_cap_limit_l']} L")
print(f"Initial fuel: {car['initial_fuel_l']} L")

def total_fuel_at_speed(target, track, corner_speeds):
    total = 0
    for i, seg in enumerate(track):
        if seg["type"] == "straight":
            exit_speed = find_next_corner_speed(track, i, corner_speeds)
            fuel = fuel_for_segment(target, exit_speed, seg["length_m"])
            total += fuel
        else:
            speed = seg["max_corner_speed"]
            fuel = fuel_for_segment(speed, speed, seg["length_m"])
            total += fuel
    return total * race["laps"]

soft_cap = race["fuel_soft_cap_limit_l"]
low, high = 30.0, max_speed

for _ in range(100):  # iterate until converged
    mid = (low + high) / 2
    fuel = total_fuel_at_speed(mid, track, corner_speeds)
    if fuel > soft_cap:
        high = mid
    else:
        low = mid

optimal_speed = round(mid, 2)
optimal_fuel = total_fuel_at_speed(optimal_speed, track, corner_speeds)


initial_fuel = car["initial_fuel_l"]
tank_capacity = car["fuel_tank_capacity_l"]
laps = race["laps"]


laps_on_initial = int(initial_fuel / fuel_per_lap)
print(f"\nLaps on initial fuel: {laps_on_initial}")

remaining_laps = laps - laps_on_initial
fuel_needed_after_pit = remaining_laps * fuel_per_lap
print(f"Remaining laps after pit: {remaining_laps}")
print(f"Fuel needed after pit: {fuel_needed_after_pit:.2f} L")

# Cap refuel amount to tank capacity
refuel_amount = min(fuel_needed_after_pit, tank_capacity)
refuel_amount = round(refuel_amount, 2)
pit_lap = laps_on_initial

print(f"\nPit stop plan:")
print(f"  Pit on lap: {pit_lap}")
print(f"  Refuel amount: {refuel_amount} L")

print(f"\nOptimal target speed: {optimal_speed} m/s")
print(f"Total fuel at optimal speed: {optimal_fuel:.4f} L")
print(f"Soft cap: {soft_cap} L")


total_distance = sum(seg["length_m"] for seg in track)
print(f"\nTrack length: {total_distance}m")

min_fuel_per_lap = K_BASE * total_distance
print(f"Minimum fuel per lap (base only): {min_fuel_per_lap:.4f} L")
print(f"Minimum total fuel (60 laps): {min_fuel_per_lap * 60:.4f} L")

def make_lap(lap_num, pit_lap, refuel_amount, best_tyre_id):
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
    
    # Pit stop on the designated lap
    if lap_num == pit_lap:
        pit = {
            "enter": True,
            "fuel_refuel_amount_l": refuel_amount
        }
    else:
        pit = {"enter": False}
    
    return {
        "lap": lap_num,
        "segments": segments,
        "pit": pit
    }

submission = {
    "initial_tyre_id": best_tyre_id,
    "laps": [make_lap(i, pit_lap, refuel_amount, best_tyre_id) for i in range(1, laps + 1)]
}

with open(HERE / "submission.txt", "w") as f:
    json.dump(submission, f, indent=2)
