from __future__ import annotations

import csv
import json
from copy import deepcopy
from http import HTTPStatus
from io import StringIO
from pathlib import Path
from typing import TYPE_CHECKING, Literal, get_args
from unittest.mock import PropertyMock

import pytest
from botocore.exceptions import ClientError

from lantern.catalogues.bas import BasCatalogue, BasCatEnv, BasCatTrusted, BasCatUntrusted
from lantern.exporters.cloudfront import CloudFrontExporter
from lantern.lib.metadata_library.models.record.elements.identification import Aggregations
from lantern.models.checks import CheckType
from lantern.models.repository import GitUpsertContext, GitUpsertResults
from lantern.models.site import ExportMeta, SiteEnvironment, SiteRedirect
from lantern.outputs.item_html import ItemAliasesOutput, ItemCatalogueOutput
from lantern.outputs.redirects import RedirectsOutput
from lantern.outputs.site_health import SiteHealthOutput
from lantern.outputs.site_resources import SiteResourcesOutput
from lantern.site import Site
from lantern.stores.gitlab import GitLabSource, GitLabStore
from tests.resources.records.item_cat_checks import record as all_checks_test_record

if TYPE_CHECKING:
    import logging
    from datetime import datetime

    from freezegun.api import FrozenDateTimeFactory
    from mypy_boto3_s3 import S3Client
    from pytest_mock import MockerFixture

    from lantern.config import Config
    from lantern.models.record.record import Record
    from lantern.outputs.base import OutputBase
    from lantern.repositories.bas import BasRepository

pytestmark = pytest.mark.usefixtures("fx_reset_site_singletons")


