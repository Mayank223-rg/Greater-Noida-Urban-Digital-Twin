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


# ============================================================
# EVALUATION CONFIGURATION
# ============================================================

SEED = 42
EPISODE_SECONDS = 86400
MODEL_PATH = (
    PROJECT_ROOT
    / "backend"
    / "models"
    / "ppo"
    / "ppo_greater_noida_10000.zip"
)

OUTPUT_DIR = (
    PROJECT_ROOT
    / "backend"
    / "data"
    / "processed"
    / "rl_evaluation"
)

MAX_AGENT_DECISIONS = 50000


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    summary_json = OUTPUT_DIR / f"ppo_evaluation_seed_{SEED}.json"
    summary_csv = OUTPUT_DIR / f"ppo_evaluation_seed_{SEED}.csv"
    decisions_csv = OUTPUT_DIR / f"ppo_decisions_seed_{SEED}.csv"

    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            f"Trained PPO model not found:\n{MODEL_PATH}"
        )

    print("\nPPO POLICY EVALUATION")
    print("=====================")
    print(f"Model: {MODEL_PATH}")
    print(f"Traffic seed: {SEED}")
    print(f"Simulation horizon: {EPISODE_SECONDS} seconds")
    print("Policy action selection: deterministic")
    print("Controller: trained PPO")

    env = GreaterNoidaTrafficEnv(
        max_episode_seconds=EPISODE_SECONDS,
        seed=SEED,
    )

    model = None
    start_time = time.time()

    decision_rows = []
    action_counts = {0: 0, 1: 0}
    forced_max_green_switches = 0
    requested_switches = 0
    total_agent_reward = 0.0
    total_action_simulation_seconds = 0
    done = False

    try:
        model = PPO.load(str(MODEL_PATH), device="cpu")
        observation, reset_info = env.reset(seed=SEED)

        print("\nEnvironment initialized.")
        print(f"Junction: {reset_info['junction_id']}")
        print(f"Observation shape: {observation.shape}")
        print(f"Mapped internal lanes: {reset_info['mapped_internal_lanes']}")

        decision_number = 0
        final_info = None

        while not done:
            decision_number += 1

            if decision_number > MAX_AGENT_DECISIONS:
                raise RuntimeError(
                    "Safety stop: exceeded maximum agent decisions. "
                    "Check whether the environment is advancing simulation time."
                )

            action, _ = model.predict(
                observation,
                deterministic=True,
            )
            action = int(np.asarray(action).item())

            (
                next_observation,
                reward,
                terminated,
                truncated,
                info,
            ) = env.step(action)

            done = bool(terminated or truncated)
            observation = next_observation
            final_info = info

            action_counts[action] += 1
            total_agent_reward += float(reward)
            total_action_simulation_seconds += int(
                info.get("action_simulation_seconds", 0)
            )

            if action == 1:
                requested_switches += 1

            if info.get("forced_switch_at_max_green", False):
                forced_max_green_switches += 1

            decision_rows.append(
                {
                    "decision": decision_number,
                    "simulation_time_seconds": info.get("simulation_time"),
                    "action": action,
                    "action_name": (
                        "extend_green" if action == 0 else "request_switch"
                    ),
                    "reward": float(reward),
                    "phase": info.get("phase"),
                    "action_simulation_seconds": info.get(
                        "action_simulation_seconds", 0
                    ),
                    "switch_requested": info.get("switch_requested"),
                    "forced_switch_at_max_green": info.get(
                        "forced_switch_at_max_green"
                    ),
                    "queue_vehicle_seconds": info.get(
                        "queue_vehicle_seconds"
                    ),
                    "waiting_time_integral": info.get(
                        "waiting_time_integral"
                    ),
                    "junction_crossings": info.get(
                        "junction_crossings_this_episode"
                    ),
                }
            )

            if decision_number % 1000 == 0:
                print(
                    f"Decisions: {decision_number}; "
                    f"simulation time: {info.get('simulation_time')} sec; "
                    f"crossings: "
                    f"{info.get('junction_crossings_this_episode')}"
                )

        elapsed_wall_seconds = time.time() - start_time

        if final_info is None:
            raise RuntimeError("Evaluation ended without final environment info.")

        # Save one row per agent decision for traceability.
        if decision_rows:
            with decisions_csv.open(
                "w", newline="", encoding="utf-8"
            ) as file:
                writer = csv.DictWriter(
                    file,
                    fieldnames=list(decision_rows[0].keys()),
                )
                writer.writeheader()
                writer.writerows(decision_rows)

        simulation_seconds = int(final_info.get("simulation_time", 0))

        summary = {
            "controller": "PPO",
            "model_file": str(MODEL_PATH),
            "seed": SEED,
            "requested_simulation_horizon_seconds": EPISODE_SECONDS,
            "actual_simulation_seconds": simulation_seconds,
            "episode_completed": bool(terminated),
            "episode_truncated": bool(truncated),
            "agent_decisions": decision_number,
            "action_counts": {
                "extend_green": action_counts[0],
                "request_switch": action_counts[1],
            },
            "requested_switch_actions": requested_switches,
            "forced_switches_at_max_green": forced_max_green_switches,
            "total_agent_reward": round(total_agent_reward, 6),
            "environment_total_reward": final_info.get("total_reward"),
            "queue_vehicle_seconds": final_info.get(
                "queue_vehicle_seconds"
            ),
            "waiting_time_integral": final_info.get(
                "waiting_time_integral"
            ),
            "junction_crossings": final_info.get(
                "junction_crossings_this_episode"
            ),
            "crossings_by_incoming": final_info.get(
                "junction_crossings_by_incoming"
            ),
            "internal_lane_entries": final_info.get("internal_lane_entries"),
            "unconfirmed_exits": final_info.get("unconfirmed_exits"),
            "pending_crossings_at_end": final_info.get("pending_crossings"),
            "action_simulation_seconds_total": total_action_simulation_seconds,
            "wall_clock_evaluation_seconds": round(
                elapsed_wall_seconds, 2
            ),
            "completed_at": datetime.now().isoformat(timespec="seconds"),
            "decision_log_csv": str(decisions_csv),
            "status": "completed",
            "comparison_note": (
                "Compare against the fixed-time baseline only when seed, "
                "network, route file, simulation horizon, junction, and "
                "metric definitions match."
            ),
        }

        with summary_json.open("w", encoding="utf-8") as file:
            json.dump(summary, file, indent=4)

        with summary_csv.open(
            "w", newline="", encoding="utf-8"
        ) as file:
            writer = csv.DictWriter(
                file,
                fieldnames=list(summary.keys()),
            )
            writer.writeheader()
            writer.writerow(
                {
                    key: (
                        json.dumps(value)
                        if isinstance(value, (dict, list))
                        else value
                    )
                    for key, value in summary.items()
                }
            )

        print("\nPPO EVALUATION COMPLETED")
        print("=========================")
        print(f"Simulation seconds: {simulation_seconds}")
        print(f"Agent decisions: {decision_number}")
        print(f"Extend-green actions: {action_counts[0]}")
        print(f"Switch-request actions: {action_counts[1]}")
        print(f"Forced max-green switches: {forced_max_green_switches}")
        print(f"Total agent reward: {total_agent_reward:.6f}")
        print(
            "Queue vehicle-seconds: "
            f"{final_info.get('queue_vehicle_seconds')}"
        )
        print(
            "Waiting-time integral: "
            f"{final_info.get('waiting_time_integral')}"
        )
        print(
            "Confirmed junction crossings: "
            f"{final_info.get('junction_crossings_this_episode')}"
        )
        print(
            "Internal lane entries: "
            f"{final_info.get('internal_lane_entries')}"
        )
        print(
            "Unconfirmed exits: "
            f"{final_info.get('unconfirmed_exits')}"
        )
        print(
            "Pending crossings: "
            f"{final_info.get('pending_crossings')}"
        )
        print(f"Summary JSON: {summary_json}")
        print(f"Summary CSV: {summary_csv}")
        print(f"Decision log: {decisions_csv}")

        print(
            "\nDo not conclude that PPO is better from reward alone. "
            "Compare the traffic metrics against the fixed-time baseline."
        )

    except Exception:
        print("\nPPO EVALUATION FAILED")
        traceback.print_exc()
        raise

    finally:
        env.close()


if __name__ == "__main__":
    main()
