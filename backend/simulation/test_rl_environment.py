
from rl_environment import (
    GreaterNoidaTrafficEnv,
    INCOMING_EDGES
)

import traci


env = GreaterNoidaTrafficEnv(
    max_episode_seconds=86400,
    seed=42
)

max_vehicles = [0] * 5
max_halting = [0] * 5
max_waiting = [0.0] * 5

try:
    observation, info = env.reset()

    print("RUNNING 1-HOUR TRAFFIC DIAGNOSTIC")
    print("=" * 60)

    step_count = 0

    while True:

        # Alternate between extending green and requesting a switch.
        action = 1 if step_count % 6 == 5 else 0

        observation, reward, terminated, truncated, info = (
            env.step(action)
        )

        step_count += 1

        # Collect incoming-road traffic measurements.
        for i, edge in enumerate(INCOMING_EDGES):

            vehicles = traci.edge.getLastStepVehicleNumber(edge)
            halting = traci.edge.getLastStepHaltingNumber(edge)
            waiting = traci.edge.getWaitingTime(edge)

            max_vehicles[i] = max(max_vehicles[i], vehicles)
            max_halting[i] = max(max_halting[i], halting)
            max_waiting[i] = max(max_waiting[i], waiting)

        if step_count % 100 == 0:
            print(
                f"Time: {info['simulation_time']} | "
                f"Junction Crossings: "
                f"{info['junction_crossings_this_episode']} | "
                f"Queue: {info['last_step_metrics']['queue_vehicles']} | "
                f"Waiting: "
                f"{info['last_step_metrics']['waiting_time_sum']:.1f} | "
                f"Reward: {env.total_reward:.3f}"
            )

        if terminated or truncated:
            break

    # -----------------------------------------------------
    # INCOMING ROAD ACTIVITY
    # -----------------------------------------------------

    print("\nINCOMING ROAD ACTIVITY")
    print("-" * 60)

    for i, edge in enumerate(INCOMING_EDGES):
        print(
            f"{edge} | "
            f"Max vehicles: {max_vehicles[i]} | "
            f"Max queue: {max_halting[i]} | "
            f"Max waiting: {max_waiting[i]:.1f}"
        )

    # -----------------------------------------------------
    # FINAL JUNCTION RESULTS
    # -----------------------------------------------------

    print("\nFINAL JUNCTION RESULTS")
    print("=" * 60)

    print("Simulation seconds:", env.elapsed_seconds)

    print(
        "Total junction crossings:",
        env.total_crossings
    )

    print(
        "Internal lane entries:",
        env.total_internal_entries
    )

    print(
        "Unconfirmed exits:",
        env.total_unconfirmed_exits
    )

    print(
        "Pending crossings:",
        len(env.pending_crossings)
    )

    print("\nCROSSINGS BY INCOMING ROAD")

    for edge, count in sorted(env.crossings_by_incoming.items()):
        print(f"{edge}: {count}")

    print("\nREWARD AND TRAFFIC METRICS")

    print(
        "Queue vehicle-seconds:",
        round(env.total_queue_vehicle_seconds, 2)
    )

    print(
        "Waiting-time integral:",
        round(env.total_waiting_vehicle_seconds, 2)
    )

    print(
        "Total reward:",
        round(env.total_reward, 3)
    )

finally:
    env.close()
    print("\nSUMO closed.")

