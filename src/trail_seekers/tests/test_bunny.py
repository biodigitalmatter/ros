import os
import random
from pathlib import Path

import openvdb as vdb
from compas.data import json_dump
from compas.geometry import Point

from trail_seekers.walker import Walker, sample_trilinear


def test_walker_walks_on_stanford_bunny(tmp_path: Path) -> None:
    grid_path = Path(os.environ["TRAIL_SEEKERS_BUNNY_VDB"])
    grid = vdb.read(str(grid_path), gridname="ls_bunny")
    accessor = grid.getConstAccessor()
    voxel_size = min(float(size) for size in grid.transform.voxelSize())
    start = Point(7.2, 14.45, -1.0)
    walker = Walker(position=start, speed=voxel_size)

    random.seed(0)
    for _ in range(10):
        walker.step(
            grid,
            accessor,
            step_duration_s=1.0,
            iso=0.0,
            voxel_size=voxel_size,
        )

    assert len(walker.history) == 10
    assert (walker.position - start).length > 0.0
    assert abs(sample_trilinear(grid, accessor, walker.position)) < voxel_size

    output_path = tmp_path / "bunny-walk.json"
    json_dump(walker.history, output_path, pretty=True, minimal=True)
    print(output_path.read_text())
