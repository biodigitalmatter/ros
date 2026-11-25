import math
from collections.abc import Collection
from dataclasses import dataclass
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
    method: HandEyeMethod = HandEyeMethod.TSAI

    detection_topic: str = "charuco_detection"

    min_translation: float = 0.02
    min_rotation: float = math.radians(5)

    min_corner_count: int = 3
    min_marker_count: int = 5
    max_reprojection_error_px: float = 1.0

    def __post_init__(self) -> None:
        super().__init__()

    @property
    def __data__(self) -> dict[str, str | float]:
        return {
            "base_frame": self.base_frame,
            "gripper_frame": self.gripper_frame,
            "method": self.method.name,
            "detection_topic": self.detection_topic,
            "min_translation": self.min_translation,
            "min_rotation": self.min_rotation,
            "min_corner_count": self.min_corner_count,
            "min_marker_count": self.min_marker_count,
            "max_reprojection_error_px": self.max_reprojection_error_px,
        }

    @classmethod
    def __from_data__(cls, data: dict[str, str | float]) -> Self:
        return cls(
            base_frame=data["base_frame"],  # ty:ignore[invalid-argument-type]
            gripper_frame=data["gripper_frame"],  # ty:ignore[invalid-argument-type]
            method=HandEyeMethod[data["method"]],  # ty:ignore[invalid-argument-type]
            detection_topic=data["detection_topic"],  # ty:ignore[invalid-argument-type]
            min_translation=data["min_translation"],  # ty:ignore[invalid-argument-type]
            min_rotation=data["min_rotation"],  # ty:ignore[invalid-argument-type]
            min_corner_count=data["min_corner_count"],  # ty:ignore[invalid-argument-type]
            min_marker_count=data["min_marker_count"],  # ty:ignore[invalid-argument-type]
            max_reprojection_error_px=data["max_reprojection_error_px"],  # ty:ignore[invalid-argument-type]
        )


@dataclass
class EyeInHandQuality(Data):
    target_center_m: tuple[float, ...]
    target_std_mm: tuple[float, ...]
    rms_mm: float
    median_mm: float
    p95_mm: float
    maximum_mm: float
    sample_count: int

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
            "sample_count": self.sample_count,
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
            sample_count=data["sample_count"],
        )


@dataclass()
class EyeInHandCalibration(Data):
    config: EyeInHandConfig
    result: EyeInHandResult
    quality: EyeInHandQuality

    def __post_init__(self) -> None:
        super().__init__()

        if self.config.method != self.result.method:
            raise ValueError(
                f"Config method {self.config.method.name} does not match "
                f"result method {self.result.method.name}"
            )

    @property
    def __data__(self) -> dict:
        return {
            "config": self.config,
            "result": self.result,
            "quality": self.quality,
        }

    @classmethod
    def __from_data__(cls, data: dict) -> Self:
        return cls(
            config=data["config"],
            result=data["result"],
            quality=data["quality"],
        )

    def info(self):
        return f"""
Calibration based on {self.quality.sample_count} samples
Method: {self.result.method.name}
Target consistency RMS: {self.quality.rms_mm:.2f} mm
Target consistency p95: {self.quality.p95_mm:.2f} mm
        """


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


def detection_quality_predicate(
    observation: EyeInHandObservation, config: EyeInHandConfig
) -> bool:
    return (
        observation.corner_count >= config.min_corner_count
        and observation.marker_count >= config.min_marker_count
        and observation.reprojection_error_px <= config.max_reprojection_error_px
    )


def poses_differ_predicate(
    previous: Transformation,
    current: Transformation,
    min_translation: float,
    min_rotation: float,
) -> bool:
    delta: Transformation = previous.inverse() * current

    translation = delta.translation_vector.length
    _, angle = delta.rotation.axis_and_angle

    return translation >= min_translation or abs(angle) >= min_rotation


def observation_gripper2base_poses_differ_predicate(
    previous: EyeInHandObservation,
    current: EyeInHandObservation,
    config: EyeInHandConfig,
) -> bool:
    return poses_differ_predicate(
        previous.gripper2base,
        current.gripper2base,
        config.min_translation,
        config.min_rotation,
    )


def filter_eye_in_hand_observations(
    observations: Collection[EyeInHandObservation], config: EyeInHandConfig
) -> list[EyeInHandObservation]:
    results: list[EyeInHandObservation] = []

    detection_quality_filtered = (
        o for o in observations if detection_quality_predicate(o, config)
    )

    # can't make this a list comprehension because it's stateful
    for observation in detection_quality_filtered:
        if len(results) < 1 or observation_gripper2base_poses_differ_predicate(
            results[-1], observation, config
        ):
            results.append(observation)

    return results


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
        sample_count=sample_count,
    )


def calibrate_eye_in_hand_from_bag(
    bag: BagReader,
    config: EyeInHandConfig,
) -> EyeInHandCalibration:
    observations = eye_in_hand_observations_from_detection_msg_in_bag(
        bag,
        config.detection_topic,
        config.base_frame,
        config.gripper_frame,
    )

    filtered = filter_eye_in_hand_observations(observations, config)

    samples = [o.to_eye_in_hand_sample() for o in filtered]

    result = calibrate_eye_in_hand(samples, method=config.method)
    quality = eye_in_hand_quality(filtered, result)

    return EyeInHandCalibration(config, result, quality)
