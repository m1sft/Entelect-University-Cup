# Entelect University Cup

My Python solutions for the Entelect University Cup race strategy challenge. Each level gives a JSON description of a car, track, tyres and weather, and the solution writes a race plan: target speeds, braking points and pit stops.

## Levels

| Level | Track | Laps | What the solution handles |
|---|---|---|---|
| [1](level-1) | Neo Kyalami | 50 | Tyre choice, corner speeds, braking points |
| [2](level-2) | Silverstone | 60 | Level 1, plus a refuelling stop |
| [3](level-3) | Spa-Francorchamps | 70 | Changing weather, tyre swaps, refuelling |
| [4](level-4) | Circuit de Monaco | 80 | Level 3, plus tyre wear |

## Running

Requires Python 3, with no extra packages.

```bash
python level-1/solve.py
```

Each level folder contains:

- `solve.py`: the solution
- `input.txt`: the level data (JSON)
- `submission.txt`: the generated race plan (JSON), overwritten on each run

## Approach

- **Corner speed:** `sqrt(friction * g * radius) + crawl_speed`
- **Braking distance:** `(v_max² - v_corner²) / (2 * braking_rate)`
- **Straights:** target the car's maximum speed
- **Weather (levels 3 and 4):** re-pick tyres and recalculate speeds when conditions change

## Possible improvements

- Levels 2 and 3 use more fuel than the soft cap, so lower target speeds are worth testing.
- Level 2 calculates a fuel-saving speed but does not use it in the submission.
- Shared physics code could move into one module.
