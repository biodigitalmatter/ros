import datetime as dt
import math

import pytest
from compas.geometry import Rotation, Transformation, Translation, Vector

from chess_vision.eye_in_hand import EyeInHandResult, HandEyeMethod
from chess_vision_ros.eye_in_hand import (
    EyeInHandConfig,
    EyeInHandObservation,
    eye_in_hand_quality,
    observation_gripper2base_poses_differ_predicate,
    poses_differ_predicate,
)

PREV_CURRENT_EXPECTED: list[tuple[Transformation, Transformation, bool]] = [
    # identity
    (Transformation(), Transformation(), False),
    # Tr below
    (Transformation(), Translation.from_vector([0.01, 0.0, 0.0]), False),
    # Tr above
    (Transformation(), Translation.from_vector([0.03, 0.0, 0.0]), True),
    # R below
    (
        Transformation(),
        Rotation.from_axis_and_angle(
            Vector.Zaxis(),
            math.radians(2),
        ),
        False,
    ),
    # R above
    (
        Transformation(),
        Rotation.from_axis_and_angle(
            Vector.Zaxis(),
            math.radians(10),
        ),
        True,
    ),
    # R below and Tr above
    (
        Transformation(),
        Translation.from_vector([0.03, 0.0, 0.0])
        * Rotation.from_axis_and_angle(
            Vector.Zaxis(),
            math.radians(2),
        ),
        True,
    ),
    # both R and Tr below
    (
        Transformation(),
        Translation.from_vector(
            [
                0.01,
                0.0,
                0.0,
            ]
        )
        * Rotation.from_axis_and_angle(Vector.Zaxis(), math.radians(2)),
        False,
    ),
    # relative Tr
    # This tests compas more than my code..
    (
        Translation.from_vector(
            [
                10.0,
                20.0,
                30.0,
            ]
        ),
        Translation.from_vector(
            [
                10.01,
                20.0,
                30.0,
            ]
        ),
        False,
    ),
    (
        # Tr on threshold
        Transformation(),
        Translation.from_vector([0.02, 0.0, 0.0]),
        True,
    ),
]


@pytest.mark.parametrize(
    ("previous", "current", "expected"),
    PREV_CURRENT_EXPECTED,
)
def test_poses_differ_predicate(
    previous: Transformation,
    current: Transformation,
    expected: bool,
) -> None:
    assert poses_differ_predicate(previous, current, 0.02, math.radians(5)) is expected


@pytest.mark.parametrize(
    ("previous", "current", "expected"),
    PREV_CURRENT_EXPECTED,
)
def test_observation_poses_differ_predicate(
    previous: Transformation,
    current: Transformation,
    expected: bool,
) -> None:

    timestamp_ns = round(dt.datetime.now(dt.timezone.utc).timestamp()) * 1_000_000_000

    previous_o = EyeInHandObservation(timestamp_ns, previous, Transformation(), 0, 0, 0)

    current_o = EyeInHandObservation(timestamp_ns, current, Transformation(), 0, 0, 0)

    assert (
        observation_gripper2base_poses_differ_predicate(
            previous_o,
            current_o,
            EyeInHandConfig(min_translation=0.02, min_rotation=math.radians(5)),
        )
        is expected
    )


def test_eye_in_hand_quality_rejects_empty_observations() -> None:

    result = EyeInHandResult(Transformation(), HandEyeMethod.TSAI)

    with pytest.raises(ValueError, match="At least one observation"):
        eye_in_hand_quality([], result)
