from pathlib import Path

import click

from chess_vision_ros.bag import BagReader
from chess_vision_ros.eye_in_hand import (
    EyeInHandConfig,
    calibrate_eye_in_hand_from_bag,
)


@click.command()
@click.argument(
    "bag",
    type=click.Path(exists=True, file_okay=False, path_type=Path),
)
@click.argument(
    "config",
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
)
@click.argument(
    "output",
    type=click.Path(dir_okay=False, path_type=Path),
)
def main(
    bag: Path,
    config: Path,
    output: Path,
) -> None:
    """Calibrate using eye-in-hand from BAG, reading settings from CONFIG and saving to OUTPUT."""
    if output.exists():
        raise click.BadParameter("output already exists")

    try:
        config_obj = EyeInHandConfig.from_json(config)

        calibration = calibrate_eye_in_hand_from_bag(
            BagReader(bag),
            config_obj,
        )
        calibration.to_json(output, pretty=True, minimal=True)
    except (OSError, RuntimeError, ValueError, KeyError, TypeError) as error:
        raise click.ClickException(str(error)) from error

    click.echo(calibration.info())
    click.echo(f"Wrote calibration: {output}")


if __name__ == "__main__":
    main()
