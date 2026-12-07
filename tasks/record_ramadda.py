# Update a record to include distribution options for a Ramadda entry

from __future__ import annotations

import shlex
from argparse import ArgumentParser
from pathlib import Path
from typing import TYPE_CHECKING

import inquirer
from inquirer import Path as InquirerPath
from tasks._shared import dump_records, init, parse_records, pick_local_record

from lantern.lib.magic_distribution.ramadda.client import RamaddaClient

if TYPE_CHECKING:
    import logging

    from lantern.lib.metadata_library.models.record.record import Record


def _get_cli_args() -> tuple[bool, Path, Path | None, str | None]:
    """Get command-line arguments."""
    parser = ArgumentParser(description="Add distribution options for a Ramadda entry to a record")
    parser.add_argument(
        "--force", "-f", action="store_true", help="Force path to local record and Ramadda item to be set."
    )
    parser.add_argument(
        "--path",
        "-p",
        type=Path,
        default=Path("./import"),
        help="Directory containing local record JSON files.",
    )
    parser.add_argument("--record", "-r", type=Path, help="Path to a local record JSON file.")
    parser.add_argument("--entry", "-u", help="Ramadda entry URL.")
    args = parser.parse_args()
    return args.force, args.path, args.record, args.entry


def _get_args(
    logger: logging.Logger, cli_args: tuple[bool, Path, Path | None, str | None]
) -> tuple[Path, Record, str, str]:
    """Get task inputs, interactively if needed/allowed."""
    force, import_path, record_path, entry_url = cli_args
    import_path = import_path.resolve()

    if force and (record_path is None or entry_url is None):
        msg = "--record and --entry-url are required with --force."
        raise ValueError(msg) from None

    if not force and record_path is None:
        import_path = Path(
            inquirer.path(
                "Import directory",
                path_type=InquirerPath.DIRECTORY,
                exists=True,
                default=import_path,
            )
        ).resolve()

    logger.info("Loading local records from: '%s'", import_path)
    candidates = parse_records(logger=logger, search_path=import_path, validate_catalogue=True)
    if not candidates:
        msg = f"No valid catalogue records found in '{import_path}'."
        raise RuntimeError(msg) from None

    if record_path is not None:
        record_path = record_path.resolve()
        if not record_path.is_file():
            msg = f"Record file not found: '{record_path}'"
            raise FileNotFoundError(msg) from None
        record = next((candidate for candidate, path in candidates if path.resolve() == record_path), None)
        if record is None:
            msg = f"No valid catalogue record found at '{record_path}'."
            raise ValueError(msg) from None
    else:
        record = pick_local_record(logger=logger, records=[candidate for candidate, _ in candidates])
        record_path = next(path.resolve() for candidate, path in candidates if candidate is record)

    if not force and entry_url is None:
        entry_url: str = inquirer.text(message="Ramadda entry URL")
        entry_url = entry_url.strip()
    if not entry_url:
        msg = "Ramadda entry URL is required."
        raise ValueError(msg) from None

    params = shlex.join(
        [
            "task",
            "record-ramadda",
            "--force",
            "--path",
            str(import_path),
            "--record",
            str(record_path),
            "--entry-url",
            entry_url,
        ]
    )
    return import_path, record, entry_url, params


def main() -> None:
    """Entrypoint."""
    logger, _config, _catalogue = init()
    ramadda_client = RamaddaClient(logger=logger)

    cli_args = _get_cli_args()
    import_path, record, entry_url, params = _get_args(logger=logger, cli_args=cli_args)

    artefacts = ramadda_client.get_entry_artefacts(resource_id=record.file_identifier, entry_url=entry_url)  # ty: ignore[invalid-argument-type]
    for artefact in artefacts:
        record.distribution.ensure(artefact.distribution_option)
    dump_records(logger=logger, records=[record], output_path=import_path)

    logger.info("Re-run as: '%s'", params)


if __name__ == "__main__":
    main()
