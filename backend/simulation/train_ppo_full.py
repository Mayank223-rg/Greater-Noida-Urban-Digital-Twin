from pathlib import Path
import json
import sys
import time
import traceback
from datetime import datetime

import gymnasium
import stable_baselines3
import torch
from stable_baselines3 import PPO
from stable_baselines3.common.callbacks import CheckpointCallback
from stable_baselines3.common.monitor import Monitor

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parents[1]

if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from rl_environment import GreaterNoidaTrafficEnv


# ============================================================
# FULL TRAINING CONFIGURATION
# ============================================================

SEED = 42

# Use the full-day horizon so training sees the complete daily demand pattern.
EPISODE_SECONDS = 86400

# Initial training budget. This is a first real training run, not final tuning.
TOTAL_TIMESTEPS = 10000

# PPO rollout and optimization configuration.
N_STEPS = 256
BATCH_SIZE = 64
N_EPOCHS = 10
LEARNING_RATE = 3e-4
GAMMA = 0.99
GAE_LAMBDA = 0.95
CLIP_RANGE = 0.2
ENT_COEF = 0.01

CHECKPOINT_FREQUENCY = 2500


def main():
    model_dir = PROJECT_ROOT / "backend" / "models" / "ppo"
    training_dir = (
        PROJECT_ROOT
        / "backend"
        / "data"
        / "processed"
        / "rl_training"
    )
    checkpoint_dir = model_dir / "checkpoints"

    model_dir.mkdir(parents=True, exist_ok=True)
    training_dir.mkdir(parents=True, exist_ok=True)
    checkpoint_dir.mkdir(parents=True, exist_ok=True)

    model_path = model_dir / "ppo_greater_noida_10000"
    monitor_path = training_dir / "ppo_10000_monitor.csv"
    summary_path = training_dir / "ppo_10000_training_summary.json"

    print("\nGREATER NOIDA PPO TRAINING")
    print("==========================")
    print(f"Algorithm: PPO")
    print(f"Policy: MlpPolicy")
    print(f"Seed: {SEED}")
    print(f"Episode horizon: {EPISODE_SECONDS} simulation seconds")
    print(f"Training budget: {TOTAL_TIMESTEPS} agent decisions")
    print(f"Rollout steps: {N_STEPS}")
    print(f"Batch size: {BATCH_SIZE}")
    print(f"Optimization epochs: {N_EPOCHS}")
    print(f"Learning rate: {LEARNING_RATE}")
    print(f"Checkpoint frequency: {CHECKPOINT_FREQUENCY}")
    print("Device: CPU")
    print(f"Gymnasium: {gymnasium.__version__}")
    print(f"Stable-Baselines3: {stable_baselines3.__version__}")
    print(f"PyTorch: {torch.__version__}")

    print(
        "\nNote: PPO timesteps count agent decisions, not SUMO seconds. "
        "Each decision advances the simulator by a variable number of seconds."
    )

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

    callback = CheckpointCallback(
        save_freq=CHECKPOINT_FREQUENCY,
        save_path=str(checkpoint_dir),
        name_prefix="ppo_greater_noida",
        save_replay_buffer=False,
        save_vecnormalize=False,
        verbose=1,
    )

    model = None
    start_time = time.time()

    try:
        observation, reset_info = env.reset(seed=SEED)

        print("\nEnvironment initialized successfully.")
        print(f"Observation shape: {observation.shape}")
        print(f"Action space: {env.action_space}")
        print(f"Junction ID: {reset_info['junction_id']}")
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
            n_epochs=N_EPOCHS,
            gamma=GAMMA,
            gae_lambda=GAE_LAMBDA,
            clip_range=CLIP_RANGE,
            ent_coef=ENT_COEF,
            verbose=1,
            seed=SEED,
            device="cpu",
        )

        print("\nStarting PPO training...")
        model.learn(
            total_timesteps=TOTAL_TIMESTEPS,
            callback=callback,
            progress_bar=False,
            reset_num_timesteps=True,
        )

        model.save(str(model_path))

        elapsed_wall_seconds = time.time() - start_time

        summary = {
            "run_type": "initial_full_day_horizon_training",
            "algorithm": "PPO",
            "policy": "MlpPolicy",
            "seed": SEED,
            "episode_horizon_seconds": EPISODE_SECONDS,
            "requested_timesteps": TOTAL_TIMESTEPS,
            "actual_timesteps": int(model.num_timesteps),
            "n_steps": N_STEPS,
            "batch_size": BATCH_SIZE,
            "n_epochs": N_EPOCHS,
            "learning_rate": LEARNING_RATE,
            "gamma": GAMMA,
            "gae_lambda": GAE_LAMBDA,
            "clip_range": CLIP_RANGE,
            "ent_coef": ENT_COEF,
            "wall_clock_training_seconds": round(
                elapsed_wall_seconds, 2
            ),
            "model_path": str(model_path) + ".zip",
            "monitor_csv": str(monitor_path),
            "checkpoint_directory": str(checkpoint_dir),
            "completed_at": datetime.now().isoformat(timespec="seconds"),
            "status": "completed",
            "interpretation": (
                "Training completion does not prove policy improvement. "
                "Evaluate the saved PPO policy against fixed-time control "
                "using matched traffic seeds and the same metrics."
            ),
        }

        with summary_path.open("w", encoding="utf-8") as file:
            json.dump(summary, file, indent=4)

        print("\nPPO TRAINING COMPLETED")
        print("======================")
        print(f"Actual agent decisions: {model.num_timesteps}")
        print(f"Wall-clock time: {elapsed_wall_seconds / 60:.2f} minutes")
        print(f"Saved model: {model_path}.zip")
        print(f"Monitor log: {monitor_path}")
        print(f"Checkpoints: {checkpoint_dir}")
        print(f"Training summary: {summary_path}")
        print(
            "\nNEXT: Evaluate this saved policy against the fixed-time "
            "baseline. Do not interpret training reward alone as proof "
            "of improved traffic performance."
        )

    except Exception:
        print("\nPPO TRAINING FAILED")
        traceback.print_exc()
        raise

    finally:
        env.close()


if __name__ == "__main__":
    main()
