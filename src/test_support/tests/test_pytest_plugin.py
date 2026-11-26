import os


def test_local_ros_discovery() -> None:
    assert "ROS_DISCOVERY_SERVER" not in os.environ
    assert "ROS_STATIC_PEERS" not in os.environ
    assert "ROS_SUPER_CLIENT" not in os.environ
    assert os.environ["ROS_AUTOMATIC_DISCOVERY_RANGE"] == "LOCALHOST"
    assert 100 <= int(os.environ["ROS_DOMAIN_ID"]) < 200
