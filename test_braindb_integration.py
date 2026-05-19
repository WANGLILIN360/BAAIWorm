"""
Integration test: BrainDB neural simulation → BAAIWorm rendering pipeline.

BrainDB provides the neural simulation (302 C. elegans neurons),
BAAIWorm provides the physical simulation + OptiX ray-tracing visualization.

Data flow:
  BrainDB.sim.step() → get_all_voltages() → numpy array → interact.set_neuron_voltages()
"""

import sys
import os
import time
import numpy as np

# ── Add paths ──────────────────────────────────────────────────────────────
sys.path.insert(0, r'G:\braingo\BAAIWorm\build\Release')

from braindb import Simulation
import interact

# ── Initialize BrainDB simulation ─────────────────────────────────────────
print("[1] Loading C. elegans connectome into BrainDB...")
sim = Simulation(r'g:/braingo/braindb/celegans.braindb')
n_neurons = len(sim.get_all_voltages())
print(f"    Loaded {n_neurons} neurons")

# ── Initialize BAAIWorm ───────────────────────────────────────────────────
print("[2] Initializing BAAIWorm renderer...")
# add_worm(initPos, direction, color) - each is a numpy array
init_pos = np.array([0.0, 0.0, 0.0], dtype=np.float64)
direction = np.array([0.0, 1.0, 0.0], dtype=np.float64)
color = np.array([0.8, 0.6, 0.4, 1.0], dtype=np.float64)
interact.add_worm(init_pos, direction, color)
print("    Worm added to scene")

# ── Run coupled simulation ────────────────────────────────────────────────
print("[3] Running coupled BrainDB → BAAIWorm simulation...")

STEPS_PER_FRAME = 10
N_FRAMES = 50

for frame in range(N_FRAMES):
    # Step BrainDB simulation
    sim.run(STEPS_PER_FRAME)
    
    # Get voltages as numpy float32 array
    voltages = np.array(sim.get_all_voltages(), dtype=np.float32)
    
    # Send voltages to BAAIWorm renderer
    interact.set_neuron_voltages(voltages)
    
    tick = sim.current_tick()
    v_min, v_max, v_mean = voltages.min(), voltages.max(), voltages.mean()
    
    if frame % 10 == 0:
        fired = sim.get_recently_fired()
        print(f"    Frame {frame:3d} | tick {tick:5d} | "
              f"v=[{v_min:.1f}, {v_max:.1f}] mean={v_mean:.1f} | "
              f"fired={len(fired)}")

print(f"\n[4] Simulation complete. {N_FRAMES * STEPS_PER_FRAME} total ticks.")
print("    BrainDB neural simulation successfully drives BAAIWorm rendering!")
