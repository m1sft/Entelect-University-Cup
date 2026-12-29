import json
import math
from pathlib import Path

HERE = Path(__file__).parent

GRAVITY = 9.8
K_BASE = 0.0005
K_DRAG = 0.0000000015
K_STRAIGHT = 0.0000166
K_BRAKING = 0.0398
K_CORNER = 0.000265

with open(HERE / "input.txt", "r") as f:
    level = json.load(f)

car = level["car"]
race = level["race"]
track = level["track"]["segments"]
tyre_props = level["tyres"]["properties"]
available_sets = level["available_sets"]
weather_conditions = level["weather"]["conditions"]

print("Track:", level["track"]["name"])
print("Laps:", race["laps"])
print("Car max speed:", car["max_speed_m/s"])

accel = car["accel_m/se2"]
brake_rate = car["brake_m/se2"]
max_speed = car["max_speed_m/s"]
crawl_speed = car["crawl_constant_m/s"]
limp_speed = car["limp_constant_m/s"]
initial_fuel = car["initial_fuel_l"]
tank_capacity = car["fuel_tank_capacity_l"]
laps = race["laps"]

# Compound lookup: tyre_id -> compound name
COMPOUND_OF = {}
for s in available_sets:
    for tid in s["ids"]:
        COMPOUND_OF[tid] = s["compound"]

# ========== HELPER FUNCTIONS ==========

def find_min_next_corner_speed(track, i, corner_speeds):
    min_spd = None
    for j in range(i + 1, len(track)):
        if track[j]["type"] == "corner":
            spd = corner_speeds[track[j]["id"]]
            min_spd = spd if min_spd is None else min(min_spd, spd)
        else:
            break
    return min_spd if min_spd is not None else crawl_speed

# Weather cycle length
WEATHER_CYCLE = sum(w["duration_s"] for w in weather_conditions)

def get_weather_at_time(race_time):
    t = race_time % WEATHER_CYCLE
    elapsed = 0.0
    for condition in weather_conditions:
        elapsed += condition["duration_s"]
        if t < elapsed:
            return condition
    return weather_conditions[-1]

def get_best_tyre_for_weather(weather_condition, tyre_degradation):
    best_tyre_id = None
    best_score = -1
    best_compound = None

    for tyre_set in available_sets:
        compound = tyre_set["compound"]
        props = tyre_props[compound]

        for tid in tyre_set["ids"]:
            current_deg = tyre_degradation.get(tid, 0.0)
            if current_deg >= 1.0:
                continue

            remaining_life = 1.0 - current_deg
            friction_mult = props[f"{weather_condition}_friction_multiplier"]
            effective_friction = (BASE_FRICTIONS[compound] - current_deg) * friction_mult
            score = effective_friction * remaining_life

            if score > best_score:
                best_score = score
                best_tyre_id = tid
                best_compound = compound

    if best_tyre_id is None:
        raise RuntimeError("No usable tyre sets remain!")

    return best_tyre_id, best_compound

BASE_FRICTIONS = {
    "Soft": 1.8, "Medium": 1.7, "Hard": 1.6,
    "Intermediate": 1.2, "Wet": 1.1,
}

WEATHER_FRICTION_KEY = {
    "dry": "dry_friction_multiplier",
    "cold": "cold_friction_multiplier",
    "light_rain": "light_rain_friction_multiplier",
    "heavy_rain": "heavy_rain_friction_multiplier",
}

WEATHER_DEG_KEY = {
    "dry": "dry_degradation",
    "cold": "cold_degradation",
    "light_rain": "light_rain_degradation",
    "heavy_rain": "heavy_rain_degradation",
}

def current_tyre_friction(compound, weather_condition, total_degradation):
    base = BASE_FRICTIONS[compound]
    mult = tyre_props[compound][WEATHER_FRICTION_KEY[weather_condition]]
    return max(0.0, base - total_degradation) * mult

def calculate_corner_speeds(compound, weather_condition, total_degradation):
    friction = current_tyre_friction(compound, weather_condition, total_degradation)
    corner_speeds = {}
    for seg in track:
        if seg["type"] == "corner":
            radius = seg["radius_m"]
            # SAFE SQRT: clamp argument to >= 0
            arg = max(0.0, friction * GRAVITY * radius)
            max_cs = math.sqrt(arg) + crawl_speed
            corner_speeds[seg["id"]] = max_cs
    return corner_speeds

def calculate_braking_points(corner_speeds):
    for i, seg in enumerate(track):
        if seg["type"] == "straight":
            exit_speed = find_min_next_corner_speed(track, i, corner_speeds)
            length = seg["length_m"]
            braking_dist = (max_speed**2 - exit_speed**2) / (2 * brake_rate)
            braking_dist = min(braking_dist, length)
            seg["target_speed"] = max_speed
            seg["brake_m_before_next"] = round(braking_dist, 2)
            seg["exit_speed"] = exit_speed

