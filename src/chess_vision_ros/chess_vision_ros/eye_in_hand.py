import math
from collections.abc import Collection
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Self

import numpy as np
from chess_vision_ros_interfaces.msg import CharucoDetection as CharucoDetectionMsg
from compas.data import Data
from compas.geometry import Transformation
from tf2_ros import ExtrapolationException  # ty:ignore[unresolved-import]

from chess_vision.eye_in_hand import (
    EyeInHandResult,
    EyeInHandSample,
    HandEyeMethod,
    calibrate_eye_in_hand,
)
from chess_vision_ros.bag import BagReader
from chess_vision_ros.conversions import transformation_from_pose
from chess_vision_ros.tf import BagTransformBuffer


@dataclass
class EyeInHandConfig(Data):
    base_frame: str = "base_link"
    gripper_frame: str = "tool0"
    camera_frame: str = "camera_color_optical_frame"
    target_frame: str = "charuco"
    method: HandEyeMethod = HandEyeMethod.TSAI

    min_translation: float = 0.02
    min_rotation: float = math.radians(5)

    def __post_init__(self) -> None:
        super().__init__()

    @property
    def __data__(self) -> dict[str, str | float]:
        return {
            "base_frame": self.base_frame,
            "gripper_frame": self.gripper_frame,
            "camera_frame": self.camera_frame,
            "target_frame": self.target_frame,
            "method": self.method.name,
            "min_translation": self.min_translation,
            "min_rotation": self.min_rotation,
        }

    @classmethod
    def __from_data__(cls, data: dict[str, str | float]) -> Self:
        return cls(
            base_frame=data["base_frame"],  # ty:ignore[invalid-argument-type]
            gripper_frame=data["gripper_frame"],  # ty:ignore[invalid-argument-type]
            camera_frame=data["camera_frame"],  # ty:ignore[invalid-argument-type]
            target_frame=data["target_frame"],  # ty:ignore[invalid-argument-type]
            method=HandEyeMethod[data["method"]],  # ty:ignore[invalid-argument-type]
            min_translation=data["min_translation"],  # ty:ignore[invalid-argument-type]
            min_rotation=data["min_rotation"],  # ty:ignore[invalid-argument-type]
        )


@dataclass
class EyeInHandQuality(Data):
    target_center_m: tuple[float, ...]
    target_std_mm: tuple[float, ...]
    rms_mm: float
    median_mm: float
    p95_mm: float
    maximum_mm: float

    def __post_init__(self) -> None:
        super().__init__()

    @property
    def __data__(self) -> dict:
        return {
            "target_center_m": self.target_center_m,
            "target_std_mm": self.target_std_mm,
            "rms_mm": self.rms_mm,
            "median_mm": self.median_mm,
            "p95_mm": self.p95_mm,
            "maximum_mm": self.maximum_mm,
        }

    @classmethod
    def __from_data__(cls, data: dict) -> Self:
        return cls(
            target_center_m=tuple(data["target_center_m"]),
            target_std_mm=tuple(data["target_std_mm"]),
            rms_mm=data["rms_mm"],
            median_mm=data["median_mm"],
            p95_mm=data["p95_mm"],
            maximum_mm=data["maximum_mm"],
        )


class EyeInHandCalibration(Data):
    def __init__(
        self,
        config: EyeInHandConfig,
        sample_count: int,
        result: EyeInHandResult,
        quality: EyeInHandQuality,
        generated_at: datetime | None = None,
    ):
        super().__init__()
        if config.method != result.method:
            raise ValueError(
                f"Config method {config.method.name} does not match "
                f"result method {result.method.name}"
            )
        self.config = config
        self.sample_count = sample_count
        self.result = result
        self.quality = quality
        self.generated_at = generated_at or datetime.now(timezone.utc)

    @property
    def __data__(self) -> dict:
        return {
            "version": 1,
            "generated_at": self.generated_at.isoformat(),
            "config": self.config,
            "sample_count": self.sample_count,
            "result": self.result,
            "quality": self.quality,
        }

    @classmethod
    def __from_data__(cls, data: dict) -> Self:
        return cls(
            config=data["config"],
            sample_count=data["sample_count"],
            result=data["result"],
            quality=data["quality"],
            generated_at=datetime.fromisoformat(data["generated_at"]),
        )


