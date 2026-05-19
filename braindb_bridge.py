"""
BrainDB ↔ BAAIWorm integration bridge.

Uses BrainDB's database connection architecture (DSN/config/env) to connect
to the neural simulation database, then drives BAAIWorm's renderer.

Two modes:
  1. Embedded: run inside neuronXcore.exe (interact module pre-initialized)
  2. Standalone: run separately, import interact.pyd manually

Data flow per frame:
  BrainDB.connect() → sim.step() → get_all_voltages() → interact.set_neuron_voltages()
  BrainDB.connect() → sim.step() → muscle_actions() → interact.set_muscle_signals()
"""

import sys
import os
import time
import numpy as np

# ── Paths ─────────────────────────────────────────────────────────────────
BRAINDB_PATH = r"g:/braingo/braindb/celegans.braindb"
INTERACT_DIR = r"G:\braingo\BAAIWorm\build\Release"
BAAIWORM_BRIDGE_DIR = r"g:/braingo/baaiworm_bridge"

sys.path.insert(0, BAAIWORM_BRIDGE_DIR)

from braindb_sim.braindb_neuron_sim import BrainDBNeuronSim
from braindb_sim.braindb_circuit import BrainDBCircuit
from braindb_sim.muscle_interface import MuscleInterface
from braindb_sim.connection_config import BrainDBConnectionConfig


class BrainDBBridge:
    """Couples BrainDB neural database with BAAIWorm visualization + body sim.

    Connects to BrainDB via database connection config (pyo3/rest/embedded),
    reads neuron voltages, computes muscle activations, and pushes both to
    BAAIWorm's interact module.
    """

    def __init__(self, config: BrainDBConnectionConfig = None,
                 braindb_path: str = BRAINDB_PATH,
                 interact_module=None):
        # ── Connect to BrainDB ──────────────────────────────────────────
        if config is None:
            config = BrainDBConnectionConfig(
                database=braindb_path,
                backend="pyo3",
                dt=0.1,
            )

        print(f"[Bridge] Connecting to BrainDB: backend={config.backend}, db={config.database}")
        self._sim = BrainDBNeuronSim(config)
        self._circuit = BrainDBCircuit(self._sim, {})
        self._muscle = MuscleInterface(self._circuit)
        self._config = config

        print(f"[Bridge] Connected: {self._sim.n_neurons} neurons, "
              f"{len(self._circuit.motor_neuron_ids)} motor, "
              f"{len(self._circuit.sensory_neuron_ids)} sensory, "
              f"{len(self._muscle.motor_neuron_names)} motor→muscle mapped")

        # ── Connect to BAAIWorm ─────────────────────────────────────────
        self._interact = interact_module
        if self._interact is None:
            self._interact = self._try_import_interact()

        if self._interact is not None:
            # Add worm body to the scene
            init_pos = np.array([0.0, 0.0, 0.0], dtype=np.float64)
            direction = np.array([0.0, 1.0, 0.0], dtype=np.float64)
            color = np.array([0.8, 0.6, 0.4, 1.0], dtype=np.float64)
            self._interact.add_worm(init_pos, direction, color)
            print("[Bridge] BAAIWorm interact module connected, worm added")
        else:
            print("[Bridge] BAAIWorm interact module NOT available (standalone mode)")

    def _try_import_interact(self):
        """Try to import BAAIWorm's interact module."""
        try:
            sys.path.insert(0, INTERACT_DIR)
            import interact
            return interact
        except ImportError:
            return None

    # ── Simulation control ──────────────────────────────────────────────

    def step(self, n=1):
        """Advance simulation by n ticks."""
        self._sim.run(n)

    def get_voltages(self):
        """Get current membrane voltages as numpy float32 array."""
        return self._sim.get_all_voltages().astype(np.float32)

    def get_muscle_actions(self):
        """Get muscle activation vector for BAAIWorm body."""
        return self._muscle.get_muscle_actions()

    def push_to_baaiworm(self):
        """Push voltages + muscle signals to BAAIWorm."""
        if self._interact is None:
            return None, None

        # Push neuron voltages to renderer
        v = self.get_voltages()
        self._interact.set_neuron_voltages(v)

        # Push muscle signals to body sim
        actions = self.get_muscle_actions()
        muscle_signals = np.zeros(96, dtype=np.float64)
        n = min(len(actions), 96)
        muscle_signals[:n] = actions[:n]
        self._interact.set_muscle_signals(muscle_signals, 0)

        return v, actions

    def stimulate(self, neuron_name: str, current_pA: float):
        """Inject current into a neuron by name."""
        self._sim.set_stimulus_by_name(neuron_name, current_pA)
        print(f"[Bridge] Stimulus: {neuron_name} ← {current_pA} pA")

    def stimulate_by_id(self, neuron_id: int, current_pA: float):
        """Inject current into a neuron by ID."""
        self._sim.set_stimulus(neuron_id, current_pA)

    # ── Main loop ───────────────────────────────────────────────────────

    def run_loop(self, steps_per_frame=10, fps=30):
        """Main simulation loop: BrainDB → BAAIWorm at target FPS."""
        dt = 1.0 / fps
        print(f"[Bridge] Starting loop: {steps_per_frame} steps/frame, target {fps} FPS")
        print(f"[Bridge] Ctrl+C to stop")

        frame = 0
        try:
            while True:
                t0 = time.time()

                self.step(steps_per_frame)
                v, actions = self.push_to_baaiworm()

                elapsed = time.time() - t0
                sleep_time = max(0, dt - elapsed)

                if frame % 30 == 0:
                    tick = self._sim.current_tick
                    fired = self._sim.get_recently_fired()
                    v_min = v.min() if v is not None else 0
                    v_max = v.max() if v is not None else 0
                    a_max = actions.max() if actions is not None else 0
                    print(f"  frame={frame:4d} tick={tick:6d} "
                          f"v=[{v_min:.1f},{v_max:.1f}] "
                          f"muscle={a_max:.3f} fired={len(fired)}")

                time.sleep(sleep_time)
                frame += 1

        except KeyboardInterrupt:
            tick = self._sim.current_tick
            print(f"\n[Bridge] Stopped at tick {tick}, {frame} frames rendered")


def main():
    # Connect via DSN string (database-style connection)
    dsn = os.environ.get("BRAINDB_DSN", f"braindb:///{BRAINDB_PATH}")
    config = BrainDBConnectionConfig.from_dsn(dsn)

    bridge = BrainDBBridge(config)

    # Apply initial stimulus to sensory neurons to start activity
    bridge.stimulate("ALML", 10.0)
    bridge.stimulate("ALMR", 10.0)
    bridge.stimulate("AWAL", 5.0)
    bridge.stimulate("AWAR", 5.0)

    # Run the coupled simulation loop
    bridge.run_loop(steps_per_frame=10, fps=30)


if __name__ == "__main__":
    main()