def fuel_for_segment(entry_speed, exit_speed, distance):
    avg_speed = (entry_speed + exit_speed) / 2
    return (K_BASE + K_DRAG * avg_speed**2) * distance

def calculate_degradation_for_segment(seg, entry_speed, exit_speed, deg_rate):
    if seg["type"] == "straight":
        deg = deg_rate * seg["length_m"] * K_STRAIGHT
        if entry_speed > exit_speed:
            deg += ((entry_speed / 100)**2 - (exit_speed / 100)**2) * K_BRAKING * deg_rate
        return deg
    else:
        speed = seg.get("current_corner_speed", seg.get("max_corner_speed", crawl_speed))
        radius = seg["radius_m"]
        return K_CORNER * (speed**2 / radius) * deg_rate

def simulate_lap(compound, weather_condition, tyre_deg_at_lap_start, entry_speed):
    total_time = 0.0
    total_fuel = 0.0
    total_deg  = 0.0
    current_speed = entry_speed
    props = tyre_props[compound]
    deg_rate = props[WEATHER_DEG_KEY[weather_condition]]

    for i, seg in enumerate(track):
        running_deg = tyre_deg_at_lap_start + total_deg
        corner_speeds = calculate_corner_speeds(compound, weather_condition, running_deg)
        calculate_braking_points(corner_speeds)

        if seg["type"] == "straight":
            exit_speed = find_min_next_corner_speed(track, i, corner_speeds)
            length = seg["length_m"]
            target = max_speed

            accel_dist = max(0.0, (target**2 - current_speed**2) / (2 * accel))
            brake_dist = max(0.0, (target**2 - exit_speed**2) / (2 * brake_rate))

            if accel_dist + brake_dist > length:
                # Compute peak speed (avoid negative inside sqrt)
                numerator = (2 * accel * brake_rate * length
                             + brake_rate * current_speed**2
                             + accel * exit_speed**2)
                denominator = (accel + brake_rate)
                peak_sq = numerator / denominator
                peak_sq = max(peak_sq, exit_speed**2)  # clamp
                peak_speed = math.sqrt(peak_sq)
                peak_speed = min(peak_speed, max_speed)

                accel_dist = max(0.0, (peak_speed**2 - current_speed**2) / (2 * accel))
                brake_dist = length - accel_dist
                # Ensure brake_dist non‑negative
                if brake_dist < 0:
                    brake_dist = 0
                    accel_dist = length
                actual_exit = math.sqrt(max(0.0, peak_speed**2 - 2 * brake_rate * brake_dist))
                cruise_dist = 0.0
                cruise_speed = peak_speed
            else:
                cruise_dist = length - accel_dist - brake_dist
                actual_exit = exit_speed
                cruise_speed = target

            t_accel  = (cruise_speed - current_speed) / accel if cruise_speed > current_speed else 0.0
            t_cruise = cruise_dist / cruise_speed if cruise_speed > 0 and cruise_dist > 0 else 0.0
            t_brake  = (cruise_speed - actual_exit) / brake_rate if cruise_speed > actual_exit else 0.0
            total_time += t_accel + t_cruise + t_brake

            total_fuel += fuel_for_segment(current_speed, actual_exit, length)
            total_deg  += calculate_degradation_for_segment(seg, current_speed, actual_exit, deg_rate)

            seg["sim_exit_speed"] = actual_exit
            seg["sim_brake_dist"] = min(brake_dist, length)
            current_speed = actual_exit

        else:  # corner
            corner_speed = corner_speeds[seg["id"]]
            corner_speed = min(current_speed, corner_speed)
            seg["current_corner_speed"] = corner_speed

            total_time += seg["length_m"] / corner_speed
            total_fuel += fuel_for_segment(corner_speed, corner_speed, seg["length_m"])
            total_deg  += calculate_degradation_for_segment(seg, corner_speed, corner_speed, deg_rate)
            current_speed = corner_speed

    return total_time, total_fuel, total_deg, current_speed

# ========== MAIN RACE SIMULATION ==========

race_time = 0.0
current_fuel = initial_fuel
total_fuel_consumed = 0.0
lap_data = []
blowouts = 0
tyre_degradation = {}

starting_weather_obj = get_weather_at_time(0)
current_weather = starting_weather_obj["condition"]

tyre_id, compound = get_best_tyre_for_weather(current_weather, tyre_degradation)
initial_tyre_id = tyre_id
if tyre_id not in tyre_degradation:
    tyre_degradation[tyre_id] = 0.0

print(f"\nStarting weather: {current_weather}")
print(f"Starting tyre: {compound} (id={tyre_id})")

