from pathlib import Path
from collections import defaultdict

import gymnasium as gym
import numpy as np
import traci
from gymnasium import spaces


# =========================================================
# PROJECT CONFIGURATION
# =========================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

NETWORK_FILE = (
    PROJECT_ROOT
    / "backend/data/raw/real/roads/extracted/greater_noida.net.xml"
)

ROUTE_FILE = (
    PROJECT_ROOT
    / "backend/data/raw/synthetic/traffic/greater_noida_traffic.rou.xml"
)

JUNCTION_ID = "cluster_4223729219_9840476040"

INCOMING_EDGES = [
    "-1060931020#2",
    "-1072530326#2",
    "1060931020#0",
    "1072530326#1",
    "422632131#1",
]

GREEN_PHASES = [0, 2, 4]
YELLOW_PHASES = [1, 3, 5]

YELLOW_TO_GREEN = {
    1: 2,
    3: 4,
    5: 0,
}

GREEN_EXTENSION_SECONDS = 5
MIN_GREEN_SECONDS = 10
MAX_GREEN_SECONDS = 60
MAX_EPISODE_SECONDS = 86400

# Reward weights. These are initial tunable values, not learned parameters.
QUEUE_WEIGHT = 0.10
WAITING_WEIGHT = 0.001
THROUGHPUT_WEIGHT = 0.10


