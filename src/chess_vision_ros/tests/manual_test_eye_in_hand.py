from pathlib import Path

from chess_vision_ros.eye_in_hand import (
    BagReader,
    EyeInHandConfig,
    calibrate_eye_in_hand_from_bag,
    eye_in_hand_observations_from_detection_msg_in_bag,
)

HERE = Path(__file__).parent
REPO_ROOT = HERE.parents[2]
ROSBAGS_DIR = REPO_ROOT / "tmp" / "rosbags" / "hand_eye_bags"
BAG_PATH = ROSBAGS_DIR / "202610011758"

bag = BagReader(BAG_PATH)
config = EyeInHandConfig(
    base_frame="map",
    gripper_frame="tool0",
    detection_topic="/elizabeth/rgbd/color/charuco_detection",
)
print(bag.metadata)
observations = eye_in_hand_observations_from_detection_msg_in_bag(
    bag, config.detection_topic, config.base_frame, config.gripper_frame
)

samples = [o.to_eye_in_hand_sample() for o in observations]

print(f"Found {len(samples)} samples")

for sample in samples[:5]:
    print("gripper2base:")
    print(sample.gripper2base)

    print("target2cam:")
    print(sample.target2cam)

print("Sampling every 500")
print()

for sample in samples[::500]:
    print("gripper2base:")
    print(sample.gripper2base)

    print("target2cam:")
    print(sample.target2cam)

try:
    result = calibrate_eye_in_hand_from_bag(bag, config).result

    print("cam2gripper")
    print(result.cam2gripper)
    print(result.cam2gripper.translation_vector)
    print(result.cam2gripper.rotation.quaternion)
except NotImplementedError:
    pass