entry_speed = 0.0

for lap_num in range(1, laps + 1):
    w = get_weather_at_time(race_time)
    new_weather = w["condition"]
    weather_changed = new_weather != current_weather
    current_weather = new_weather

    if weather_changed:
        new_tyre_id, new_compound = get_best_tyre_for_weather(current_weather, tyre_degradation)
        tyre_id = new_tyre_id
        compound = new_compound
        if tyre_id not in tyre_degradation:
            tyre_degradation[tyre_id] = 0.0
        print(f"Lap {lap_num}: Weather -> {current_weather}, tyre -> {compound} (id={tyre_id})")

    lap_time, lap_fuel, lap_deg, exit_speed = simulate_lap(
        compound, current_weather, tyre_degradation[tyre_id], entry_speed
    )

    race_time     += lap_time
    current_fuel  -= lap_fuel
    total_fuel_consumed += lap_fuel
    tyre_degradation[tyre_id] += lap_deg

    if tyre_degradation[tyre_id] >= 1.0:
        blowouts += 1
        print(f"  BLOWOUT lap {lap_num}! Set {tyre_id} ({compound}) deg={tyre_degradation[tyre_id]:.4f}")

    tyre_almost_blown = tyre_degradation[tyre_id] > 0.85
    needs_fuel        = current_fuel < lap_fuel * 1.5
    needs_tyre_change = weather_changed or tyre_almost_blown

    pit = {"enter": False}

    if lap_num < laps and (needs_tyre_change or needs_fuel):
        pit = {"enter": True}

        if needs_tyre_change:
            new_tyre_id, new_compound = get_best_tyre_for_weather(current_weather, tyre_degradation)
            if new_tyre_id != tyre_id:
                pit["tyre_change_set_id"] = new_tyre_id
                tyre_id  = new_tyre_id
                compound = new_compound
                if tyre_id not in tyre_degradation:
                    tyre_degradation[tyre_id] = 0.0

        if needs_fuel:
            refuel_amount = round(tank_capacity - current_fuel, 2)
            if refuel_amount > 0.1:
                pit["fuel_refuel_amount_l"] = refuel_amount
                current_fuel += refuel_amount

        pit_time = race["base_pit_stop_time_s"]
        if "tyre_change_set_id" in pit:
            pit_time += race["pit_tyre_swap_time_s"]
        if "fuel_refuel_amount_l" in pit:
            pit_time += pit["fuel_refuel_amount_l"] / race["pit_refuel_rate_l/s"]
        race_time   += pit_time
        entry_speed  = race["pit_exit_speed_m/s"]
    else:
        entry_speed = exit_speed

    segments = []
    for seg in track:
        if seg["type"] == "straight":
            segments.append({
                "id":   seg["id"],
                "type": "straight",
                "target_m/s": seg["target_speed"],
                "brake_start_m_before_next": seg.get("sim_brake_dist", seg["brake_m_before_next"])
            })
        else:
            segments.append({"id": seg["id"], "type": "corner"})

    lap_data.append({"lap": lap_num, "segments": segments, "pit": pit})

    if lap_num % 10 == 0 or lap_num == 1:
        print(f"Lap {lap_num:2d}: {current_weather:10} tyre={tyre_id}({compound:12}) "
              f"deg={tyre_degradation[tyre_id]:.3f} fuel={current_fuel:.1f}L t={lap_time:.1f}s")

# ========== WRITE SUBMISSION ==========

submission = {"initial_tyre_id": initial_tyre_id, "laps": lap_data}
with open(HERE / "submission.txt", "w") as f:
    json.dump(submission, f, indent=2)

# ========== SCORING ESTIMATE ==========

base_score  = 500_000 * (race["time_reference_s"] / race_time) ** 3
fuel_bonus  = -500_000 * (1 - total_fuel_consumed / race["fuel_soft_cap_limit_l"]) ** 2 + 500_000
total_deg   = sum(tyre_degradation.values())
tyre_bonus  = 100_000 * total_deg - 50_000 * blowouts
final_score = base_score + fuel_bonus + tyre_bonus

print(f"\n{'='*52}")
print(f"Total race time:       {race_time:.2f}s (ref={race['time_reference_s']}s)")
print(f"Total fuel consumed:   {total_fuel_consumed:.2f}L (cap={race['fuel_soft_cap_limit_l']}L)")
print(f"Total tyre degradation:{total_deg:.4f}")
print(f"Blowouts:              {blowouts}")
print(f"Base score:            {base_score:,.0f}")
print(f"Fuel bonus:            {fuel_bonus:,.0f}")
print(f"Tyre bonus:            {tyre_bonus:,.0f}")
print(f"Final score estimate:  {final_score:,.0f}")
print(f"{'='*52}")
print("Submission written to submission.txt!")