class TestBasCatUntrusted:
    """Test BAS data catalogue untrusted site."""

    @pytest.mark.parametrize("invalidation", [False, True])
    def test_init(
        self,
        fx_logger: logging.Logger,
        fx_config: Config,
        fx_bas_repo: BasRepository,
        fx_s3_client: S3Client,
        fx_s3_bucket_name: str,
        fx_cf_distribution_id: str,
        invalidation: bool,
    ):
        """
        Can create a BAS untrusted catalogue instance.

        With or without cache invalidation for live site.
        """
        cat = BasCatUntrusted(
            logger=fx_logger,
            config=fx_config,
            repo=fx_bas_repo,
            s3=fx_s3_client,
            bucket=fx_s3_bucket_name,
            distribution=fx_cf_distribution_id if invalidation else None,
            env="live",
        )
        assert isinstance(cat, BasCatUntrusted)
        if invalidation:
            assert isinstance(cat._invalidator, CloudFrontExporter)
        else:
            assert cat._invalidator is None

    def test_export(
        self,
        mocker: MockerFixture,
        fx_bas_cat_untrusted: BasCatUntrusted,
        fx_s3_bucket_name: str,
        fx_cf_distribution_id: str,
    ):
        """Can generate and export site content for untrusted catalogue."""
        expected_keys = {"legal/accessibility/index.html", "-/index/index.html", "items/x/index.html", "records/x.xml"}
        expected_invalidation_keys = {
            "/legal/accessibility/index.html",
            "/-/index/index.html",
            "/items/x/index.html",
            "/records/x.xml",
        }

        fx_bas_cat_untrusted._invalidator = CloudFrontExporter(
            logger=fx_bas_cat_untrusted._logger,
            cloudfront=fx_bas_cat_untrusted._create_cf_client(),
            distribution=fx_cf_distribution_id,
        )
        # mock fx_bas_cat_untrusted._invalidator.invalidate to capture invalidation keys it is called with
        mocker.patch.object(fx_bas_cat_untrusted._invalidator, "invalidate", return_value=None)

        with fx_bas_cat_untrusted._repo.snapshot() as records:
            fx_bas_cat_untrusted.export(records=records, identifiers={"x"})
        result = fx_bas_cat_untrusted._exporter._s3.list_objects(Bucket=fx_s3_bucket_name)
        keys = {o["Key"] for o in result["Contents"]}
        assert keys.issuperset(expected_keys)

        item_object = fx_bas_cat_untrusted._exporter._s3.get_object(
            Bucket=fx_bas_cat_untrusted._exporter._bucket, Key="items/x/index.html"
        )
        assert item_object["ResponseMetadata"]["HTTPStatusCode"] == HTTPStatus.OK
        item_text = item_object["Body"].read().decode("utf-8")
        assert "tab-content-admin" not in item_text

        invalidation_keys = set(fx_bas_cat_untrusted._invalidator.invalidate.call_args.args[0])
        assert invalidation_keys.issuperset(expected_invalidation_keys)

    def test_export_site_health(
        self,
        mocker: MockerFixture,
        fx_bas_cat_untrusted: BasCatUntrusted,
        fx_s3_bucket_name: str,
        fx_cf_distribution_id: str,
    ):
        """
        Can specifically generate outputs for site health with expected content values.

        Integration test to ensure site extra values for record counts from stores are passed through to Output
        """
        expected_key = "static/json/health.json"
        expected_count = 99

        # mock the frozen snapshot and search count to return fixed values
        mock_store = mocker.MagicMock()
        mock_store.record_count = expected_count
        mocker.patch.object(fx_bas_cat_untrusted._repo, "_make_gitlab_store", return_value=mock_store)
        mocker.patch.object(
            type(fx_bas_cat_untrusted._repo),
            "search_record_count",
            new_callable=PropertyMock,
            return_value=expected_count,
        )

        with fx_bas_cat_untrusted._repo.snapshot() as records:
            fx_bas_cat_untrusted.export(records=records, outputs=[SiteHealthOutput])

        item_object = fx_bas_cat_untrusted._exporter._s3.get_object(
            Bucket=fx_bas_cat_untrusted._exporter._bucket, Key=expected_key
        )
        assert item_object["ResponseMetadata"]["HTTPStatusCode"] == HTTPStatus.OK
        item_text = item_object["Body"].read().decode("utf-8")
        health_data = json.loads(item_text)
        assert health_data["checks"]["site:records"]["observedValue"] == expected_count
        assert health_data["checks"]["search:records"]["observedValue"] == expected_count
        assert health_data["checks"]["entra:expiry"]["secretId"] == "x"

    @pytest.mark.cov()
    @pytest.mark.parametrize("has_redirects", [False, True])
    def test_export_redirects(
        self,
        mocker: MockerFixture,
        freezer: FrozenDateTimeFactory,
        fx_freezer_time: datetime,
        fx_bas_cat_untrusted: BasCatUntrusted,
        fx_s3_bucket_name: str,
        fx_cf_distribution_id: str,
        has_redirects: bool,
    ):
        """Can specifically generate outputs for redirects with expected values."""
        freezer.move_to(fx_freezer_time)
        # mock Site.generate_content() to return empty list of outputs initially
        meta = ExportMeta.from_config(config=fx_bas_cat_untrusted._config, env=fx_bas_cat_untrusted._env)
        mocker.patch.object(
            Site, "generate_content", return_value=[SiteRedirect(path=Path("x"), target=f"{meta.base_url}/y")]
        )

        expected_key = "-/redirects.csv"
        expected_row = {
            "_build_ref": "x",
            "_build_time": fx_freezer_time.isoformat(),
            "source": "x",
            "target": "https://example.com/y",
        }
        outputs = [ItemAliasesOutput]
        if has_redirects:
            outputs.append(RedirectsOutput)

        with fx_bas_cat_untrusted._repo.snapshot() as records:
            fx_bas_cat_untrusted.export(records=records, outputs=outputs)

        if not has_redirects:
            with pytest.raises(ClientError):
                fx_bas_cat_untrusted._exporter._s3.get_object(
                    Bucket=fx_bas_cat_untrusted._exporter._bucket, Key=expected_key
                )
            return

        item_object = fx_bas_cat_untrusted._exporter._s3.get_object(
            Bucket=fx_bas_cat_untrusted._exporter._bucket, Key=expected_key
        )
        assert item_object["ResponseMetadata"]["HTTPStatusCode"] == HTTPStatus.OK
        redirects_data = item_object["Body"].read().decode("utf-8")
        redirects = csv.DictReader(StringIO(redirects_data))
        assert expected_row in redirects

    def test_checks(self, fx_bas_cat_untrusted: BasCatUntrusted):
        """Can generate checks for untrusted site content."""
        with fx_bas_cat_untrusted._repo.snapshot() as records:
            results = fx_bas_cat_untrusted.checks(records=records)
        assert len(results) > 0


