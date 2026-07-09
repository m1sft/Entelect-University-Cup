import json
import math
 
GRAVITY = 9.8
K_BASE = 0.0005
K_DRAG = 0.0000000015
K_CORNER = 0.000265
K_BASE = 0.0005
K_DRAG = 0.0000000015
 
with open("4.txt", "r") as f:
    level = json.load(f)
 
car = level["car"]
race = level["race"]
track = level["track"]["segments"]
tyre_props = level["tyres"]["properties"]
available_sets = level["available_sets"]
weather = level["weather"]["conditions"]
 
accel = car["accel_m/se2"]
brake_rate = car["brake_m/se2"]
max_speed = car["max_speed_m/s"]
crawl_speed = car["crawl_constant_m/s"]
limp_speed = car["limp_constant_m/s"]
initial_fuel = car["initial_fuel_l"]
tank_capacity = car["fuel_tank_capacity_l"]
laps = race["laps"]
  
def get_current_weather(race_time, weather_conditions):
    elapsed = 0
    while True:
        for condition in weather_conditions:
            elapsed += condition["duration_s"]
            if race_time < elapsed:
                return condition["condition"]
 
def get_best_tyre(weather_condition):
    best_id, best_friction, best_compound = None, -1, None
    for tyre_set in available_sets:
        compound = tyre_set["compound"]
        props = tyre_props[compound]
        friction = props["life_span"] * props[f"{weather_condition}_friction_multiplier"]
        if friction > best_friction:
            best_friction = friction
            best_id = tyre_set["ids"][0]
            best_compound = compound
    return best_id, best_compound, best_friction
 
def find_next_corner_speed(i, corner_speeds):
    for j in range(i + 1, len(track)):
        if track[j]["type"] == "corner":
            return corner_speeds[track[j]["id"]]
    return crawl_speed
 
def calculate_corners(friction):
    speeds = {}
    for seg in track:
        if seg["type"] == "corner":
            speeds[seg["id"]] = math.sqrt(friction * GRAVITY * seg["radius_m"]) + crawl_speed
    return speeds
 
def calculate_braking(corner_speeds):
    for i, seg in enumerate(track):
        if seg["type"] == "straight":
            exit_speed = find_next_corner_speed(i, corner_speeds)
            seg["target_speed"] = max_speed
            seg["brake_m_before_next"] = round((max_speed**2 - exit_speed**2) / (2 * brake_rate), 2)
 
def fuel_for_seg(v1, v2, d):
    avg = (v1 + v2) / 2
    return (K_BASE + K_DRAG * avg**2) * d
 
def simulate_lap_fuel(corner_speeds):
    total, spd = 0, max_speed
    for i, seg in enumerate(track):
        if seg["type"] == "straight":
            ex = find_next_corner_speed(i, corner_speeds)
            total += fuel_for_seg(spd, seg["target_speed"], seg["length_m"])
            spd = ex
        else:
            spd = corner_speeds[seg["id"]]
            total += fuel_for_seg(spd, spd, seg["length_m"])
    return total
 
 
current_weather = get_current_weather(0, weather)
tyre_id, compound, friction = get_best_tyre(current_weather)
initial_tyre_id = tyre_id
corner_speeds = calculate_corners(friction)
calculate_braking(corner_speeds)
fuel_per_lap = simulate_lap_fuel(corner_speeds)
 
approx_lap_time = sum(seg["length_m"] for seg in track) / max_speed
print(f"Track: {level['track']['name']}")
print(f"Starting weather: {current_weather}, tyre: {compound} (id={tyre_id})")
print(f"Fuel per lap: {fuel_per_lap:.4f}L, Approx lap time: {approx_lap_time:.2f}s")
 
print("\nWeather schedule:")
elapsed = 0
for c in weather:
    print(f"  {c['condition']}: lap {elapsed/approx_lap_time:.1f} to {(elapsed+c['duration_s'])/approx_lap_time:.1f}")
    elapsed += c["duration_s"]
 
 
race_time = 0
current_fuel = initial_fuel
lap_data = []
 
for lap_num in range(1, laps + 1):
    new_weather = get_current_weather(race_time, weather)
    weather_changed = new_weather != current_weather
    current_weather = new_weather
 
    if weather_changed:
        tyre_id, compound, friction = get_best_tyre(current_weather)
        corner_speeds = calculate_corners(friction)
        calculate_braking(corner_speeds)
        fuel_per_lap = simulate_lap_fuel(corner_speeds)
 
    needs_fuel = current_fuel < fuel_per_lap * 2
    needs_tyre = weather_changed
    pit = {"enter": False}
 
    if needs_fuel or needs_tyre:
        pit = {"enter": True}
        if needs_tyre:
            pit["tyre_change_set_id"] = tyre_id
        if needs_fuel:
            refuel = round(min(tank_capacity - current_fuel, tank_capacity), 2)
            pit["fuel_refuel_amount_l"] = refuel
            current_fuel += refuel
            print(f"Lap {lap_num}: pit | weather={current_weather} | fuel+{refuel}L | tyre change={needs_tyre}")
 
    current_fuel -= fuel_per_lap
    race_time += approx_lap_time
 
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
  
submission = {"initial_tyre_id": initial_tyre_id, "laps": lap_data}
with open("submission3.txt", "w") as f:
    json.dump(submission, f, indent=2)
 
print(f"\nTotal race time: {race_time:.2f}s (reference: {race['time_reference_s']}s)")
