import time
from pathlib import Path

import openvdb as vdb
from compas.data import json_dump

from trail_seekers.walker import Walker, WalkerState


def run_event_loop(
    walker: Walker,
    grid_path: Path,
    grid_name: str,
    output_path: Path,
    *,
    iso: float = 0.0,
    step_duration_s: float = 1.0 / 30.0,
    steps: int = 300,
) -> list[WalkerState]:
    """load the vdb, step walker, and save its history using compas."""
    if step_duration_s <= 0.0:
        raise ValueError("must be greater than zero")
    if steps < 0:
        raise ValueError("steps cannot be negative")

    grid = vdb.read(str(grid_path), gridname=grid_name)
    accessor = grid.getConstAccessor()

    # select smallest axis spacing for finite-difference sampling.
    voxel_sizes = grid.transform.voxelSize()
    voxel_size = min(float(size) for size in voxel_sizes)
    if voxel_size <= 0.0:
        raise ValueError("voxel sizes must be positive")

    for _ in range(steps):
        step_started = time.perf_counter()
        walker.step(grid, accessor, step_duration_s, iso, voxel_size)

        # pace toward without accumulating sleep drift
        remaining = step_duration_s - (time.perf_counter() - step_started)
        if remaining > 0.0:
            time.sleep(remaining)

    json_dump(walker.history, output_path, pretty=True, minimal=True)
    return walker.history
