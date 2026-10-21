import math
import random
from typing import ReadOnly, TypedDict

import openvdb as vdb
from compas.geometry import Point, Vector
from compas.tolerance import TOL


def sample_trilinear(grid, accessor, pt: Point) -> float:
    """Trilinearly sample a FloatGrid at a world coordinate."""
    ijk = grid.transform.worldToIndex(tuple(pt))
    ijk = [float(c) for c in ijk]

    # lower voxel corner
    ijk0 = [math.floor(c) for c in ijk]

    ijk_frac = [c - c0 for c, c0 in zip(ijk, ijk0, strict=True)]

    weighted_value = 0.0

    # loop through all voxels around pt, from ijk0 to ijk + [1, 1, 1]
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                d = (dx, dy, dz)

                axis_weights = [
                    frac if step == 1 else 1.0 - frac
                    for frac, step in zip(ijk_frac, d, strict=True)
                ]

                proximity_weight = math.prod(axis_weights)

                cur_ijk = tuple(c0 + step for c0, step in zip(ijk0, d, strict=True))

                voxel_value = accessor.getValue(cur_ijk)

                weighted_value += proximity_weight * voxel_value

    return weighted_value


def surface_normal(grid, accessor, pt: Point, h: float) -> Vector:
    """Estimate the unit surface normal from the scalar field gradient.

    Uses central differences to estimate each partial derivate.
    """

    components: list[float] = []

    for axis in range(3):
        offset = Vector(
            h if axis == 0 else 0, h if axis == 1 else 0, h if axis == 2 else 0
        )

        positive_value = sample_trilinear(grid, accessor, pt + offset)
        negative_value = sample_trilinear(grid, accessor, pt - offset)

        # Central difference: df/dx ≈ (f(x + h) - f(x - h)) / (2h)
        components.append((positive_value - negative_value) / (2.0 * h))

    gradient = Vector(*components)

    if gradient.length <= TOL.absolute:
        return None

    return gradient.unitized()


def project_to_isosurface(
    grid, accessor, pt: Point, iso: float, h: float, iterations: int = 5
) -> Point:
    """Project a nearby point to the requested isovalue."""
    pt = Point(*pt)

    for _ in range(iterations):
        offset = sample_trilinear(grid, accessor, pt) - iso
        normal = surface_normal(grid, accessor, pt, h)

        if normal is None:
            break

        pt = pt + (-normal * offset)

    return pt


class WalkerState(TypedDict):
    position: ReadOnly[Point]
    velocity: ReadOnly[Vector]


class Walker:
    def __init__(self, position: Point, speed: float = 0.5):
        self.position = Point(*position)
        self.velocity = Vector(0, 0, 0)
        self.speed = speed
        self.history: list[WalkerState] = []

    def step(
        self,
        grid: vdb.FloatGrid,
        accessor: vdb.FloatGridAccessor,
        step_duration_s: float,
        iso: float,
        voxel_size: float,
    ):
        normal = surface_normal(grid, accessor, self.position, voxel_size * 0.5)
        if normal is None:
            return

        # random 3D direction, remove its normal component.
        random_direction = Vector(*(random.gauss(0.0, 1.0) for _ in range(3)))
        tangent = random_direction - normal * random_direction.dot(normal)

        if tangent.length < TOL.absolute:
            return

        self.velocity = tangent.unitized() * self.speed
        candidate = self.position + self.velocity * step_duration_s

        self.position = project_to_isosurface(
            grid, accessor, candidate, iso, voxel_size * 0.5
        )

        self.history.append(
            {
                "position": Point(*self.position),
                "velocity": Vector(*self.velocity),
            }
        )
