from pathlib import Path
import json
import sys
import traceback
from datetime import datetime

from stable_baselines3 import PPO
from stable_baselines3.common.monitor import Monitor

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parents[1]

if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from rl_environment import GreaterNoidaTrafficEnv


# This is a short integration smoke test, not the final research training run.
SEED = 42
EPISODE_SECONDS = 600
TOTAL_TIMESTEPS = 256

N_STEPS = 64
BATCH_SIZE = 64
LEARNING_RATE = 3e-4


def main():
    output_dir = (
        PROJECT_ROOT
        / "backend"
        / "models"
        / "ppo"
    )
    log_dir = (
        PROJECT_ROOT
        / "backend"
        / "data"
        / "processed"
        / "rl_training"
    )
    output_dir.mkdir(parents=True, exist_ok=True)
    log_dir.mkdir(parents=True, exist_ok=True)

    model_path = output_dir / "ppo_greater_noida_smoke_test"
    monitor_path = log_dir / "ppo_smoke_test_monitor.csv"
    summary_path = log_dir / "ppo_smoke_test_summary.json"

    print("\nPPO TRAINING PIPELINE - SHORT SMOKE TEST")
    print("----------------------------------------")
    print(f"Seed: {SEED}")
    print(f"Episode horizon: {EPISODE_SECONDS} simulation seconds")
    print(f"Requested PPO timesteps: {TOTAL_TIMESTEPS}")
    print(f"Rollout steps: {N_STEPS}")
    print(f"Batch size: {BATCH_SIZE}")
    print("Policy: MlpPolicy")
    print("Device: CPU")

    base_env = GreaterNoidaTrafficEnv(
        max_episode_seconds=EPISODE_SECONDS,
        seed=SEED,
    )
    env = Monitor(
        base_env,
        filename=str(monitor_path),
        info_keywords=(
            "queue_vehicle_seconds",
            "waiting_time_integral",
            "junction_crossings_this_episode",
            "internal_lane_entries",
            "unconfirmed_exits",
            "pending_crossings",
        ),
    )

    model = None
    training_error = None

    try:
        observation, reset_info = env.reset(seed=SEED)

        print("\nEnvironment reset successful.")
        print(f"Observation shape: {observation.shape}")
        print(f"Observation space: {env.observation_space}")
        print(f"Action space: {env.action_space}")
        print(f"Junction: {reset_info['junction_id']}")
        print(
            "Mapped internal lanes: "
            f"{reset_info['mapped_internal_lanes']}"
        )

        model = PPO(
            policy="MlpPolicy",
            env=env,
            learning_rate=LEARNING_RATE,
            n_steps=N_STEPS,
            batch_size=BATCH_SIZE,
            n_epochs=4,
            gamma=0.99,
            gae_lambda=0.95,
            clip_range=0.2,
            ent_coef=0.01,
            verbose=1,
            seed=SEED,
            device="cpu",
        )

        print("\nStarting short PPO pipeline test...")
        model.learn(
            total_timesteps=TOTAL_TIMESTEPS,
            progress_bar=False,
            reset_num_timesteps=True,
        )

        model.save(str(model_path))

        summary = {
            "run_type": "short_integration_smoke_test",
            "algorithm": "PPO",
            "policy": "MlpPolicy",
            "seed": SEED,
            "episode_horizon_seconds": EPISODE_SECONDS,
            "requested_timesteps": TOTAL_TIMESTEPS,
            "actual_timesteps": int(model.num_timesteps),
            "n_steps": N_STEPS,
            "batch_size": BATCH_SIZE,
            "learning_rate": LEARNING_RATE,
            "model_path": str(model_path),
            "monitor_csv": str(monitor_path),
            "completed_at": datetime.now().isoformat(timespec="seconds"),
            "status": "completed",
            "note": (
                "Pipeline validation only. This short run is not sufficient "
                "to claim that PPO has learned an effective traffic policy."
            ),
        }

        with summary_path.open("w", encoding="utf-8") as file:
            json.dump(summary, file, indent=4)

        print("\nPPO SMOKE TEST COMPLETED")
        print("------------------------")
        print(f"Actual timesteps: {model.num_timesteps}")
        print(f"Saved model: {model_path}.zip")
        print(f"Monitor log: {monitor_path}")
        print(f"Summary: {summary_path}")
        print(
            "\nIMPORTANT: This confirms the PPO/environment training pipeline "
            "runs. It does not establish policy improvement."
        )

    except Exception:
        training_error = traceback.format_exc()
        print("\nPPO SMOKE TEST FAILED")
        print(training_error)
        raise

    finally:
        env.close()


if __name__ == "__main__":
    main()
