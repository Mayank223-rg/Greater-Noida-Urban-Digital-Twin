from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT / "backend" / "simulation"))

from rl_environment import GreaterNoidaTrafficEnv, JUNCTION_ID
import traci


def run_transition_test():
    print("\nTEST 1: Minimum-green and all three yellow transitions")
    env = GreaterNoidaTrafficEnv(
        max_episode_seconds=300,
        seed=42,
        min_green_seconds=10,
        max_green_seconds=60,
    )

    try:
        observation, reset_info = env.reset()
        phase = traci.trafficlight.getPhase(JUNCTION_ID)
        assert phase == 0, f"Expected initial phase 0, got {phase}"

        expected_phases = [2, 4, 0]
        previous_time = traci.simulation.getTime()

        for expected in expected_phases:
            _, _, terminated, truncated, info = env.step(1)
            current_time = traci.simulation.getTime()
            actual_phase = traci.trafficlight.getPhase(JUNCTION_ID)
            duration = current_time - previous_time

            print(
                f"Transition -> phase {actual_phase}; "
                f"simulated seconds: {duration:.0f}; "
                f"green elapsed: {info['green_elapsed_seconds']}"
            )

            assert actual_phase == expected, (
                f"Expected green phase {expected}, got {actual_phase}"
            )
            assert duration >= 13, (
                f"Minimum green + yellow should take at least 13s; got {duration}"
            )
            assert not terminated and not truncated, (
                "Simulation ended unexpectedly during transition test."
            )
            previous_time = current_time

        print("PASS: 0->1->2, 2->3->4, and 4->5->0 transitions completed.")
    finally:
        env.close()


def run_max_green_test():
    print("\nTEST 2: Maximum-green limit")
    env = GreaterNoidaTrafficEnv(
        max_episode_seconds=600,
        seed=42,
        min_green_seconds=10,
        max_green_seconds=60,
        green_extension_seconds=5,
    )

    try:
        env.reset()
        initial_green_start = traci.simulation.getTime()
        observed_max_green = 0.0
        auto_switched = False

        for _ in range(20):
            old_phase = traci.trafficlight.getPhase(JUNCTION_ID)
            _, _, terminated, truncated, info = env.step(0)

            if info["forced_switch_at_max_green"]:
                auto_switched = True

            if traci.isLoaded():
                phase_now = traci.trafficlight.getPhase(JUNCTION_ID)
                if phase_now in (0, 2, 4):
                    green_elapsed = (
                        traci.simulation.getTime() - env.green_start_time
                    )
                    observed_max_green = max(
                        observed_max_green, green_elapsed
                    )
                    assert green_elapsed <= 60.0, (
                        f"New green phase elapsed beyond cap: {green_elapsed}"
                    )

            print(
                f"Previous phase {old_phase} -> current {info['phase']}; "
                f"time {info['simulation_time']}; "
                f"max-cap transition {info['forced_switch_at_max_green']}; "
                f"green elapsed {info['green_elapsed_seconds']}"
            )

            if auto_switched:
                break
            if terminated or truncated:
                break

        assert auto_switched, (
            "The controller did not automatically switch at maximum green."
        )
        assert info["phase"] in (0, 2, 4), (
            "Controller did not finish on a green phase."
        )
        print(
            "PASS: maximum-green cap triggered a complete scheduled "
            "green/yellow transition."
        )
    finally:
        env.close()


if __name__ == "__main__":
    run_transition_test()
    run_max_green_test()
    print("\nALL SIGNAL TIMING TESTS PASSED.")
