from unittest.mock import Mock

from click.testing import CliRunner

import chess_vision_ros.eye_in_hand_cli as cli
from chess_vision_ros.eye_in_hand import EyeInHandConfig


def test_cli_rejects_missing_argument(tmp_path) -> None:
    result = CliRunner().invoke(
        cli.main,
        [str(tmp_path)],
    )

    assert result.exit_code == 2
    assert "Usage: main" in result.output


def test_cli_accepts_config(monkeypatch, tmp_path) -> None:
    bag_path = tmp_path / "bag"
    bag_path.mkdir()

    config_path = tmp_path / "config.json"
    expected_config = EyeInHandConfig(
        base_frame="map",
        gripper_frame="tool0",
        detection_topic="/robot/camera/charuco_detection",
    )

    output_path = tmp_path / "output.json"

    expected_config.to_json(config_path)

    mock_func_return_value = "Mocked calibration complete"

    calibration = Mock()
    calibration.info.return_value = mock_func_return_value

    def fake_calibrate(bag, config):
        assert bag.path == bag_path
        assert config == expected_config
        return calibration

    monkeypatch.setattr(cli, "calibrate_eye_in_hand_from_bag", fake_calibrate)

    result = CliRunner().invoke(
        cli.main,
        [str(a) for a in (bag_path, config_path, output_path)],
    )

    assert result.exit_code == 0

    calibration.to_json.assert_called_once_with(
        output_path,
        pretty=True,
        minimal=True,
    )

    assert mock_func_return_value in result.output
