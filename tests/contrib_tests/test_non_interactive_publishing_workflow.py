from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import asdict
from http import HTTPStatus
from pathlib import Path
from typing import TYPE_CHECKING

import pytest
from importlib_resources import as_file as resources_as_file
from importlib_resources import files as resources_files
from jsonschema import validate
from pytest_httpserver import HTTPServer, RequestMatcher
from werkzeug import Response

from lantern.contrib.non_interactive_publishing_workflow import (
    Args,
    Outputs,
    _clean_input_records,
    _commit_records,
    _ensure_changeset,
    _filter_records,
    _parse_records,
    _publish_records,
    _reduce_records,
    _run,
    _webhook,
    entrypoint,
)
from lantern.models.repository import GitUpsertResults
from lantern.outputs.item_html import ItemAliasesOutput, ItemCatalogueOutput
from lantern.outputs.record_iso import RecordIsoHtmlOutput, RecordIsoJsonOutput, RecordIsoXmlOutput
from lantern.outputs.redirects import RedirectsOutput
from tests.lantern_tests.models.record.test_record import TestRecord

if TYPE_CHECKING:
    import logging

    from pytest_mock import MockerFixture

    from lantern.catalogues.bas import BasCatalogue
    from lantern.config import Config
    from lantern.models.record.record import Record


class TestOutputs:
    """Test non-interactive publishing workflow Outputs dataclass."""

    @pytest.mark.parametrize("with_commit", [False, True])
    @pytest.mark.parametrize("with_changeset", [False, True])
    def test_from_inputs(self, tmp_path: Path, with_commit: bool, with_changeset: bool):
        """Can create an Outputs instance from Args and other properties."""
        args = Args(
            env="testing",
            path=tmp_path.joinpath("x"),
            changeset_base="x",
            changeset_title="x",
            changeset_message="x",
            commit_title="x",
            commit_message="x",
            author_name="x",
            author_email="x",
        )
        commit = (
            GitUpsertResults(branch="x", commit="x", new_identifiers=[], updated_identifiers=[])
            if with_commit
            else None
        )
        changeset_url = "x" if with_changeset else None

        result = Outputs.from_args_and_commit(args=args, commit=commit, base_url="x", changeset_url=changeset_url)
        assert isinstance(result, Outputs)