class TestBasCatTrusted:
    """Test BAS data catalogue trusted site."""

    def test_init(self, fx_logger: logging.Logger, fx_config: Config, fx_bas_repo: BasRepository):
        """Can create a BAS trusted catalogue instance."""
        cat = BasCatTrusted(
            logger=fx_logger, config=fx_config, repo=fx_bas_repo, host="x", path=Path("x"), env="testing"
        )
        assert isinstance(cat, BasCatTrusted)

    def test_export(self, fx_bas_cat_trusted: BasCatTrusted):
        """Can export trusted site."""
        with fx_bas_cat_trusted._repo.snapshot() as records:
            fx_bas_cat_trusted.export(records=records)

        trusted_path = fx_bas_cat_trusted._exporter._path
        item_path = trusted_path.joinpath("items/x/index.html")
        assert item_path.exists()

        with item_path.open() as f:
            item_text = f.read()
        assert "tab-content-admin" in item_text

    def test_checks(self, fx_bas_cat_trusted: BasCatTrusted):
        """Can generate checks for trusted site content."""
        with fx_bas_cat_trusted._repo.snapshot() as records:
            results = fx_bas_cat_trusted.checks(records=records)
        assert len(results) > 0

        check = results[0]
        assert "/-/items/" in check.url
        assert check.type == CheckType.ITEM_PAGES_TRUSTED


class TestBasCatEnv:
    """Test BAS data catalogue environment subclass."""

    @pytest.mark.parametrize("env", list(get_args(SiteEnvironment)))
    def test_init(
        self,
        fx_logger: logging.Logger,
        fx_config: Config,
        fx_bas_repo: BasRepository,
        fx_s3_client: S3Client,
        env: Literal["testing", "live"],
    ):
        """
        Can create a BAS catalogue environment instance.

        Uses fake store over GitLab to avoid mocking and/or request recordings.
        """
        cat = BasCatEnv(logger=fx_logger, config=fx_config, repo=fx_bas_repo, s3=fx_s3_client, env=env)
        assert isinstance(cat, BasCatEnv)
        assert isinstance(cat._untrusted, BasCatUntrusted)
        assert isinstance(cat._trusted, BasCatTrusted)

    @pytest.mark.parametrize("cached", [False, True])
    def test_export(self, mocker: MockerFixture, fx_bas_cat_env: BasCatEnv, cached: bool):
        """Can export static sites."""
        project = mocker.patch.object(
            type(fx_bas_cat_env._repo), "_gitlab_project", new_callable=PropertyMock
        ).return_value
        project.branches.get.return_value.commit = {"id": "x"}
        make_store = mocker.spy(fx_bas_cat_env._repo, "_make_gitlab_store")

        fx_bas_cat_env.export(identifiers=["x"], outputs=[ItemCatalogueOutput], use_cache=cached)
        make_store.assert_called_once()

        result = fx_bas_cat_env._untrusted._exporter._s3.get_object(
            Bucket=fx_bas_cat_env._untrusted._exporter._bucket, Key="items/x/index.html"
        )
        assert result["ResponseMetadata"]["HTTPStatusCode"] == HTTPStatus.OK

        trusted_path = fx_bas_cat_env._trusted._exporter._path
        assert trusted_path.joinpath("items/x/index.html").exists()

    @pytest.mark.cov()
    @pytest.mark.parametrize(
        ("identifiers", "outputs"),
        [(None, [ItemCatalogueOutput]), (set(), [ItemCatalogueOutput]), ({"x"}, None), ({"x"}, [SiteHealthOutput])],
    )
    def test_export_uncached_invalid(
        self,
        mocker: MockerFixture,
        fx_bas_cat_env: BasCatEnv,
        identifiers: set[str] | None,
        outputs: list[type[OutputBase]] | None,
    ):
        """Reject uncached exports that could require a catalogue-wide read."""
        mocker.patch.object(fx_bas_cat_env._repo, "snapshot")
        with pytest.raises(ValueError, match="Uncached export requires explicit record identifiers"):
            fx_bas_cat_env.export(identifiers=identifiers, outputs=outputs, use_cache=False)

    @pytest.mark.cov()
    def test_export_no_trusted_outputs(self, fx_bas_cat_env: BasCatEnv):
        """Does not include trusted content when no relevant Outputs are included."""
        fx_bas_cat_env.export(outputs=[SiteResourcesOutput])

    def test_check(self, mocker: MockerFixture, fx_bas_cat_env: BasCatEnv):
        """Can check catalogue contents."""
        make_store = mocker.spy(fx_bas_cat_env._repo, "_make_gitlab_store")
        fx_bas_cat_env.check()
        make_store.assert_called_once()

        result = fx_bas_cat_env._untrusted._exporter._s3.get_object(
            Bucket=fx_bas_cat_env._bucket, Key="-/checks/data.json"
        )
        assert result["ResponseMetadata"]["HTTPStatusCode"] == HTTPStatus.OK

    @pytest.mark.cov()
    def test_check_no_trusted_outputs(self, fx_bas_cat_env: BasCatEnv):
        """Does not include trusted checks when no relevant Outputs are included."""
        fx_bas_cat_env.check(outputs=[SiteResourcesOutput])

    @pytest.mark.cov()
    @pytest.mark.parametrize("env", ["testing", "live"])
    def test_check_doi_filtering(
        self,
        mocker: MockerFixture,
        fx_logger: logging.Logger,
        fx_config: Config,
        fx_gitlab_source: GitLabSource,
        fx_bas_repo: BasRepository,
        fx_bas_cat_env: BasCatEnv,
        env: SiteEnvironment,
    ):
        """
        Can filter out DOI checks from non-live environment.

        The repo on the untrusted sub-catalogue is replaced with a mock that returns a test record with all check types
        (File ID: `cf80b941-3de6-4a04-8f5a-a2349c1e3ae0`).

        The checker on the untrusted sub-catalogue instance is replaced with a mock to capture the arguments passed to
        it to check DOI checks are removed if needed.
        """
        record = deepcopy(all_checks_test_record)
        record.identification.aggregations = Aggregations([])

        store = GitLabStore(logger=fx_logger, source=fx_gitlab_source, access_token=fx_config.STORE_GITLAB_TOKEN)
        mocker.patch.object(store, "select", return_value=[record])
        mocker.patch.object(store, "select_one", return_value=record)
        mocker.patch.object(type(store), "head_commit", new_callable=PropertyMock, return_value="x")
        mocker.patch.object(type(store), "_project", new_callable=PropertyMock, return_value="x")
        mocker.patch.object(fx_bas_repo, "_make_gitlab_store", return_value=store)
        fx_bas_cat_env._untrusted._repo = fx_bas_repo

        mock_checker = mocker.MagicMock()
        mocker.patch.object(fx_bas_cat_env, "_checker", mock_checker)

        fx_bas_cat_env._untrusted._env = env

        fx_bas_cat_env.check()
        checks = mock_checker.check.call_args[1]["checks"]
        if env == "live":
            assert any(check.type == CheckType.DOI_REDIRECTS for check in checks)
        else:
            assert not any(check.type == CheckType.DOI_REDIRECTS for check in checks)


