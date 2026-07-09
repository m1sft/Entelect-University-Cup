# import json
# import math
 
# GRAVITY = 9.8
# K_BASE = 0.0005
# K_DRAG = 0.0000000015
 
# with open("3.txt", "r") as f:
#     level = json.load(f)
 
# car = level["car"]
# race = level["race"]
# track = level["track"]["segments"]
# tyre_props = level["tyres"]["properties"]
# available_sets = level["available_sets"]
# weather = level["weather"]["conditions"]
 
# accel = car["accel_m/se2"]
# brake_rate = car["brake_m/se2"]
# max_speed = car["max_speed_m/s"]
# crawl_speed = car["crawl_constant_m/s"]
# initial_fuel = car["initial_fuel_l"]
# tank_capacity = car["fuel_tank_capacity_l"]
# laps = race["laps"]
  
# def get_current_weather(race_time, weather_conditions):
#     elapsed = 0
#     while True:
#         for condition in weather_conditions:
#             elapsed += condition["duration_s"]
#             if race_time < elapsed:
#                 return condition["condition"]
 
# def get_best_tyre(weather_condition):
#     best_id, best_friction, best_compound = None, -1, None
#     for tyre_set in available_sets:
#         compound = tyre_set["compound"]
#         props = tyre_props[compound]
#         friction = props["life_span"] * props[f"{weather_condition}_friction_multiplier"]
#         if friction > best_friction:
#             best_friction = friction
#             best_id = tyre_set["ids"][0]
#             best_compound = compound
#     return best_id, best_compound, best_friction
 
# def find_next_corner_speed(i, corner_speeds):
#     for j in range(i + 1, len(track)):
#         if track[j]["type"] == "corner":
#             return corner_speeds[track[j]["id"]]
#     return crawl_speed
 
# def calculate_corners(friction):
#     speeds = {}
#     for seg in track:
#         if seg["type"] == "corner":
#             speeds[seg["id"]] = math.sqrt(friction * GRAVITY * seg["radius_m"]) + crawl_speed
#     return speeds
 
# def calculate_braking(corner_speeds):
#     for i, seg in enumerate(track):
#         if seg["type"] == "straight":
#             exit_speed = find_next_corner_speed(i, corner_speeds)
#             seg["target_speed"] = max_speed
#             seg["brake_m_before_next"] = round((max_speed**2 - exit_speed**2) / (2 * brake_rate), 2)
 
# def fuel_for_seg(v1, v2, d):
#     avg = (v1 + v2) / 2
#     return (K_BASE + K_DRAG * avg**2) * d
 
# def simulate_lap_fuel(corner_speeds):
#     total, spd = 0, max_speed
#     for i, seg in enumerate(track):
#         if seg["type"] == "straight":
#             ex = find_next_corner_speed(i, corner_speeds)
#             total += fuel_for_seg(spd, seg["target_speed"], seg["length_m"])
#             spd = ex
#         else:
#             spd = corner_speeds[seg["id"]]
#             total += fuel_for_seg(spd, spd, seg["length_m"])
#     return total
 
 
# current_weather = get_current_weather(0, weather)
# tyre_id, compound, friction = get_best_tyre(current_weather)
# initial_tyre_id = tyre_id
# corner_speeds = calculate_corners(friction)
# calculate_braking(corner_speeds)
# fuel_per_lap = simulate_lap_fuel(corner_speeds)
 
# approx_lap_time = sum(seg["length_m"] for seg in track) / max_speed
# print(f"Track: {level['track']['name']}")
# print(f"Starting weather: {current_weather}, tyre: {compound} (id={tyre_id})")
# print(f"Fuel per lap: {fuel_per_lap:.4f}L, Approx lap time: {approx_lap_time:.2f}s")
 
# print("\nWeather schedule:")
# elapsed = 0
# for c in weather:
#     print(f"  {c['condition']}: lap {elapsed/approx_lap_time:.1f} to {(elapsed+c['duration_s'])/approx_lap_time:.1f}")
#     elapsed += c["duration_s"]
 
 
# race_time = 0
# current_fuel = initial_fuel
# lap_data = []
 
# for lap_num in range(1, laps + 1):
#     new_weather = get_current_weather(race_time, weather)
#     weather_changed = new_weather != current_weather
#     current_weather = new_weather
 
#     if weather_changed:
#         tyre_id, compound, friction = get_best_tyre(current_weather)
#         corner_speeds = calculate_corners(friction)
#         calculate_braking(corner_speeds)
#         fuel_per_lap = simulate_lap_fuel(corner_speeds)
 
#     needs_fuel = current_fuel < fuel_per_lap * 2
#     needs_tyre = weather_changed
#     pit = {"enter": False}
 