class TestPublishingWorkflow:
    """Test non-interactive publishing workflow contrib module."""

    @pytest.mark.parametrize(
        "record",
        [
            TestRecord._make_valid_record(),  # pass
            TestRecord._make_record("1"),  # fail, invalid file ID for catalogue record
            TestRecord._make_valid_record(
                "25dba66e-a12b-477a-be13-b8ee5f023a69"
            ),  # warn, valid but unsupported extra config
        ],
    )
    def test_parse_records(
        self, caplog: pytest.LogCaptureFixture, fx_logger: logging.Logger, tmp_path: Path, record: Record
    ):
        """Can parse valid records from a directory."""
        search_path = tmp_path.joinpath("records")
        search_path.mkdir()
        record_path = search_path.joinpath(f"{record.file_identifier}.json")
        record_str = record.dumps_json(strip_admin=False)
        if record.file_identifier == "25dba66e-a12b-477a-be13-b8ee5f023a69":
            # Add unsupported (but valid) config
            record_config = json.loads(record_str)
            record_config["identification"]["credit"] = "x"
            record_str = json.dumps(record_config, ensure_ascii=False)
        record_path.write_text(record_str)

        results = _parse_records(logger=fx_logger, search_path=search_path)
        if record.file_identifier == "1":
            assert len(results) == 0
            assert "Record '1' does not validate, skipping." in caplog.text
        else:
            assert results == {record_path: record}
        if record.file_identifier == "25dba66e-a12b-477a-be13-b8ee5f023a69":
            assert (
                "Record '25dba66e-a12b-477a-be13-b8ee5f023a69' contains unsupported content the catalogue will ignore."
                in caplog.text
            )

    @pytest.mark.vcr
    @pytest.mark.block_network
    @pytest.mark.parametrize("state", ["created", "exists", "updated"])
    def test_filter_records(
        self,
        caplog: pytest.LogCaptureFixture,
        fx_logger: logging.Logger,
        fx_bas_catalogue: BasCatalogue,
        fx_config: Config,
        tmp_path: Path,
        state: str,
    ):
        """Can filter records based on whether they are different to a remote store."""
        import_path = tmp_path.joinpath("records")
        import_path.mkdir()
        record = TestRecord._make_valid_record()
        record_path = import_path / f"{record.file_identifier}.json"
        record_path.write_text(record.dumps_json(strip_admin=False))
        record_paths = {record_path: record}
        expected = record_paths if state != "exists" else {}

        results = _filter_records(
            logger=fx_logger,
            cat=fx_bas_catalogue,
            branch=fx_config.STORE_GITLAB_DEFAULT_BRANCH,
            use_cache=True,
            record_paths=record_paths,
        )
        assert results == expected
        if state == "exists":
            assert f"Record '{record.file_identifier}' is the same as stored version, skipping." in caplog.text

    def test_clean_input_records(self, fx_logger: logging.Logger, tmp_path: Path):
        """Can remove record files included in commit results."""
        import_path = tmp_path.joinpath("records")
        import_path.mkdir()
        record = TestRecord._make_valid_record()
        record_path = import_path / "x.json"  # intentionally don't name after the file identifier
        record_path.write_text(record.dumps_json(strip_admin=False))
        assert record_path.exists()

        commit = GitUpsertResults(
            branch="x",
            commit="x",
            new_identifiers=[record.file_identifier],
            updated_identifiers=[],
        )
        _clean_input_records(logger=fx_logger, record_paths={record_path: record}, results=commit)
        assert not record_path.exists()

    def test_reduce_records(
        self, mocker: MockerFixture, fx_logger: logging.Logger, fx_bas_catalogue: BasCatalogue, tmp_path: Path
    ):
        """
        Can reduce a set of records by combining record parse and filter methods.

        Filter method mocked to avoid GitLab store requests.
        """
        import_path = tmp_path.joinpath("records")
        import_path.mkdir()
        record = TestRecord._make_valid_record()
        record_path = import_path / f"{record.file_identifier}.json"
        record_path.write_text(record.dumps_json(strip_admin=False))
        expected = {record_path: record}

        mocker.patch("lantern.contrib.non_interactive_publishing_workflow._filter_records", return_value=expected)

        args = Args(
            env="testing",
            path=import_path,
            changeset_base="test",
            changeset_title="Workflow test",
            changeset_message="...",
            commit_title="Test commit from workflow",
            commit_message="...",
            author_name="Connie Watson",
            author_email="conwat@bas.ac.uk",
        )
        results = _reduce_records(logger=fx_logger, cat=fx_bas_catalogue, args=args)
        assert results == expected

    @pytest.mark.vcr
    @pytest.mark.block_network
    @pytest.mark.parametrize("state", ["created", "exists"])
    def test_ensure_changeset(
        self, fx_logger: logging.Logger, fx_bas_catalogue: BasCatalogue, tmp_path: Path, state: str
    ):
        """Can create or reuse a merge request for a changeset."""
        args = Args(
            env="testing",
            path=tmp_path,
            changeset_base="test",
            changeset_title="Workflow test",
            changeset_message="...",
            commit_title="Test commit from workflow",
            commit_message="...",
            author_name="Connie Watson",
            author_email="conwat@bas.ac.uk",
        )
        result = _ensure_changeset(logger=fx_logger, cat=fx_bas_catalogue, args=args)
        assert result == "https://gitlab.example.com/group/project/-/merge_requests/1"

    def test_commit_records(
        self,
        mocker: MockerFixture,
        fx_logger: logging.Logger,
        fx_config: Config,
        fx_bas_catalogue: BasCatalogue,
        tmp_path: Path,
    ):
        """
        Can commit a set of records and remove corresponding config files.

        Catalogue commit method is mocked as catalogue methods are tested elsewhere.
        """
        import_path = tmp_path.joinpath("records")
        import_path.mkdir()
        record = TestRecord._make_valid_record()
        record_path = import_path / f"{record.file_identifier}.json"
        record_path.write_text(record.dumps_json(strip_admin=False))
        expected = GitUpsertResults(
            branch="x",
            commit="x",
            new_identifiers=[record.file_identifier],
            updated_identifiers=[],
        )

        mocker.patch("lantern.contrib.non_interactive_publishing_workflow.BasCatalogue.commit", return_value=expected)

        args = Args(
            env="testing",
            path=import_path,
            changeset_base="test",
            changeset_title="Workflow test",
            changeset_message="...",
            commit_title="Test commit from workflow",
            commit_message="...",
            author_name="Connie Watson",
            author_email="conwat@bas.ac.uk",
        )
        results = _commit_records(
            logger=fx_logger, config=fx_config, cat=fx_bas_catalogue, records={record_path: record}, args=args
        )
        assert results == expected
        assert not record_path.exists()

    def test_publish_records(
        self, mocker: MockerFixture, fx_logger: logging.Logger, fx_bas_catalogue: BasCatalogue, tmp_path: Path
    ):
        """
        Can export a set of records.

        Catalogue export method is mocked as catalogue methods are tested elsewhere.
        """
        export = mocker.patch.object(fx_bas_catalogue, "export")
        args = Args(
            env="testing",
            path=tmp_path,
            changeset_base="test",
            changeset_title="Workflow test",
            changeset_message="...",
            commit_title="Test commit from workflow",
            commit_message="...",
            author_name="Connie Watson",
            author_email="conwat@bas.ac.uk",
            use_cache=False,
        )
        identifiers = {"x"}

        _publish_records(
            logger=fx_logger,
            catalogue=fx_bas_catalogue,
            args=args,
            base_url="https://example.com",
            identifiers=identifiers,
        )

        export.assert_called_once_with(
            env=args.env,
            identifiers=identifiers,
            branch=args.changeset_base,
            outputs=[
                ItemCatalogueOutput,
                ItemAliasesOutput,
                RecordIsoJsonOutput,
                RecordIsoXmlOutput,
                RecordIsoHtmlOutput,
                RedirectsOutput,
            ],
            use_cache=args.use_cache,
        )

    @staticmethod
    def _validate_webhook_payload(payload: dict) -> None:
        """Check webhook payload conforms to advertised JSON schema."""
        with (
            resources_as_file(resources_files("lantern.contrib")) as resources_path,
            resources_path.joinpath("non-interactive-publishing-workflow-schema.json").open() as f,
        ):
            schema = json.load(f)
        validate(instance=payload, schema=schema)

    @pytest.mark.parametrize("with_logs", [False, True])
    def test_webhook(self, fx_logger: logging.Logger, fx_config: Config, httpserver: HTTPServer, with_logs: bool):
        """Can post workflow results to webhook."""
        _route = "/webhook"
        httpserver.expect_request(_route).respond_with_response(Response(status=HTTPStatus.ACCEPTED))

        expected_env = "live"
        expected_commit = GitUpsertResults(
            branch="x",
            commit="x",
            new_identifiers=["x"],
            updated_identifiers=[],
        )
        expected = {
            "commit": {**asdict(expected_commit), "url": f"{fx_config.TEMPLATES_ITEM_VERSIONS_ENDPOINT}/-/commit/x"},
            "merge_request": {"url": f"{fx_config.TEMPLATES_ITEM_VERSIONS_ENDPOINT}/-/merge_requests/x"},
            "context": {"environment": expected_env, "base_url": "https://example.com"},
        }
        if with_logs:
            expected["context"]["logs_url"] = "https://example.com/logs"

        commit = GitUpsertResults(
            branch=expected_commit.branch,
            commit=expected_commit.commit,
            new_identifiers=expected_commit.new_identifiers,
            updated_identifiers=expected_commit.updated_identifiers,
        )
        _webhook(
            logger=fx_logger,
            config=fx_config,
            commit=commit,
            mr_url=expected["merge_request"]["url"],
            wh_url=httpserver.url_for(_route),
            env=expected_env,
            base_url=expected["context"]["base_url"],
            logs_url=expected["context"]["logs_url"] if with_logs else None,
        )

        httpserver.assert_request_made(RequestMatcher(_route))
        for request, response in httpserver.iter_matching_requests(RequestMatcher(_route)):
            self._validate_webhook_payload(request.json)
            assert request.json == expected
            assert response.status_code == HTTPStatus.ACCEPTED

    @pytest.mark.parametrize("state", ["no-records", "no-identifiers", "testing", "live-webhook"])
    def test_run(
        self,
        mocker: MockerFixture,
        fx_logger: logging.Logger,
        fx_config: Config,
        tmp_path: Path,
        state: str,
    ):
        """Can coordinate record reduction, commit, publication, and webhook steps."""
        record = TestRecord._make_valid_record()
        records = {} if state == "no-records" else {tmp_path / "record.json": record}
        args = Args(
            env="live" if state == "live-webhook" else "testing",
            path=tmp_path,
            changeset_base="test",
            changeset_title="Workflow test",
            changeset_message="...",
            commit_title="Test commit from workflow",
            commit_message="...",
            author_name="Connie Watson",
            author_email="conwat@bas.ac.uk",
            webhook="https://example.com/webhook" if state == "live-webhook" else None,
        )
        identifiers = [] if state == "no-identifiers" else [record.file_identifier, "updated-record"]
        commit = GitUpsertResults(
            branch=args.changeset_base,
            commit="commit-id",
            new_identifiers=identifiers[:1],
            updated_identifiers=identifiers[1:],
        )

        mocker.patch("lantern.contrib.non_interactive_publishing_workflow.S3Client")
        catalogue = mocker.patch("lantern.contrib.non_interactive_publishing_workflow.BasCatalogue").return_value
        mocker.patch("lantern.contrib.non_interactive_publishing_workflow._reduce_records", return_value=records)
        ensure_changeset = mocker.patch(
            "lantern.contrib.non_interactive_publishing_workflow._ensure_changeset", return_value="merge-request-url"
        )
        commit_records = mocker.patch(
            "lantern.contrib.non_interactive_publishing_workflow._commit_records", return_value=commit
        )
        publish_records = mocker.patch("lantern.contrib.non_interactive_publishing_workflow._publish_records")
        webhook = mocker.patch("lantern.contrib.non_interactive_publishing_workflow._webhook")

        result = _run(logger=fx_logger, config=fx_config, args=args)
        assert isinstance(result, Outputs)

        if state == "no-records":
            ensure_changeset.assert_not_called()
            return

        ensure_changeset.assert_called_once_with(logger=fx_logger, cat=catalogue, args=args)
        commit_records.assert_called_once_with(
            logger=fx_logger, config=fx_config, cat=catalogue, records=records, args=args
        )
        if state == "no-identifiers":
            publish_records.assert_not_called()
            return

        publish_records.assert_called_once_with(
            logger=fx_logger,
            catalogue=catalogue,
            args=args,
            base_url=fx_config.BASE_URL_LIVE if state == "live-webhook" else fx_config.BASE_URL_TESTING,
            identifiers=set(identifiers),
        )
        if state == "live-webhook":
            webhook.assert_called_once_with(
                logger=fx_logger,
                config=fx_config,
                commit=commit,
                mr_url="merge-request-url",
                wh_url=args.webhook,
                env="live",
                base_url="https://example.com",
                logs_url=None,
            )
        else:
            webhook.assert_not_called()

    @pytest.mark.parametrize("with_log_url", [False, True])
    @pytest.mark.parametrize("with_no_cache", [False, True])
    def test_parse_args(self, tmp_path: Path, with_log_url: bool, with_no_cache: bool):
        """Can use argparse to get workflow arguments."""
        import_path = tmp_path / "records"
        import_path.mkdir()
        script_path = tmp_path / "script.py"

        with script_path.open(mode="w") as f:
            f.write("""
#!/usr/bin/env python3
import json
from dataclasses import asdict
from lantern.contrib.non_interactive_publishing_workflow import parse_args
args = parse_args()
d = asdict(args)
d['path'] = str(d['path'])
print(json.dumps(d))
""")

        expected = Args(
            env="testing",
            path=import_path,
            changeset_base="test",
            changeset_title="Workflow test",
            changeset_message="...",
            commit_title="Test commit from workflow",
            commit_message="...",
            author_name="Connie Watson",
            author_email="conwat@bas.ac.uk",
            webhook="https://example.com/webhook",
            logs_url="https://example.com/logs" if with_log_url else None,
            use_cache=not with_no_cache,  # parameter sets inverse
        )

        FLAG = "!FLAG!"  # noqa: N806
        args = {
            "--site": expected.env,
            "--path": str(expected.path),
            "--changeset-base": expected.changeset_base,
            "--changeset-title": expected.changeset_title,
            "--changeset-message": expected.changeset_message,
            "--commit-title": expected.commit_title,
            "--commit-message": expected.commit_message,
            "--author-name": expected.author_name,
            "--author-email": expected.author_email,
            "--webhook": expected.webhook,
        }
        if with_no_cache:
            args["--no-cache"] = FLAG
        if with_log_url:
            args["--logs-url"] = expected.logs_url
        result = subprocess.run(  # noqa: S603
            [
                sys.executable,
                str(script_path),
                *[f"{opt}" for opt, val in args.items() if val == FLAG],
                *[f"{opt}={val}" for opt, val in args.items() if val != FLAG],
            ],
            capture_output=True,
            text=True,
            timeout=60,
            check=True,
        )
        assert result.returncode == 0

        args = Args(**json.loads(result.stdout))
        args.path = Path(args.path)
        assert args == expected

    def test_entrypoint(
        self, mocker: MockerFixture, fx_config: Config, tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ):
        """Can initialise the workflow and invoke its runner."""
        _args = Args(
            env="testing",
            path=tmp_path,
            changeset_base="test",
            changeset_title="Workflow test",
            changeset_message="...",
            commit_title="Test commit from workflow",
            commit_message="...",
            author_name="Connie Watson",
            author_email="conwat@bas.ac.uk",
        )
        _outputs = Outputs.from_args_and_commit(args=_args, commit=None, base_url="x", changeset_url=None)
        mocker.patch("lantern.contrib.non_interactive_publishing_workflow.init_sentry")
        mocker.patch("lantern.contrib.non_interactive_publishing_workflow.Config", return_value=fx_config)
        mocker.patch("lantern.contrib.non_interactive_publishing_workflow.init_logging")
        run = mocker.patch("lantern.contrib.non_interactive_publishing_workflow._run", return_value=_outputs)

        result = entrypoint(_args)

        run.assert_called_once()
        assert capsys.readouterr().out == "Script exiting normally.\n"
        assert isinstance(result, Outputs)
