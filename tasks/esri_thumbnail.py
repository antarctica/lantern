# Get the URL and checksum for an ArcGIS Online item.

from __future__ import annotations

from argparse import ArgumentParser
from typing import TYPE_CHECKING

import inquirer
from tasks._shared import init

from lantern.lib.magic_distribution.arcgis.client import ArcGisClient

if TYPE_CHECKING:
    import logging


def _get_cli_args() -> tuple[bool, str | None]:
    """Get command line arguments."""
    parser = ArgumentParser(description="Get AGOL item thumbnail details.")
    parser.add_argument(
        "--force",
        "-f",
        action="store_true",
        help="Force path to local record and GitLab issues to set.",
    )
    parser.add_argument(
        "--item",
        type=str,
        help="AGOL item ID.",
    )
    args = parser.parse_args()
    return args.force, args.item


def _get_args(cli_args: tuple[bool, str | None]) -> tuple[str, str]:
    """Get task inputs, interactively if needed/allowed."""
    cli_force, cli_item = cli_args

    item = cli_item

    if cli_force and not item:
        msg = "AGOL item must be set when using --force option for this task."
        raise RuntimeError(msg) from None
    item = inquirer.text(message="AGOL item", default=item)

    params = f"task esri-thumbnail --force --item {item}"
    return item, params


def _log_thumbnail(logger: logging.Logger, arc: ArcGisClient, item_id: str) -> None:
    """Log thumbnail information from an ArcGIS item."""
    item = arc.get_item(item_id)
    logger.info("Item ID: %s", item.id)
    logger.info("Item thumbnail: %s", item.properties.thumbnail)
    logger.info("Item thumbnail_url: %s", item.properties.thumbnail_url)


def main() -> None:
    """Entrypoint."""
    logger, config, _catalogue = init()
    arc_client = ArcGisClient(
        logger=logger, app_client_id=config.AGOL_CLIENT_ID, app_client_secret=config.AGOL_CLIENT_SECRET
    )

    cli_args = _get_cli_args()
    item_id, params = _get_args(cli_args)

    _log_thumbnail(logger=logger, arc=arc_client, item_id=item_id)

    logger.info("Re-run as: '%s'", params)


if __name__ == "__main__":
    main()