#     if needs_fuel or needs_tyre:
#         pit = {"enter": True}
#         if needs_tyre:
#             pit["tyre_change_set_id"] = tyre_id
#         if needs_fuel:
#             refuel = round(min(tank_capacity - current_fuel, tank_capacity), 2)
#             pit["fuel_refuel_amount_l"] = refuel
#             current_fuel += refuel
#             print(f"Lap {lap_num}: pit | weather={current_weather} | fuel+{refuel}L | tyre change={needs_tyre}")
 
#     current_fuel -= fuel_per_lap
#     race_time += approx_lap_time
 
#     segments = []
#     for seg in track:
#         if seg["type"] == "straight":
#             segments.append({
#                 "id": seg["id"],
#                 "type": "straight",
#                 "target_m/s": seg["target_speed"],
#                 "brake_start_m_before_next": seg["brake_m_before_next"]
#             })
#         else:
#             segments.append({"id": seg["id"], "type": "corner"})
 
#     lap_data.append({"lap": lap_num, "segments": segments, "pit": pit})
  
# submission = {"initial_tyre_id": initial_tyre_id, "laps": lap_data}
# with open("submission3.txt", "w") as f:
#     json.dump(submission, f, indent=2)
 
# print(f"\nTotal race time: {race_time:.2f}s (reference: {race['time_reference_s']}s)")

import json
import math

GRAVITY = 9.8
K_BASE = 0.0005
K_DRAG = 0.0000000015

with open("3.txt", "r") as f:
    level = json.load(f)

car = level["car"]
race = level["race"]
track = level["track"]["segments"]
tyre_props = level["tyres"]["properties"]
available_sets = level["available_sets"]
weather_conditions = level["weather"]["conditions"]

accel = car["accel_m/se2"]
brake_dec = car["brake_m/se2"]
max_speed = car["max_speed_m/s"]
crawl_speed = car["crawl_constant_m/s"]
pit_exit_speed = race["pit_exit_speed_m/s"]
initial_fuel = car["initial_fuel_l"]
tank_capacity = car["fuel_tank_capacity_l"]
laps = race["laps"]

# ---------- Helper functions ----------
def find_min_next_corner_speed(track, i, corner_speeds):
    """Look ahead until next straight, return the minimum corner speed."""
    min_spd = None
    for j in range(i + 1, len(track)):
        if track[j]["type"] == "corner":
            spd = corner_speeds[track[j]["id"]]
            min_spd = spd if min_spd is None else min(min_spd, spd)
        else:
            break
    return min_spd if min_spd is not None else crawl_speed

def get_weather_at_time(race_time, weather_conditions):
    elapsed = 0
    while True:
        for cond in weather_conditions:
            elapsed += cond["duration_s"]
            if race_time < elapsed:
                return cond

def get_best_tyre_for_weather(weather):
    best_id = None
    best_friction = -1
    best_compound = None
    for ts in available_sets:
        compound = ts["compound"]
        props = tyre_props[compound]
        friction = props["life_span"] * props[f"{weather}_friction_multiplier"]
        if friction > best_friction:
            best_friction = friction
            best_id = ts["ids"][0]
            best_compound = compound
    return best_id, best_compound, best_friction

def calculate_corner_speeds(friction):
    corner_speeds = {}
    for seg in track:
        if seg["type"] == "corner":
            radius = seg["radius_m"]
            max_cs = math.sqrt(friction * GRAVITY * radius) + crawl_speed
            corner_speeds[seg["id"]] = max_cs
    return corner_speeds

def calculate_braking_points(track, corner_speeds):
    for i, seg in enumerate(track):
        if seg["type"] == "straight":
            exit_speed = find_min_next_corner_speed(track, i, corner_speeds)
            length = seg["length_m"]
            braking_dist = (max_speed**2 - exit_speed**2) / (2 * brake_dec)
            braking_dist = min(braking_dist, length)
            seg["target_speed"] = max_speed
            seg["brake_m_before_next"] = round(braking_dist, 2)
            seg["exit_speed"] = exit_speed

def fuel_for_segment(v_entry, v_exit, dist):
    avg = (v_entry + v_exit) / 2
    return (K_BASE + K_DRAG * avg**2) * dist