class GreaterNoidaTrafficEnv(gym.Env):
    """
    Gymnasium environment for controlling one SUMO traffic-light junction.

    Actions:
        0: Extend the current green phase by up to 5 seconds.
        1: Request a switch. The environment enforces minimum green time,
           then executes the existing SUMO yellow phase before the next green.

    Observation (19 values):
        5 incoming-edge vehicle counts
        5 incoming-edge halting-vehicle counts
        5 incoming-edge waiting-time sums
        3 green-phase indicators
        1 normalized elapsed-green-time value

    Throughput:
        A vehicle is counted only after it is observed on a mapped internal
        lane and subsequently observed on that movement's expected outgoing
        edge. Entries that cannot be confirmed are not rewarded.
    """

    metadata = {"render_modes": []}

    def __init__(
        self,
        max_episode_seconds=MAX_EPISODE_SECONDS,
        seed=42,
        min_green_seconds=MIN_GREEN_SECONDS,
        max_green_seconds=MAX_GREEN_SECONDS,
        green_extension_seconds=GREEN_EXTENSION_SECONDS,
    ):
        super().__init__()

        if min_green_seconds <= 0:
            raise ValueError("min_green_seconds must be positive.")
        if max_green_seconds < min_green_seconds:
            raise ValueError(
                "max_green_seconds must be >= min_green_seconds."
            )
        if green_extension_seconds <= 0:
            raise ValueError("green_extension_seconds must be positive.")

        self.max_episode_seconds = int(max_episode_seconds)
        self.seed_value = int(seed)
        self.min_green_seconds = int(min_green_seconds)
        self.max_green_seconds = int(max_green_seconds)
        self.green_extension_seconds = int(green_extension_seconds)

        self.action_space = spaces.Discrete(2)

        self.observation_space = spaces.Box(
            low=0.0,
            high=np.inf,
            shape=(19,),
            dtype=np.float32,
        )

        self.simulation_started = False
        self.episode_done = False
        self.elapsed_seconds = 0
        self.green_start_time = 0.0
        self.current_green_phase = 0

        # Junction movement tracking.
        self.internal_lane_to_movement = {}
        self.pending_crossings = {}
        self.crossings_by_incoming = defaultdict(int)
        self.crossings_by_movement = defaultdict(int)
        self.total_crossings = 0
        self.total_internal_entries = 0
        self.total_unconfirmed_exits = 0

        # Episode metrics.
        self.total_reward = 0.0
        self.total_queue_vehicle_seconds = 0.0
        self.total_waiting_vehicle_seconds = 0.0
        self.last_step_metrics = self._empty_metrics()

    @staticmethod
    def _empty_metrics():
        return {
            "queue_vehicles": 0,
            "waiting_time_sum": 0.0,
            "junction_crossings": 0,
            "queue_penalty": 0.0,
            "waiting_penalty": 0.0,
            "throughput_reward": 0.0,
        }

    # =====================================================
    # START SUMO AND VALIDATE THE JUNCTION
    # =====================================================

    def _start_sumo(self):
        if not NETWORK_FILE.exists():
            raise FileNotFoundError(f"SUMO network not found: {NETWORK_FILE}")
        if not ROUTE_FILE.exists():
            raise FileNotFoundError(f"SUMO route file not found: {ROUTE_FILE}")

        command = [
            "sumo",
            "--net-file", str(NETWORK_FILE),
            "--route-files", str(ROUTE_FILE),
            "--begin", "0",
            "--end", str(self.max_episode_seconds),
            "--step-length", "1",
            "--seed", str(self.seed_value),
            "--no-step-log", "true",
            "--time-to-teleport", "-1",
        ]

        traci.start(command)
        self.simulation_started = True

        if JUNCTION_ID not in traci.trafficlight.getIDList():
            raise RuntimeError("Selected traffic-light junction not found.")

        if traci.trafficlight.getProgram(JUNCTION_ID) != "0":
            raise RuntimeError("Unexpected traffic-light program.")

        controlled_links = traci.trafficlight.getControlledLinks(JUNCTION_ID)
        if len(controlled_links) != 20:
            raise RuntimeError(
                f"Expected 20 signal indices, got {len(controlled_links)}."
            )

        # Map each internal lane to the exact incoming/outgoing movement.
        self.internal_lane_to_movement = {}
        for connections in controlled_links:
            for incoming_lane, outgoing_lane, via_lane in connections:
                if not via_lane:
                    continue

                incoming_edge = traci.lane.getEdgeID(incoming_lane)
                outgoing_edge = traci.lane.getEdgeID(outgoing_lane)

                if incoming_edge not in INCOMING_EDGES:
                    raise RuntimeError(
                        f"Unexpected incoming edge in controlled link: "
                        f"{incoming_edge}"
                    )

                self.internal_lane_to_movement[via_lane] = (
                    incoming_edge,
                    outgoing_edge,
                )

        if len(self.internal_lane_to_movement) != 20:
            raise RuntimeError(
                "Expected 20 mapped internal lanes, got "
                f"{len(self.internal_lane_to_movement)}."
            )

        phase = traci.trafficlight.getPhase(JUNCTION_ID)
        if phase not in GREEN_PHASES:
            raise RuntimeError(
                f"Unexpected initial signal phase: {phase}"
            )

        self.current_green_phase = phase
        self.green_start_time = traci.simulation.getTime()

    # =====================================================
    # JUNCTION-SPECIFIC THROUGHPUT TRACKER
    # =====================================================

    def _update_junction_crossings(self):
        """
        Detect internal-lane entry, then confirm arrival on the mapped
        outgoing edge. Each vehicle can have at most one pending crossing
        at this junction at a time.
        """
        crossings_this_step = 0

        # First, detect vehicles currently occupying internal lanes.
        for internal_lane, movement in self.internal_lane_to_movement.items():
            incoming_edge, outgoing_edge = movement

            vehicle_ids = traci.lane.getLastStepVehicleIDs(internal_lane)

            for vehicle_id in vehicle_ids:
                if vehicle_id not in self.pending_crossings:
                    self.pending_crossings[vehicle_id] = (
                        incoming_edge,
                        outgoing_edge,
                    )
                    self.total_internal_entries += 1

        # Then confirm each pending vehicle on its expected outgoing edge.
        for vehicle_id, movement in list(self.pending_crossings.items()):
            incoming_edge, expected_outgoing_edge = movement

            try:
                current_road = traci.vehicle.getRoadID(vehicle_id)
            except traci.TraCIException:
                # Vehicle disappeared before confirmation.
                del self.pending_crossings[vehicle_id]
                self.total_unconfirmed_exits += 1
                continue

            if current_road == expected_outgoing_edge:
                self.total_crossings += 1
                crossings_this_step += 1
                self.crossings_by_incoming[incoming_edge] += 1
                self.crossings_by_movement[
                    (incoming_edge, expected_outgoing_edge)
                ] += 1
                del self.pending_crossings[vehicle_id]

            elif not current_road.startswith(":"):
                # It left the internal section, but not onto the expected
                # outgoing edge. Do not count it as a completed crossing.
                del self.pending_crossings[vehicle_id]
                self.total_unconfirmed_exits += 1

        return crossings_this_step

    # =====================================================
    # LOCAL TRAFFIC MEASUREMENTS
    # =====================================================

    def _get_local_traffic_metrics(self):
        queue_vehicles = sum(
            traci.edge.getLastStepHaltingNumber(edge)
            for edge in INCOMING_EDGES
        )

        waiting_time_sum = sum(
            traci.edge.getWaitingTime(edge)
            for edge in INCOMING_EDGES
        )

        return int(queue_vehicles), float(waiting_time_sum)

    def _get_observation(self):
        vehicle_counts = []
        halting_counts = []
        waiting_times = []

        for edge in INCOMING_EDGES:
            vehicle_counts.append(
                traci.edge.getLastStepVehicleNumber(edge)
            )
            halting_counts.append(
                traci.edge.getLastStepHaltingNumber(edge)
            )
            waiting_times.append(
                traci.edge.getWaitingTime(edge)
            )

        phase = traci.trafficlight.getPhase(JUNCTION_ID)
        if phase not in GREEN_PHASES:
            raise RuntimeError(
                f"Observation requested during transition phase {phase}."
            )

        phase_vector = [
            1.0 if phase == green_phase else 0.0
            for green_phase in GREEN_PHASES
        ]

        elapsed_green = max(
            0.0,
            traci.simulation.getTime() - self.green_start_time,
        )
        elapsed_normalized = min(
            elapsed_green / float(self.max_green_seconds),
            1.0,
        )

        observation = (
            vehicle_counts
            + halting_counts
            + waiting_times
            + phase_vector
            + [elapsed_normalized]
        )

        return np.asarray(observation, dtype=np.float32)

    # =====================================================
    # REWARD
    # =====================================================

    def _calculate_reward(self, crossings_this_step):
        queue_vehicles, waiting_time_sum = self._get_local_traffic_metrics()

        # These are time-integrated local measures: a persistent queue or
        # persistent waiting contributes on each simulated second.
        queue_penalty = QUEUE_WEIGHT * queue_vehicles
        waiting_penalty = WAITING_WEIGHT * waiting_time_sum
        throughput_reward = THROUGHPUT_WEIGHT * crossings_this_step

        reward = (
            -queue_penalty
            -waiting_penalty
            +throughput_reward
        )

        self.total_queue_vehicle_seconds += queue_vehicles
        self.total_waiting_vehicle_seconds += waiting_time_sum
        self.total_reward += reward

        self.last_step_metrics = {
            "queue_vehicles": queue_vehicles,
            "waiting_time_sum": waiting_time_sum,
            "junction_crossings": crossings_this_step,
            "queue_penalty": queue_penalty,
            "waiting_penalty": waiting_penalty,
            "throughput_reward": throughput_reward,
        }

        return float(reward)

    # =====================================================
    # SIMULATION ADVANCEMENT
    # =====================================================

    def _simulation_has_vehicles(self):
        return traci.simulation.getMinExpectedNumber() > 0

    def _advance_simulation(self, seconds):
        reward = 0.0
        advanced = 0

        for _ in range(int(seconds)):
            if self.elapsed_seconds >= self.max_episode_seconds:
                break
            if not self._simulation_has_vehicles():
                break

            traci.simulationStep()
            self.elapsed_seconds += 1
            advanced += 1

            crossings = self._update_junction_crossings()
            reward += self._calculate_reward(crossings)

        return reward, advanced

    # =====================================================
    # SAFE YELLOW TRANSITION
    # =====================================================

    def _execute_yellow_transition(self, current_green_phase):
        yellow_phase = current_green_phase + 1

        if yellow_phase not in YELLOW_PHASES:
            raise RuntimeError(
                f"No valid yellow phase after green phase "
                f"{current_green_phase}."
            )

        reward = 0.0

        # Use the existing SUMO yellow phase; do not replace its state
        # or shorten its programmed duration.
        traci.trafficlight.setPhase(JUNCTION_ID, yellow_phase)

        while (
            self.elapsed_seconds < self.max_episode_seconds
            and self._simulation_has_vehicles()
        ):
            current_phase = traci.trafficlight.getPhase(JUNCTION_ID)
            if current_phase != yellow_phase:
                break

            step_reward, advanced = self._advance_simulation(1)
            reward += step_reward

            if advanced == 0:
                break

        if (
            self.elapsed_seconds < self.max_episode_seconds
            and self._simulation_has_vehicles()
        ):
            expected_green = YELLOW_TO_GREEN[yellow_phase]
            actual_phase = traci.trafficlight.getPhase(JUNCTION_ID)

            if actual_phase != expected_green:
                raise RuntimeError(
                    "Unexpected phase after yellow transition: "
                    f"expected {expected_green}, got {actual_phase}."
                )

            self.current_green_phase = expected_green
            self.green_start_time = traci.simulation.getTime()

        return reward

    # =====================================================
    # RESET
    # =====================================================

    def reset(self, seed=None, options=None):
        super().reset(seed=seed)

        if self.simulation_started:
            traci.close()
            self.simulation_started = False

        if seed is not None:
            self.seed_value = int(seed)

        self.elapsed_seconds = 0
        self.episode_done = False
        self.total_reward = 0.0
        self.total_queue_vehicle_seconds = 0.0
        self.total_waiting_vehicle_seconds = 0.0

        self.pending_crossings = {}
        self.crossings_by_incoming = defaultdict(int)
        self.crossings_by_movement = defaultdict(int)
        self.total_crossings = 0
        self.total_internal_entries = 0
        self.total_unconfirmed_exits = 0
        self.last_step_metrics = self._empty_metrics()

        self._start_sumo()

        observation = self._get_observation()

        info = {
            "simulation_time": traci.simulation.getTime(),
            "junction_id": JUNCTION_ID,
            "phase": self.current_green_phase,
            "mapped_internal_lanes": len(
                self.internal_lane_to_movement
            ),
        }

        return observation, info

    # =====================================================
    # STEP
    # =====================================================

    def _finish_scheduled_green_and_yellow(self, current_green_phase):
        """
        Finish the already-scheduled green interval and then allow SUMO's
        existing yellow phase to run naturally to the next green.

        This is used when the current green has reached its maximum permitted
        planned duration. It deliberately does not call setPhase(), because
        doing so could restart or shorten a phase that SUMO has already begun.
        """
        reward = 0.0

        yellow_phase = current_green_phase + 1
        if yellow_phase not in YELLOW_PHASES:
            raise RuntimeError(
                f"No valid yellow phase after green phase "
                f"{current_green_phase}."
            )

        # First finish the current green according to its existing schedule.
        while (
            self.elapsed_seconds < self.max_episode_seconds
            and self._simulation_has_vehicles()
            and traci.trafficlight.getPhase(JUNCTION_ID) == current_green_phase
        ):
            step_reward, advanced = self._advance_simulation(1)
            reward += step_reward
            if advanced == 0:
                break

        # SUMO should now be executing the programmed yellow phase.
        if (
            self.elapsed_seconds < self.max_episode_seconds
            and self._simulation_has_vehicles()
        ):
            actual_phase = traci.trafficlight.getPhase(JUNCTION_ID)
            if actual_phase != yellow_phase:
                raise RuntimeError(
                    "Expected the scheduled yellow phase "
                    f"{yellow_phase}, got phase {actual_phase}."
                )

        # Do not reset the yellow phase. Let its original SUMO duration finish.
        while (
            self.elapsed_seconds < self.max_episode_seconds
            and self._simulation_has_vehicles()
            and traci.trafficlight.getPhase(JUNCTION_ID) == yellow_phase
        ):
            step_reward, advanced = self._advance_simulation(1)
            reward += step_reward
            if advanced == 0:
                break

        if (
            self.elapsed_seconds < self.max_episode_seconds
            and self._simulation_has_vehicles()
        ):
            expected_green = YELLOW_TO_GREEN[yellow_phase]
            actual_phase = traci.trafficlight.getPhase(JUNCTION_ID)

            if actual_phase != expected_green:
                raise RuntimeError(
                    "Unexpected phase after scheduled yellow: "
                    f"expected {expected_green}, got {actual_phase}."
                )

            self.current_green_phase = expected_green
            self.green_start_time = traci.simulation.getTime()

        return reward

    def step(self, action):
        if self.episode_done:
            raise RuntimeError(
                "Episode finished. Call reset() before step()."
            )

        if not self.action_space.contains(action):
            raise ValueError("Invalid action.")

        step_start_time = traci.simulation.getTime()

        current_phase = traci.trafficlight.getPhase(JUNCTION_ID)
        if current_phase not in GREEN_PHASES:
            raise RuntimeError(
                "Agent attempted to act outside a green phase."
            )

        reward = 0.0
        switch_requested = bool(action == 1)
        forced_switch_at_max_green = False

        now = traci.simulation.getTime()
        elapsed_green = max(0.0, now - self.green_start_time)

        remaining = max(
            0.0,
            traci.trafficlight.getNextSwitch(JUNCTION_ID) - now,
        )
        planned_green_end = elapsed_green + remaining

        if action == 0:
            # Keep the planned green end within the configured maximum.
            extension_capacity = max(
                0.0,
                self.max_green_seconds - planned_green_end,
            )
            extension = min(
                float(self.green_extension_seconds),
                extension_capacity,
            )

            if extension > 0:
                traci.trafficlight.setPhaseDuration(
                    JUNCTION_ID,
                    remaining + extension,
                )
                step_reward, _ = self._advance_simulation(int(extension))
                reward += step_reward

            else:
                # The planned green interval has reached its cap. Do not
                # switch immediately if the scheduled green still has time
                # remaining: finish that green and its complete yellow.
                forced_switch_at_max_green = True
                reward += self._finish_scheduled_green_and_yellow(
                    current_phase
                )

        else:
            # Defer an early switch request until minimum green has elapsed.
            minimum_wait = max(
                0,
                int(np.ceil(self.min_green_seconds - elapsed_green)),
            )

            if minimum_wait > 0:
                step_reward, _ = self._advance_simulation(minimum_wait)
                reward += step_reward

            if (
                self.elapsed_seconds < self.max_episode_seconds
                and self._simulation_has_vehicles()
            ):
                current_phase = traci.trafficlight.getPhase(JUNCTION_ID)

                if current_phase not in GREEN_PHASES:
                    raise RuntimeError(
                        "Minimum-green wait ended outside a green phase."
                    )

                reward += self._execute_yellow_transition(current_phase)

        if (
            self.elapsed_seconds < self.max_episode_seconds
            and self._simulation_has_vehicles()
        ):
            self.current_green_phase = traci.trafficlight.getPhase(
                JUNCTION_ID
            )

        terminated = not self._simulation_has_vehicles()
        truncated = self.elapsed_seconds >= self.max_episode_seconds
        self.episode_done = terminated or truncated

        if self.episode_done:
            observation = np.zeros(
                self.observation_space.shape,
                dtype=np.float32,
            )
        else:
            observation = self._get_observation()

        actual_action_duration = int(
            round(traci.simulation.getTime() - step_start_time)
        )

        info = {
            "simulation_time": self.elapsed_seconds,
            "phase": self.current_green_phase,
            "green_elapsed_seconds": (
                max(
                    0.0,
                    traci.simulation.getTime() - self.green_start_time,
                )
                if not self.episode_done else None
            ),
            "total_reward": self.total_reward,
            "junction_crossings_this_episode": self.total_crossings,
            "junction_crossings_by_incoming": dict(
                self.crossings_by_incoming
            ),
            "junction_crossings_by_movement": {
                f"{incoming} -> {outgoing}": count
                for (incoming, outgoing), count
                in self.crossings_by_movement.items()
            },
            "internal_lane_entries": self.total_internal_entries,
            "unconfirmed_exits": self.total_unconfirmed_exits,
            "pending_crossings": len(self.pending_crossings),
            "queue_vehicle_seconds": self.total_queue_vehicle_seconds,
            "waiting_time_integral": self.total_waiting_vehicle_seconds,
            "last_step_metrics": dict(self.last_step_metrics),
            "switch_requested": switch_requested,
            "forced_switch_at_max_green": forced_switch_at_max_green,
            "action_simulation_seconds": actual_action_duration,
        }

        return observation, float(reward), terminated, truncated, info

    # =====================================================
    # CLOSE
    # =====================================================

    def close(self):
        if self.simulation_started:
            try:
                if traci.isLoaded():
                    traci.close()
            finally:
                self.simulation_started = False

        self.episode_done = True