@dataclass(frozen=True)
class EyeInHandObservation:
    """Like CharucoDetection but with gripper2base, for filtering."""

    timestamp_ns: int
    gripper2base: Transformation
    target2cam: Transformation
    marker_count: int
    corner_count: int
    reprojection_error_px: float

    def to_eye_in_hand_sample(self) -> EyeInHandSample:
        return EyeInHandSample(self.gripper2base, self.target2cam)


def _poses_differ_p(
    previous: Transformation,
    current: Transformation,
    min_translation: float,
    min_rotation: float,
) -> bool:
    delta: Transformation = previous.inverse() * current

    translation = delta.translation_vector.length
    _, angle = delta.rotation.axis_and_angle

    return translation >= min_translation or abs(angle) >= min_rotation


def eye_in_hand_observations_from_detection_msg_in_bag(
    bag: BagReader,
    detection_topic: str,
    base_frame: str,
    gripper_frame: str,
) -> list[EyeInHandObservation]:
    tf = BagTransformBuffer(bag)

    observations: list[EyeInHandObservation] = []

    for item in bag.messages((detection_topic,)):
        message = item.message
        assert isinstance(message, CharucoDetectionMsg)

        target2cam = transformation_from_pose(message.pose)

        timestamp_ns = (
            message.header.stamp.sec * 1_000_000_000 + message.header.stamp.nanosec
        )

        try:
            gripper2base = tf.lookup_transform(base_frame, gripper_frame, timestamp_ns)
        except ExtrapolationException:
            continue

        observations.append(
            EyeInHandObservation(
                timestamp_ns,
                gripper2base,
                target2cam,
                message.marker_count,
                message.corner_count,
                message.reprojection_error_px,
            )
        )

    return observations


def eye_in_hand_quality(
    observations: Collection[EyeInHandObservation], result: EyeInHandResult
) -> EyeInHandQuality:
    sample_count = len(observations)

    if sample_count < 1:
        raise ValueError(
            "At least one observation is required to evaluate calibration quality"
        )

    target2base: list[Transformation] = [
        o.gripper2base * result.cam2gripper * o.target2cam for o in observations
    ]

    positions = np.asarray(
        [transformation.translation_vector for transformation in target2base],
        dtype=np.float64,
    )

    center = positions.mean(axis=0)
    std = positions.std(axis=0)
    errors = np.linalg.norm(positions - center, axis=1)

    return EyeInHandQuality(
        target_center_m=tuple(float(value) for value in center),
        target_std_mm=tuple(float(value * 1000) for value in std),
        rms_mm=float(np.sqrt(np.mean(errors**2)) * 1000),
        median_mm=float(np.median(errors) * 1000),
        p95_mm=float(np.percentile(errors, 95) * 1000),
        maximum_mm=float(errors.max() * 1000),
    )


# FIXME: remove
def eye_in_hand_samples_from_bag(bag: BagReader, config: EyeInHandConfig):
    raise NotImplementedError()


# FIXME: Add detection_topic from config
def calibrate_eye_in_hand_from_bag(
    bag: BagReader,
    config: EyeInHandConfig,
) -> EyeInHandCalibration:
    observations = eye_in_hand_observations_from_detection_msg_in_bag(
        bag,
        "detection_topic",
        config.base_frame,
        config.gripper_frame,
    )

    # FIXME: Put back filtering
    samples = [o.to_eye_in_hand_sample() for o in observations]
    result = calibrate_eye_in_hand(samples, method=config.method)
    quality = eye_in_hand_quality(observations, result)

    return EyeInHandCalibration(config, len(samples), result, quality)
