from pathlib import Path
import csv
import json
import sys
import traceback

import traci

# Import the validated environment so the baseline uses exactly the same
# junction mapping, crossing tracker, and metric calculations.
SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from rl_environment import GreaterNoidaTrafficEnv


SIMULATION_SECONDS = 86400
RANDOM_SEED = 42


def main():
    env = GreaterNoidaTrafficEnv(
        max_episode_seconds=SIMULATION_SECONDS,
        seed=RANDOM_SEED,
    )

    output_dir = (
        SCRIPT_DIR.parent
        / "data"
        / "processed"
        / "rl_evaluation"
    )
    output_dir.mkdir(parents=True, exist_ok=True)

    json_path = output_dir / "fixed_time_baseline_seed_42.json"
    csv_path = output_dir / "fixed_time_baseline_seed_42.csv"

    print("\nFIXED-TIME BASELINE EVALUATION")
    print("--------------------------------")
    print("Controller: Existing SUMO fixed-time program")
    print("RL actions: None")
    print(f"Simulation horizon: {SIMULATION_SECONDS} seconds")
    print(f"Random seed: {RANDOM_SEED}")
    print(f"Junction: {env.__class__.__module__}")

    try:
        # Start SUMO using the same validated configuration as the RL env.
        env._start_sumo()

        initial_phase = traci.trafficlight.getPhase(
            "cluster_4223729219_9840476040"
        )
        initial_program = traci.trafficlight.getProgram(
            "cluster_4223729219_9840476040"
        )

        print(f"Initial signal phase: {initial_phase}")
        print(f"Signal program: {initial_program}")
        print(
            "Mapped internal lanes:",
            len(env.internal_lane_to_movement),
        )

        max_queue_vehicles = 0
        max_waiting_time_sum = 0.0
        completed_steps = 0

        # SUMO's departed/arrived counters report the current simulation
        # step, so accumulate them across the entire run.
        cumulative_departed_vehicles = 0
        cumulative_arrived_vehicles = 0

        print("\nRunning fixed-time simulation...")

        while (
            env.elapsed_seconds < SIMULATION_SECONDS
            and traci.simulation.getMinExpectedNumber() > 0
        ):
            traci.simulationStep()
            env.elapsed_seconds += 1
            completed_steps += 1

            cumulative_departed_vehicles += (
                traci.simulation.getDepartedNumber()
            )
            cumulative_arrived_vehicles += (
                traci.simulation.getArrivedNumber()
            )

            crossings = env._update_junction_crossings()
            env._calculate_reward(crossings)

            queue_now, waiting_now = env._get_local_traffic_metrics()
            max_queue_vehicles = max(max_queue_vehicles, queue_now)
            max_waiting_time_sum = max(
                max_waiting_time_sum,
                waiting_now,
            )

            if completed_steps % 3600 == 0:
                print(
                    f"Progress: {env.elapsed_seconds}/{SIMULATION_SECONDS} "
                    f"seconds | crossings: {env.total_crossings}"
                )

        final_simulation_time = traci.simulation.getTime()
        active_vehicles = traci.vehicle.getIDCount()

        results = {
            "controller": "fixed_time",
            "junction_id": "cluster_4223729219_9840476040",
            "random_seed": RANDOM_SEED,
            "requested_simulation_seconds": SIMULATION_SECONDS,
            "completed_simulation_seconds": int(final_simulation_time),
            "simulation_steps": completed_steps,
            "signal_program": initial_program,
            "initial_phase": initial_phase,
            "mapped_internal_lanes": len(env.internal_lane_to_movement),
            "arrived_vehicles": int(cumulative_arrived_vehicles),
            "departed_vehicles": int(cumulative_departed_vehicles),
            "active_vehicles_at_end": int(active_vehicles),
            "junction_crossings": int(env.total_crossings),
            "internal_lane_entries": int(env.total_internal_entries),
            "unconfirmed_crossings": int(env.total_unconfirmed_exits),
            "pending_crossings_at_end": int(len(env.pending_crossings)),
            "crossings_by_incoming_edge": dict(env.crossings_by_incoming),
            "crossings_by_movement": {
                f"{incoming} -> {outgoing}": count
                for (incoming, outgoing), count
                in env.crossings_by_movement.items()
            },
            "queue_vehicle_seconds": float(
                env.total_queue_vehicle_seconds
            ),
            "waiting_time_integral": float(
                env.total_waiting_vehicle_seconds
            ),
            "max_simultaneous_queued_vehicles": int(max_queue_vehicles),
            "max_incoming_edge_waiting_time_sum": float(
                max_waiting_time_sum
            ),
            "cumulative_reward_using_shared_metric_formula": float(
                env.total_reward
            ),
        }

        with json_path.open("w", encoding="utf-8") as file:
            json.dump(results, file, indent=4)

        with csv_path.open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=list(results.keys()))
            writer.writeheader()
            writer.writerow({
                key: json.dumps(value) if isinstance(value, (dict, list))
                else value
                for key, value in results.items()
            })

        print("\nFIXED-TIME BASELINE RESULTS")
        print("---------------------------")
        print(f"Simulation time: {results['completed_simulation_seconds']} sec")
        print(f"Departed vehicles: {results['departed_vehicles']}")
        print(f"Arrived vehicles: {results['arrived_vehicles']}")
        print(f"Active vehicles at end: {results['active_vehicles_at_end']}")
        print(f"Verified junction crossings: {results['junction_crossings']}")
        print(f"Internal lane entries: {results['internal_lane_entries']}")
        print(f"Unconfirmed crossings: {results['unconfirmed_crossings']}")
        print(f"Pending crossings at end: {results['pending_crossings_at_end']}")
        print(f"Queue vehicle-seconds: {results['queue_vehicle_seconds']:.2f}")
        print(f"Waiting-time integral: {results['waiting_time_integral']:.2f}")
        print(
            "Maximum simultaneous queued vehicles: "
            f"{results['max_simultaneous_queued_vehicles']}"
        )
        print(
            "Cumulative reward (shared formula): "
            f"{results['cumulative_reward_using_shared_metric_formula']:.3f}"
        )

        print("\nCrossings by incoming edge:")
        for edge, count in results["crossings_by_incoming_edge"].items():
            print(f"  {edge}: {count}")

        print("\nSaved results:")
        print(json_path)
        print(csv_path)

        if final_simulation_time < SIMULATION_SECONDS:
            print(
                "\nNOTE: SUMO ended before 86400 seconds because it reported "
                "no expected vehicles."
            )

    except Exception:
        print("\nBASELINE EVALUATION FAILED")
        traceback.print_exc()
        raise

    finally:
        env.close()


if __name__ == "__main__":
    main()
