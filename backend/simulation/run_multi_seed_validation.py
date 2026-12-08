from pathlib import Path
import csv
import json
import sys
import time
import traceback
from datetime import datetime

import numpy as np
from stable_baselines3 import PPO

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parents[1]
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from rl_environment import GreaterNoidaTrafficEnv

# New SUMO random seeds; seed 42 remains the existing pilot reference.
EVALUATION_SEEDS = [7, 21, 84, 123]
EPISODE_SECONDS = 86400
MODEL_PATH = PROJECT_ROOT / "backend" / "models" / "ppo" / "ppo_greater_noida_10000.zip"
OUTPUT_DIR = PROJECT_ROOT / "backend" / "data" / "processed" / "rl_evaluation"
MAX_AGENT_DECISIONS = 50000


def run_fixed_time(seed):
    env = GreaterNoidaTrafficEnv(max_episode_seconds=EPISODE_SECONDS, seed=seed)
    try:
        _, reset_info = env.reset(seed=seed)
        # No signal actions are sent: SUMO's existing fixed-time program runs.
        _, advanced = env._advance_simulation(EPISODE_SECONDS)
        return {
            "controller": "fixed_time",
            "seed": seed,
            "junction_id": reset_info["junction_id"],
            "simulation_seconds": int(env.elapsed_seconds),
            "advanced_seconds": int(advanced),
            "queue_vehicle_seconds": float(env.total_queue_vehicle_seconds),
            "waiting_time_integral": float(env.total_waiting_vehicle_seconds),
            "junction_crossings": int(env.total_crossings),
            "internal_lane_entries": int(env.total_internal_entries),
            "unconfirmed_exits": int(env.total_unconfirmed_exits),
            "pending_crossings": int(len(env.pending_crossings)),
            "cumulative_reward": float(env.total_reward),
            "crossings_by_incoming": dict(env.crossings_by_incoming),
        }
    finally:
        env.close()


def run_ppo(seed, model):
    env = GreaterNoidaTrafficEnv(max_episode_seconds=EPISODE_SECONDS, seed=seed)
    try:
        observation, reset_info = env.reset(seed=seed)
        decisions = 0
        action_counts = {0: 0, 1: 0}
        forced_switches = 0
        requested_switches = 0
        agent_reward = 0.0
        done = False
        terminated = False
        truncated = False
        final_info = None

        while not done:
            decisions += 1
            if decisions > MAX_AGENT_DECISIONS:
                raise RuntimeError(
                    f"Seed {seed}: exceeded {MAX_AGENT_DECISIONS} agent decisions."
                )

            action, _ = model.predict(observation, deterministic=True)
            action = int(np.asarray(action).item())
            observation, reward, terminated, truncated, info = env.step(action)
            done = bool(terminated or truncated)
            final_info = info
            action_counts[action] += 1
            agent_reward += float(reward)

            if action == 1:
                requested_switches += 1
            if info.get("forced_switch_at_max_green", False):
                forced_switches += 1

        if final_info is None:
            raise RuntimeError(f"Seed {seed}: no final PPO metrics returned.")

        return {
            "controller": "PPO",
            "seed": seed,
            "junction_id": reset_info["junction_id"],
            "simulation_seconds": int(final_info["simulation_time"]),
            "episode_terminated": bool(terminated),
            "episode_truncated": bool(truncated),
            "agent_decisions": decisions,
            "extend_green_actions": action_counts[0],
            "switch_request_actions": action_counts[1],
            "forced_max_green_switches": forced_switches,
            "requested_switches": requested_switches,
            "queue_vehicle_seconds": float(final_info["queue_vehicle_seconds"]),
            "waiting_time_integral": float(final_info["waiting_time_integral"]),
            "junction_crossings": int(final_info["junction_crossings_this_episode"]),
            "internal_lane_entries": int(final_info["internal_lane_entries"]),
            "unconfirmed_exits": int(final_info["unconfirmed_exits"]),
            "pending_crossings": int(final_info["pending_crossings"]),
            "cumulative_reward": float(final_info["total_reward"]),
            "agent_reward_sum": float(agent_reward),
            "crossings_by_incoming": final_info["junction_crossings_by_incoming"],
        }
    finally:
        env.close()


def reduction_percent(baseline, controlled):
    if baseline == 0:
        return None
    return (baseline - controlled) / baseline * 100.0