class TestBasCatalogue:
    """Test BAS data catalogue subclass."""

    def test_init(self, fx_logger: logging.Logger, fx_config: Config, fx_s3_client: S3Client):
        """Can create a BAS catalogue instance."""
        cat = BasCatalogue(logger=fx_logger, config=fx_config, s3=fx_s3_client)
        assert isinstance(cat, BasCatalogue)
        assert isinstance(cat._envs["testing"], BasCatEnv)
        assert isinstance(cat._envs["live"], BasCatEnv)

    def test_commit(self, mocker: MockerFixture, fx_bas_catalogue: BasCatalogue, fx_record_model_min: Record):
        """
        Can commit records to catalogue repository.

        Commits are not actually performed.
        """
        mocker.patch.object(
            fx_bas_catalogue.repo,
            "upsert_records",
            return_value=GitUpsertResults(
                branch="x",
                commit="x",
                new_identifiers=[fx_record_model_min.file_identifier],
                updated_identifiers=[],
            ),
        )

        result = fx_bas_catalogue.commit(
            records=[fx_record_model_min],
            context=GitUpsertContext(title="x", message="x", author_name="x", author_email="x"),
        )
        assert result is not None

    @pytest.mark.cov()
    @pytest.mark.parametrize("env", ["testing", "live"])
    def test_export(self, mocker: MockerFixture, fx_bas_catalogue: BasCatalogue, env: SiteEnvironment):
        """
        Can export environment's static site.

        Exports are not actually run, this test only verifies environment logic.
        """
        mocker.patch.object(fx_bas_catalogue._envs[env], "export", return_value=None)
        fx_bas_catalogue.export(env=env)

    @pytest.mark.cov()
    @pytest.mark.parametrize("env", ["testing", "live"])
    def test_check(self, mocker: MockerFixture, fx_bas_catalogue: BasCatalogue, env: SiteEnvironment):
        """
        Can check environment's static site.

        Checks are not actually run, this test only verifies environment logic.
        """
        mocker.patch.object(fx_bas_catalogue._envs[env], "check", return_value=None)
        fx_bas_catalogue.check(env=env)
