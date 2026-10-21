"""Click command-line interface for running the trail seekers."""

from pathlib import Path

import click
from compas.geometry import Point

from trail_seekers import __version__
from trail_seekers.event_loop import run_event_loop
from trail_seekers.walker import Walker


@click.command()
@click.version_option(version=__version__, prog_name="trail-seekers")
@click.option(
    "--grid-path",
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
    default=Path("surface.vdb"),
    show_default=True,
    help="Path to the OpenVDB file.",
)
@click.option(
    "--grid-name",
    default="surface",
    show_default=True,
    help="Name of the FloatGrid in the VDB file.",
)
@click.option(
    "--start",
    nargs=3,
    type=float,
    default=(0.0, 0.0, 0.0),
    show_default=True,
    metavar="X Y Z",
    help="Walker starting position in world coordinates.",
)
@click.option(
    "--speed",
    type=click.FloatRange(min=0.0),
    default=0.5,
    show_default=True,
)
@click.option(
    "--iso",
    type=float,
    default=0.0,
    show_default=True,
    help="Surface isovalue.",
)
@click.option(
    "--step-duration",
    "step_duration_s",
    type=click.FloatRange(min=0.0, min_open=True),
    default=1.0 / 30.0,
    show_default=True,
)
@click.option(
    "--steps",
    type=click.IntRange(min=0),
    default=300,
    show_default=True,
)
@click.option(
    "--output-path",
    type=click.Path(dir_okay=False, path_type=Path),
    default=Path("walker.json"),
    show_default=True,
    help="Destination for the COMPAS JSON trajectory.",
)
def cli(grid_path, grid_name, start, speed, iso, step_duration_s, steps, output_path):
    """Trace an agent path across a reconstructed surface."""
    walker = Walker(position=Point(*start), speed=speed)

    run_event_loop(
        walker,
        grid_path=grid_path,
        grid_name=grid_name,
        iso=iso,
        step_duration_s=step_duration_s,
        steps=steps,
        output_path=output_path,
    )

    click.echo(f"Saved {len(walker.history)} samples to {output_path}")


if __name__ == "__main__":
    cli()