def write_csv(path, rows):
    if not rows:
        return
    fields = []
    seen = set()
    for row in rows:
        for key in row:
            if key not in seen:
                seen.add(key)
                fields.append(key)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({
                key: json.dumps(value) if isinstance(value, (dict, list)) else value
                for key, value in row.items()
            })


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    if not MODEL_PATH.exists():
        raise FileNotFoundError(f"Trained PPO model not found: {MODEL_PATH}")

    print("\nPAIRED MULTI-SEED PPO VALIDATION")
    print("================================")
    print(f"Model: {MODEL_PATH}")
    print(f"Seeds: {EVALUATION_SEEDS}")
    print(f"Horizon per run: {EPISODE_SECONDS} simulation seconds")
    print("Controllers: existing fixed-time program and trained PPO")
    print("PPO action selection: deterministic")
    print(
        "The network and route file remain constant. SUMO's random seed "
        "changes between scenarios; the route-demand file is not regenerated."
    )

    model = PPO.load(str(MODEL_PATH), device="cpu")
    rows = []
    start = time.time()

    for index, seed in enumerate(EVALUATION_SEEDS, start=1):
        print(f"\n[{index}/{len(EVALUATION_SEEDS)}] SEED {seed}")
        print("-" * 42)

        print("Running fixed-time controller...")
        fixed = run_fixed_time(seed)
        rows.append(fixed)
        print(
            f"Fixed-time: queue={fixed['queue_vehicle_seconds']:.0f}, "
            f"waiting={fixed['waiting_time_integral']:.0f}, "
            f"crossings={fixed['junction_crossings']}, "
            f"simulated={fixed['simulation_seconds']} sec"
        )

        print("Running PPO controller...")
        ppo = run_ppo(seed, model)
        rows.append(ppo)
        print(
            f"PPO:        queue={ppo['queue_vehicle_seconds']:.0f}, "
            f"waiting={ppo['waiting_time_integral']:.0f}, "
            f"crossings={ppo['junction_crossings']}, "
            f"simulated={ppo['simulation_seconds']} sec"
        )

        q_pct = reduction_percent(
            fixed["queue_vehicle_seconds"], ppo["queue_vehicle_seconds"]
        )
        w_pct = reduction_percent(
            fixed["waiting_time_integral"], ppo["waiting_time_integral"]
        )
        print(f"Paired reduction: queue={q_pct}%; waiting={w_pct}%")

    paired = []
    for seed in EVALUATION_SEEDS:
        fixed = next(r for r in rows if r["seed"] == seed and r["controller"] == "fixed_time")
        ppo = next(r for r in rows if r["seed"] == seed and r["controller"] == "PPO")
        paired.append({
            "seed": seed,
            "fixed_queue_vehicle_seconds": fixed["queue_vehicle_seconds"],
            "ppo_queue_vehicle_seconds": ppo["queue_vehicle_seconds"],
            "queue_reduction_percent": reduction_percent(
                fixed["queue_vehicle_seconds"], ppo["queue_vehicle_seconds"]
            ),
            "fixed_waiting_time_integral": fixed["waiting_time_integral"],
            "ppo_waiting_time_integral": ppo["waiting_time_integral"],
            "waiting_reduction_percent": reduction_percent(
                fixed["waiting_time_integral"], ppo["waiting_time_integral"]
            ),
            "fixed_crossings": fixed["junction_crossings"],
            "ppo_crossings": ppo["junction_crossings"],
            "fixed_simulation_seconds": fixed["simulation_seconds"],
            "ppo_simulation_seconds": ppo["simulation_seconds"],
        })

    aggregate = {}
    for metric in ("queue_reduction_percent", "waiting_reduction_percent"):
        values = [r[metric] for r in paired if r[metric] is not None]
        aggregate[metric] = {
            "mean": float(np.mean(values)) if values else None,
            "sample_standard_deviation": (
                float(np.std(values, ddof=1)) if len(values) > 1 else None
            ),
            "minimum": min(values) if values else None,
            "maximum": max(values) if values else None,
            "valid_seed_count": len(values),
        }

    elapsed = time.time() - start
    detailed_csv = OUTPUT_DIR / "multi_seed_controller_results.csv"
    paired_csv = OUTPUT_DIR / "multi_seed_paired_comparison.csv"
    summary_json = OUTPUT_DIR / "multi_seed_validation_summary.json"

    write_csv(detailed_csv, rows)
    write_csv(paired_csv, paired)

    summary = {
        "experiment": "paired_multi_seed_fixed_time_vs_PPO",
        "seeds": EVALUATION_SEEDS,
        "episode_horizon_seconds": EPISODE_SECONDS,
        "model_path": str(MODEL_PATH),
        "network_and_route_file_held_constant": True,
        "sumo_random_seed_varied": True,
        "route_demand_regenerated_per_seed": False,
        "ppo_action_selection": "deterministic",
        "paired_results": paired,
        "aggregate_percentage_reductions": aggregate,
        "wall_clock_seconds": round(elapsed, 2),
        "completed_at": datetime.now().isoformat(timespec="seconds"),
        "status": "completed",
        "interpretation": (
            "These results estimate performance across the listed SUMO "
            "random seeds for the fixed route-demand file. They do not "
            "establish generalisation to independently generated traffic "
            "demand patterns or real-world traffic."
        ),
    }
    with summary_json.open("w", encoding="utf-8") as f:
        json.dump(summary, f, indent=4)

    print("\nMULTI-SEED VALIDATION COMPLETED")
    print("================================")
    for metric, values in aggregate.items():
        print(f"\n{metric}")
        print(f"  Mean: {values['mean']}")
        print(f"  Sample standard deviation: {values['sample_standard_deviation']}")
        print(f"  Minimum: {values['minimum']}")
        print(f"  Maximum: {values['maximum']}")

    print("\nSaved files:")
    print(detailed_csv)
    print(paired_csv)
    print(summary_json)
    print("\nDo not select only the best-performing seed.")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        print("\nMULTI-SEED VALIDATION FAILED")
        traceback.print_exc()
        raise