def simulate_lap(track, corner_speeds, start_speed, accel_mult, brake_mult):
    """Returns (lap_time, fuel_used, end_speed)"""
    time = 0.0
    fuel = 0.0
    current_speed = start_speed
    effective_accel = accel * accel_mult
    effective_brake = brake_dec * brake_mult

    for i, seg in enumerate(track):
        if seg["type"] == "straight":
            exit_speed = seg["exit_speed"]
            target = seg["target_speed"]
            brake_start = seg["brake_m_before_next"]
            length = seg["length_m"]

            # acceleration phase
            if target > current_speed:
                t_acc = (target - current_speed) / effective_accel
                d_acc = current_speed * t_acc + 0.5 * effective_accel * t_acc**2
            else:
                t_acc = 0
                d_acc = 0

            # cruise phase
            d_cruise = length - d_acc - brake_start
            if d_cruise < 0:
                d_cruise = 0
                brake_start = length - d_acc
                if brake_start < 0:
                    brake_start = 0
            t_cruise = d_cruise / target if target > 0 and d_cruise > 0 else 0

            # braking phase
            t_brake = (target - exit_speed) / effective_brake if target > exit_speed else 0

            time += t_acc + t_cruise + t_brake
            fuel += fuel_for_segment(current_speed, exit_speed, length)
            current_speed = exit_speed

        else:  # corner
            speed = corner_speeds[seg["id"]]
            # ensure we never enter a corner faster than its safe speed
            speed = min(current_speed, speed)
            time += seg["length_m"] / speed
            fuel += fuel_for_segment(speed, speed, seg["length_m"])
            current_speed = speed

    return time, fuel, current_speed

# ---------- Main simulation ----------
race_time = 0.0
current_fuel = initial_fuel
entry_speed = 0.0
lap_data = []

# Starting weather
weather_obj = get_weather_at_time(0, weather_conditions)
current_weather = weather_obj["condition"]
tyre_id, compound, friction = get_best_tyre_for_weather(current_weather)
initial_tyre_id = tyre_id

corner_speeds = calculate_corner_speeds(friction)
calculate_braking_points(track, corner_speeds)

print(f"Track: {level['track']['name']}")
print(f"Laps: {laps}")
print(f"Starting weather: {current_weather}, tyre: {compound} (id={tyre_id})")

for lap_num in range(1, laps + 1):
    # Weather at start of lap
    w = get_weather_at_time(race_time, weather_conditions)
    new_weather = w["condition"]
    weather_changed = (new_weather != current_weather)
    current_weather = new_weather
    accel_mult = w["acceleration_multiplier"]
    brake_mult = w["deceleration_multiplier"]

    if weather_changed:
        tyre_id, compound, friction = get_best_tyre_for_weather(current_weather)
        corner_speeds = calculate_corner_speeds(friction)
        calculate_braking_points(track, corner_speeds)
        print(f"Lap {lap_num}: Weather changed to {current_weather}, switching to {compound} (id={tyre_id})")

    # Simulate lap
    lap_time, lap_fuel, exit_speed = simulate_lap(track, corner_speeds, entry_speed, accel_mult, brake_mult)
    race_time += lap_time
    current_fuel -= lap_fuel

    # Pit decision
    pit = {"enter": False}
    needs_fuel = current_fuel < lap_fuel * 2.0
    needs_tyre_change = weather_changed

    if lap_num < laps and (needs_fuel or needs_tyre_change):
        pit = {"enter": True}
        if needs_tyre_change:
            pit["tyre_change_set_id"] = tyre_id
        if needs_fuel:
            refuel = round(tank_capacity - current_fuel, 2)
            if refuel > 0:
                pit["fuel_refuel_amount_l"] = refuel
                current_fuel += refuel
        # Add pit stop time
        pit_time = race["base_pit_stop_time_s"]
        if "tyre_change_set_id" in pit:
            pit_time += race["pit_tyre_swap_time_s"]
        if "fuel_refuel_amount_l" in pit:
            pit_time += pit["fuel_refuel_amount_l"] / race["pit_refuel_rate_l/s"]
        race_time += pit_time
        entry_speed = pit_exit_speed
        print(f"  Pit on lap {lap_num}: fuel={refuel if needs_fuel else 0}L, tyre_change={needs_tyre_change}")
    else:
        entry_speed = exit_speed

    # Build submission segments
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
            segments.append({"id": seg["id"], "type": "corner"})

    lap_data.append({"lap": lap_num, "segments": segments, "pit": pit})

# Write submission
submission = {"initial_tyre_id": initial_tyre_id, "laps": lap_data}
with open("submission3.txt", "w") as f:
    json.dump(submission, f, indent=2)

# Scoring estimate
base_score = 500000 * (race["time_reference_s"] / race_time) ** 3
total_fuel_used = initial_fuel + sum(
    l["pit"].get("fuel_refuel_amount_l", 0) for l in lap_data if l["pit"]["enter"]
)
fuel_bonus = -500000 * (1 - total_fuel_used / race["fuel_soft_cap_limit_l"]) ** 2 + 500000
final_score = base_score + fuel_bonus

print(f"\n{'='*50}")
print(f"Total race time: {race_time:.2f}s (ref: {race['time_reference_s']}s)")
print(f"Total fuel used: {total_fuel_used:.2f}L (soft cap: {race['fuel_soft_cap_limit_l']}L)")
print(f"Base score: {base_score:,.0f}")
print(f"Fuel bonus: {fuel_bonus:,.0f}")
print(f"Final score: {final_score:,.0f}")
print("Submission written to submission3.txt")