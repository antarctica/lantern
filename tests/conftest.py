from __future__ import annotations

import csv
import importlib
import logging
import os
import shutil
import socket
import sys
import time
from copy import deepcopy
from datetime import UTC, datetime
from functools import lru_cache
from http.client import HTTPConnection
from importlib.metadata import version
from pathlib import Path
from subprocess import PIPE, Popen
from tempfile import TemporaryDirectory
from typing import TYPE_CHECKING, get_args
from unittest.mock import MagicMock, PropertyMock

import pytest
from bas_metadata_library.standards.magic_administration.v1 import AdministrationMetadata
from bas_metadata_library.standards.magic_administration.v1.utils import AdministrationKeys, AdministrationWrapper
from boto3 import client as BotoClient  # noqa: N812
from gitlab import Gitlab
from moto import mock_aws

from lantern.catalogues.bas import BasCatalogue, BasCatEnv, BasCatTrusted, BasCatUntrusted
from lantern.checks import Checker, CheckRunner
from lantern.config import Config
from lantern.exporters.cloudfront import CloudFrontExporter
from lantern.exporters.local import LocalExporter
from lantern.exporters.rsync import RsyncExporter
from lantern.exporters.s3 import S3Exporter
from lantern.lib.magic_distribution.arcgis.client import ArcGisClient
from lantern.lib.magic_distribution.arcgis.gis.dataclasses import Item as ArcGisItem
from lantern.lib.magic_distribution.arcgis.gis.dataclasses import ItemProperties as ArcGisItemProperties
from lantern.lib.magic_distribution.arcgis.gis.enums import ItemType as ArcGisItemType
from lantern.lib.magic_distribution.arcgis.gis.enums import SharingLevel as ArcGisSharingLevel
from lantern.lib.magic_distribution.arcgis.models.artefact import ArtefactArcGisService
from lantern.lib.magic_distribution.formats import ArtefactFormatLabel, ArtefactFormats
from lantern.lib.magic_distribution.models.artefact import (
    ArtefactLocalFile,
)
from lantern.lib.magic_distribution.sharepoint.client import MagicResourceDistributionClient, SharePointClient
from lantern.lib.magic_distribution.sharepoint.models.artefact import (
    ArtefactMAGICResourceDistributionFile,
    ArtefactSharePointFile,
)
from lantern.lib.magic_distribution.sharepoint.models.types import ArtefactMetadata
from lantern.lib.metadata_library.models.record.elements.common import Date, Dates, Identifiers
from lantern.lib.metadata_library.models.record.enums import HierarchyLevelCode
from lantern.lib.metadata_library.models.record.presets.admin import OPEN_ACCESS
from lantern.lib.metadata_library.models.record.record import Record as RecordBase
from lantern.lib.metadata_library.models.record.utils.admin import set_admin
from lantern.models.checks import Check, CheckType
from lantern.models.item.arcgis.item import ItemArcGis
from lantern.models.item.base.elements import Link
from lantern.models.item.base.enums import AccessLevel
from lantern.models.item.base.item import ItemBase, ItemSummaryBase
from lantern.models.item.catalogue.elements import Dates as ItemCatDates
from lantern.models.item.catalogue.elements import Identifiers as ItemCatIdentifiers
from lantern.models.item.catalogue.item import ItemCatalogue
from lantern.models.item.catalogue.special.physical_map import ItemCataloguePhysicalMap
from lantern.models.item.catalogue.tabs import AdditionalInfoTab, AdminTab
from lantern.models.record.const import CATALOGUE_NAMESPACE
from lantern.models.record.record import Record
from lantern.models.record.revision import RecordRevision
from lantern.models.site import ExportMeta, SiteContent, SiteEntry, SiteEnvironment, SiteMeta, SitePageMeta
from lantern.outputs.item_html import ItemAliasesOutput, ItemCatalogueOutput
from lantern.outputs.items_bas_website import ItemsBasWebsiteOutput
from lantern.outputs.record_iso import RecordIsoHtmlOutput, RecordIsoJsonOutput, RecordIsoXmlOutput
from lantern.outputs.records_waf import RecordsWafOutput
from lantern.outputs.site_api import SiteApiOutput
from lantern.outputs.site_health import SiteHealthOutput
from lantern.outputs.site_index import SiteIndexOutput
from lantern.outputs.site_pages import SitePagesOutput
from lantern.outputs.site_resources import SiteResourcesOutput
from lantern.repositories.bas import BasRepository
from lantern.site import Site
from lantern.stores.algolia import AlgoliaStore
from lantern.stores.gitlab import GitLabSource, GitLabStore
from lantern.stores.gitlab_cache import GitLabCachedStore, GitLabLocalCache
from lantern.utils import get_jinja_env, minify_html
from tests.resources.admin_keys import test_keys
from tests.resources.catalogues.fake_catalogue import FakeCatalogue
from tests.resources.repositories.fake_repository import FakeRepository
from tests.resources.stores.fake_records_store import FakeRecordsStore

if TYPE_CHECKING:
    from collections.abc import Callable, Generator

    from mypy_boto3_cloudfront import CloudFrontClient
    from mypy_boto3_s3 import S3Client
    from pytest_mock import MockerFixture

    from lantern.models.item.algolia.item import ObjectRecord
    from lantern.repositories.base import RecordsProtocol
    from lantern.stores.base import SelectRecordProtocol, SelectRecordsProtocol


def reset_site_singletons() -> None:
    """
    Reset Site module singletons for test isolation.

    Must be called when switching between different records protocol implementations to prevent singleton pollution.
    """
    mod = importlib.import_module("lantern.site")
    mod._RECORDS_SINGLETON = None
    mod._ISO_HTML_XSLT_SINGLETON = None


def has_network() -> bool:
    """
    Determine if network access is available.

    Intended for use with `pytest.mark.skipif()` statements for tests that require online resources.

    E.g.:
    ```
    from tests.conftest import has_network

    @pytest.mark.skipif(not has_network(), reason="network unavailable")
    def test_foo():
        ...
    ```
    """
    try:
        socket.create_connection(("1.1.1.1", 53), timeout=1)
    except OSError:
        return False
    else:
        return True


@pytest.fixture(scope="session")
def vcr_config():
    """Pytest Recording config."""
    return {
        "filter_headers": ["Authorization", "PRIVATE-TOKEN", "x-algolia-api-key"],
        "filter_post_data_parameters": ["client_secret"],
    }


def freezer_time() -> datetime:
    """Freezer time for tests."""
    return datetime(2014, 6, 30, 14, 30, second=45, tzinfo=UTC)


@pytest.fixture()
def fx_freezer_time() -> datetime:
    """Freezer time for tests."""
    return freezer_time()


@pytest.fixture()
def fx_package_version() -> str:
    """Package version."""
    return version("lantern")


@pytest.fixture()
def fx_logger() -> logging.Logger:
    """App logger."""
    logger = logging.getLogger("lantern")
    logger.setLevel(logging.DEBUG)
    return logger


@pytest.fixture()
def fx_config(tmp_path: Path) -> Config:
    """
    App configuration.

    With temporary path for GitLab store cache.
    """
    os.environ["LANTERN_STORE_GITLAB_CACHE_PATH"] = str(tmp_path)
    return Config()


@pytest.fixture()
def fx_site_page_meta() -> SitePageMeta:
    """Site page metadata."""
    return SitePageMeta(title="x", url="x", description="x", inc_meta=False)


@pytest.fixture()
def fx_site_entry() -> SiteEntry:
    """Site entry item."""
    return SiteEntry(path=Path("x"), media_type="x")


@pytest.fixture()
def fx_site_content(fx_site_entry: SiteEntry) -> SiteContent:
    """Site content item."""
    return SiteContent(content="x", **vars(fx_site_entry))


@pytest.fixture()
def fx_site_meta(fx_config: Config) -> SiteMeta:
    """Site build metadata."""
    return SiteMeta.from_config(config=fx_config, env="testing", build_repo_ref="83fake48")


@pytest.fixture()
def fx_export_meta(fx_config: Config) -> ExportMeta:
    """Exporter build metadata (superset of site metadata)."""
    return ExportMeta.from_config(config=fx_config, env="testing", build_repo_ref="83fake48")


@pytest.fixture()
def fx_check() -> Check:
    """Site/resource content check."""
    return Check(type=CheckType.NONE, url="https://example.com/index.html")


@lru_cache(maxsize=1)
def _admin_meta_keys() -> AdministrationKeys:
    """
    BAS Metadata Library administration metadata test encryption and signing keys.

    These test keys are not secret and so not sensitive.

    Standalone method to allow use outside of fixtures in test parametrisation.

    Cached for better performance.
    """
    return test_keys()


@pytest.fixture()
def fx_admin_meta_keys() -> AdministrationKeys:
    """Administration keys for signing and encrypting administrative metadata."""
    return _admin_meta_keys()


@pytest.fixture()
def fx_admin_meta_element() -> AdministrationMetadata:
    """Administrative metadata element."""
    return AdministrationMetadata(id="x")


@pytest.fixture()
def fx_admin_wrapper(fx_admin_meta_keys: AdministrationKeys):
    """Administrative metadata wrapper."""
    return AdministrationWrapper(fx_admin_meta_keys)


"""
Record (Configs) and Item fixtures

| Package         | Type                     | Fixture                         | Inherits                        |
| --------------- | ------------------------ | ------------------------------- | ------------------------------- |
| MetadataLibrary | dict                     | fx_lib_record_config_min_iso    | -                               |
|                 | dict                     | fx_lib_record_config_min_magic  | fx_lib_record_config_min_iso    |
|                 | Record (RecordBase)      | fx_lib_record_model_min_iso     | fx_lib_record_config_min_iso    |
| Lantern         | dict                     | fx_record_config_min            | fx_lib_record_config_min_iso    |
|                 | dict                     | fx_revision_config_min          | fx_record_config_min            |
|                 | dict                     | fx_item_config_min_base         | fx_revision_config_min          |
|                 | dict                     | fx_item_config_min_catalogue    | fx_item_config_min_base         |
|                 | dict                     | fx_item_config_min_physical_map | fx_item_config_min_catalogue    |
|                 | Record                   | fx_record_model_min             | fx_record_config_min            |
|                 | RecordRevision           | fx_revision_model_min           | fx_revision_config_min          |
|                 | ItemBase                 | fx_item_base_model_min          | fx_item_config_min_base         |
|                 | ItemCatalogue            | fx_item_cat_model_min           | fx_item_config_min_catalogue    |
|                 | ItemCatalogue            | fx_item_cat_model_open          | _item_cat_model_min             |
|                 | ItemCataloguePhysicalMap | fx_item_physical_map_model_min  | fx_item_config_min_physical_map |
"""


def _lib_record_config_min_iso() -> dict:
    """
    Minimal (base) record configuration (ISO).

    Minimal record that will validate against the BAS Metadata Library ISO 19115:2003 / 19115-2:2009 v4 schema.

    Types must be safe to encode as JSON.

    Standalone method to allow use outside of fixtures in test parametrisation.
    """
    return {
        "metadata": {
            "contacts": [{"organisation": {"name": "x"}, "role": ["pointOfContact"]}],
            "date_stamp": "2014-06-30",
        },
        "identification": {
            "title": {"value": "x"},
            "dates": {"creation": "2014-06-30"},
            "abstract": "x",
            "language": "eng",
        },
    }


@pytest.fixture()
def fx_lib_record_config_min_iso() -> dict:
    """
    Minimal (base) record configuration (ISO).

    Fixture wrapper for `_lib_record_config_min_iso()`.
    """
    return _lib_record_config_min_iso()


@pytest.fixture()
def fx_lib_record_config_min_magic(fx_lib_record_config_min_iso: dict) -> dict:
    """
    Minimal (base) record configuration (MAGIC presets).

    Minimal record that can create a valid RecordMagic instance. Does not include properties the preset will
    configure automatically (such as identifiers, contacts, domain consistencies).

    Types must be safe to encode as JSON.
    """
    return {"file_identifier": "x", "hierarchy_level": "product", **fx_lib_record_config_min_iso}


@pytest.fixture()
def fx_lib_record_model_min_iso(fx_lib_record_config_min_iso: dict) -> RecordBase:
    """Minimal (base) Record model instance."""
    return RecordBase.loads(fx_lib_record_config_min_iso)


def _record_config_min() -> dict:
    """
    Minimal record configuration (catalogue).

    Minimal configuration that will validate against the Data Catalogue Record model.

    Types must be safe to encode as JSON.

    Standalone method to allow use outside of fixtures in test parametrisation.
    """
    config: dict = {"file_identifier": "x", "hierarchy_level": "product", **deepcopy(_lib_record_config_min_iso())}
    config["identification"]["identifiers"] = [
        {
            "identifier": config["file_identifier"],
            "href": f"https://{CATALOGUE_NAMESPACE}/items/{config['file_identifier']}",
            "namespace": CATALOGUE_NAMESPACE,
        }
    ]
    config["identification"]["contacts"] = [{**deepcopy(config["metadata"]["contacts"][0]), "email": "x"}]

    return config


@pytest.fixture()
def fx_record_config_min() -> dict:
    """
    Minimal record configuration (catalogue).

    Wrapper for `_record_config_min()`.
    """
    return _record_config_min()


def _revision_config_min() -> dict:
    """
    Minimal record configuration (catalogue revision).

    Minimal configuration for a Data Catalogue Record Revision model.

    Types must be safe to encode as JSON.

    Standalone method to allow use outside of fixtures in test parametrisation.
    """
    return {"file_revision": "x", **deepcopy(_record_config_min())}


@pytest.fixture()
def fx_revision_config_min(fx_record_config_min: dict) -> dict:
    """
    Minimal record configuration (catalogue revision).

    Wrapper for `_revision_config_min()`.
    """
    return _revision_config_min()


def _item_config_min_base() -> dict:
    """
    Minimal record configuration (catalogue).

    Minimal configuration for an ItemBase model.

    Types must be safe to encode as JSON.

    Standalone method to allow use outside of fixtures in test parametrisation.
    """
    return deepcopy(_revision_config_min())


@pytest.fixture()
def fx_item_config_min_base(fx_revision_config_min: dict) -> dict:
    """
    Minimal record configuration (catalogue).

    Wrapper for `_item_config_min_base()`.
    """
    return _item_config_min_base()


def _item_config_min_catalogue() -> dict:
    """
    Minimal record configuration (catalogue).

    Minimal configuration for an ItemCatalogue model.

    Types must be safe to encode as JSON.

    Standalone method to allow use outside of fixtures in test parametrisation.
    """
    config = deepcopy(_item_config_min_base())
    config["identification"]["contacts"] = deepcopy(config["metadata"]["contacts"])
    config["identification"]["contacts"][0]["email"] = "x"

    return config


@pytest.fixture()
def fx_item_config_min_catalogue() -> dict:
    """
    Minimal record configuration (catalogue).

    Wrapper for `_item_config_min_catalogue()`.
    """
    return _item_config_min_catalogue()


@pytest.fixture()
def fx_item_config_min_physical_map(fx_item_config_min_catalogue: dict) -> dict:
    """
    Minimal record configuration (catalogue physical maps).

    Minimal configuration for a Data Catalogue Record Revision model.

    Types must be safe to encode as JSON.
    """
    config = deepcopy(fx_item_config_min_catalogue)
    config["hierarchy_level"] = HierarchyLevelCode.PAPER_MAP_PRODUCT.value
    config["identification"]["aggregations"] = [
        {
            "identifier": {
                "identifier": "x",
                "href": f"https://{CATALOGUE_NAMESPACE}/items/x",
                "namespace": CATALOGUE_NAMESPACE,
            },
            "association_type": "isComposedOf",
            "initiative_type": "paperMap",
        }
    ]
    return config


@pytest.fixture()
def fx_record_model_min(fx_record_config_min: dict) -> Record:
    """Minimal record model instance."""
    return Record.loads(fx_record_config_min)


@pytest.fixture()
def fx_revision_model_min(fx_revision_config_min: dict) -> RecordRevision:
    """Minimal record revision model instance."""
    return RecordRevision.loads(fx_revision_config_min)


@pytest.fixture()
def fx_item_base_model_min(fx_item_config_min_base: dict) -> ItemBase:
    """Minimal ItemBase model instance."""
    return ItemBase(record=RecordRevision.loads(fx_item_config_min_base))


@pytest.fixture()
def fx_item_summary_base_model_min(fx_item_config_min_base: dict) -> ItemSummaryBase:
    """Minimal ItemSummaryBase model instance."""
    return ItemSummaryBase(record=RecordRevision.loads(fx_item_config_min_base))


def render_item_catalogue(item: ItemCatalogue) -> str:
    """Render item to HTML."""
    _jinja = get_jinja_env()
    _template_path = "_views/item.html.j2"
    raw = _jinja.get_template(_template_path).render(item=item, meta=item.site_meta)
    return minify_html(raw)


def _item_cat_model_min() -> ItemCatalogue:
    """
    Minimal ItemCatalogue model instance.

    Includes minimal admin metadata required by admin tab.

    Standalone method to allow use outside of fixtures in test parametrisation.
    """
    meta = SiteMeta.from_config(config=Config(), env="testing", build_repo_ref="83fake48")
    # noinspection PyTypeChecker
    model = ItemCatalogue(
        site_meta=meta,
        record=RecordRevision.loads(_item_config_min_catalogue()),
        admin_meta_keys=_admin_meta_keys(),
        trusted_context=True,
        select_record=_select_record,
    )
    # noinspection PyTypeChecker
    set_admin(keys=model._admin_keys, record=model._record, admin_meta=AdministrationMetadata(id=model.resource_id))
    return model


@pytest.fixture()
def fx_item_cat_model_min(
    fx_site_meta: SiteMeta,
    fx_item_config_min_catalogue: dict,
    fx_admin_meta_keys: AdministrationKeys,
    fx_select_record: SelectRecordProtocol,
) -> ItemCatalogue:
    """
    Minimal ItemCatalogue model instance.

    Includes minimal admin metadata and admin keys required by admin tab.
    """
    model = ItemCatalogue(
        site_meta=fx_site_meta,
        record=RecordRevision.loads(fx_item_config_min_catalogue),
        admin_meta_keys=fx_admin_meta_keys,
        trusted_context=True,
        select_record=fx_select_record,
    )
    set_admin(keys=fx_admin_meta_keys, record=model._record, admin_meta=AdministrationMetadata(id=model.resource_id))
    return model


@pytest.fixture()
def fx_item_cat_model_open(
    fx_item_cat_model_min: ItemCatalogue,
    fx_admin_meta_keys: AdministrationKeys,
    fx_item_config_min_catalogue: dict,
) -> ItemCatalogue:
    """Minimal cloned ItemCatalogue model instance with minimal admin metadata to allow open access."""
    model = _item_cat_model_min()
    set_admin(
        keys=fx_admin_meta_keys,
        record=model._record,
        admin_meta=AdministrationMetadata(
            id=model.resource_id, metadata_permissions=[OPEN_ACCESS], resource_permissions=[OPEN_ACCESS]
        ),
    )
    return model


@pytest.fixture()
def fx_item_physical_map_model_min(
    fx_site_meta: SiteMeta,
    fx_item_config_min_physical_map: dict,
    fx_admin_meta_keys: AdministrationKeys,
    fx_select_record: SelectRecordProtocol,
) -> ItemCataloguePhysicalMap:
    """
    Minimal ItemCataloguePhysicalMap model instance.

    Includes minimal admin metadata required by admin tab.
    """
    model = ItemCataloguePhysicalMap(
        site_meta=fx_site_meta,
        record=RecordRevision.loads(fx_item_config_min_physical_map),
        admin_meta_keys=fx_admin_meta_keys,
        trusted_context=True,
        select_record=fx_select_record,
    )
    set_admin(keys=fx_admin_meta_keys, record=model._record, admin_meta=AdministrationMetadata(id=model.resource_id))
    return model


def _select_record(identifier: str) -> RecordRevision:
    """
    Minimal record lookup method.

    Standalone method to allow use outside of fixtures.
    """
    record = RecordRevision.loads(deepcopy(_revision_config_min()))
    record.file_identifier = identifier
    return record


def _select_records(file_identifiers: set[str]) -> list[RecordRevision]:
    """
    Minimal records fetch method.

    Standalone method to allow use outside of fixtures.
    """
    return [_select_record(fid) for fid in file_identifiers]


def _select_records_fixed(file_identifiers: set[str] | None = None) -> list[RecordRevision]:
    """
    Minimal records fetch method returning a fixed set of records.

    `file_identifiers` parameter is ignored but needed for compatibility with the SelectRecordsProtocol.

    Standalone method to allow use outside of fixtures.
    """
    return [_select_record("x")]


@pytest.fixture()
def fx_select_record() -> Callable[[str], RecordRevision]:
    """Minimal record lookup method."""
    return _select_record


@pytest.fixture()
def fx_select_records() -> SelectRecordsProtocol:
    """Minimal records lookup method."""
    # noinspection PyTypeChecker
    return _select_records


@pytest.fixture()
def fx_select_records_fixed() -> SelectRecordsProtocol:
    """Minimal records lookup method returning a fixed set of records."""
    return _select_records_fixed


@pytest.fixture()
def fx_item_cat_info_tab_minimal(fx_site_meta: SiteMeta) -> AdditionalInfoTab:
    """Minimal ItemCatalogue additional information tab."""
    dates = ItemCatDates(dates=Dates(creation=Date(date=datetime(2014, 6, 30, 14, 30, second=45, tzinfo=UTC))))
    identifiers = ItemCatIdentifiers(Identifiers([]))
    return AdditionalInfoTab(
        item_id="x",
        item_type=HierarchyLevelCode.PRODUCT,
        identifiers=identifiers,
        edition=None,
        dates=dates,
        datestamp=datetime(2014, 6, 30, 14, 30, second=45, tzinfo=UTC).date(),
        kv={},
        build_time=fx_site_meta.build_time,
    )


@pytest.fixture()
def fx_item_cat_admin_tab_min() -> AdminTab:
    """Minimal ItemCatalogue admin tab."""
    return AdminTab(
        trusted=True,
        item_id="x",
        revision=Link(value="x", href="x", external=True),
        gitlab_issues=[],
        restricted=False,
        metadata_access=AccessLevel.NONE,
        resource_access=AccessLevel.NONE,
        admin_meta=None,
    )


@pytest.fixture()
def fx_item_algolia_object_min() -> ObjectRecord:
    """Minimal ItemAlgolia ObjectRecord typed-dict."""
    obj: ObjectRecord = {
        "objectID": "x",
        "objectType": "PRODUCT",
        "objectTypeIcon": "fa-regular fa-file-fragment",
        "objectRevID": "x",
        "objectRevDate": 1404086400,
        "objectRecData": '["o", "x", "x", "2014-06-30"]',
        "type": "PRODUCT",
        "name": "x",
        "nameHtml": "<em>x</em>",
        "restricted": True,
    }
    return obj


@pytest.fixture()
def fx_item_arc_model_min(fx_record_model_min: Record, fx_lib_arcgis_item: ArcGisItem):
    """Minimal ItemArcGis model instance."""
    return ItemArcGis(fx_record_model_min, arcgis_item=fx_lib_arcgis_item)


def _init_fake_store(logger: logging.Logger) -> FakeRecordsStore:
    """Callable to initialise a FakeRecordsStore."""
    return FakeRecordsStore(logger=logger)


@pytest.fixture()
def fx_fake_store(fx_logger: logging.Logger) -> FakeRecordsStore:
    """Fake records store."""
    return _init_fake_store(fx_logger)


@pytest.fixture()
def fx_gitlab_source(fx_config: Config) -> GitLabSource:
    """GitLab store source."""
    return GitLabSource(
        endpoint=fx_config.STORE_GITLAB_ENDPOINT,
        project=fx_config.STORE_GITLAB_PROJECT_ID,
        ref=fx_config.STORE_GITLAB_DEFAULT_BRANCH,
    )


@pytest.fixture()
def fx_gitlab_store(fx_logger: logging.Logger, fx_config: Config, fx_gitlab_source: GitLabSource) -> GitLabStore:
    """GitLab store."""
    return GitLabStore(logger=fx_logger, source=fx_gitlab_source, access_token=fx_config.STORE_GITLAB_TOKEN)


@pytest.fixture()
def fx_gitlab_cache(
    tmp_path: Path, fx_logger: logging.Logger, fx_config: Config, fx_gitlab_source: GitLabSource
) -> GitLabLocalCache:
    """GitLab local cache."""
    return GitLabLocalCache(
        logger=fx_logger,
        parallel_jobs=fx_config.PARALLEL_JOBS,
        path=Path(tmp_path) / ".cache",
        gitlab_token="x",  # noqa: S106
        gitlab_client=Gitlab(url=fx_gitlab_source.endpoint, private_token=fx_config.STORE_GITLAB_TOKEN),
        gitlab_source=fx_gitlab_source,
    )


def _gitlab_cache_create(cache: GitLabLocalCache) -> None:
    """
    Copy static GitLab local cache to simulate cloning from remote repository.

    Intended to be used as a side effect when mocking the `GitLabStore._create` method.
    """
    cache_src = Path(__file__).resolve().parent / "resources" / "stores" / "gitlab_cache"
    shutil.copytree(cache_src, cache._path, dirs_exist_ok=True)


@pytest.fixture()
def fx_gitlab_cache_pop(mocker: MockerFixture, fx_gitlab_cache: GitLabLocalCache) -> GitLabLocalCache:
    """
    GitLab local cache populated with records.

    To simulate and bypass fetching records from remote repository.
    """
    mocker.patch.object(fx_gitlab_cache, "_create", side_effect=lambda: _gitlab_cache_create(fx_gitlab_cache))
    fx_gitlab_cache._create()
    return fx_gitlab_cache


@pytest.fixture()
def fx_gitlab_cache_frozen(fx_gitlab_cache: GitLabLocalCache) -> GitLabLocalCache:
    """Frozen GitLab local cache populated with records."""
    fx_gitlab_cache._frozen = True
    _gitlab_cache_create(fx_gitlab_cache)
    return fx_gitlab_cache


@pytest.fixture()
def fx_gitlab_cached_store(
    tmp_path: Path, fx_logger: logging.Logger, fx_config: Config, fx_gitlab_source: GitLabSource
) -> GitLabStore:
    """GitLab cached store."""
    return GitLabCachedStore(
        logger=fx_logger,
        source=fx_gitlab_source,
        access_token=fx_config.STORE_GITLAB_TOKEN,
        parallel_jobs=fx_config.PARALLEL_JOBS,
        cache_dir=Path(tmp_path) / ".cache",
    )


@pytest.fixture()
def fx_gitlab_cached_store_frozen(fx_gitlab_cached_store: GitLabCachedStore) -> GitLabCachedStore:
    """Frozen GitLab cached store."""
    fx_gitlab_cached_store._frozen = True
    return fx_gitlab_cached_store


@pytest.fixture()
def fx_gitlab_cached_store_pop(
    mocker: MockerFixture, fx_gitlab_cached_store: GitLabCachedStore, fx_gitlab_cache_pop: GitLabLocalCache
) -> GitLabCachedStore:
    """GitLab cached store with a populated/existing cache."""
    # mock:
    # - fx_gitlab_cache_pop._project.commits.get to return an object with an 'attributes' dict property
    # - fx_gitlab_cache_pop._project.http_url_to_repo to return a URL
    mock_project = MagicMock()
    mock_commit = MagicMock()
    mock_commit.attributes = {"id": "x"}
    mock_project.commits.get.return_value = mock_commit
    mock_project.http_url_to_repo = "https://gitlab.example.com/x.git"
    mocker.patch.object(type(fx_gitlab_cache_pop), "_project", new_callable=PropertyMock, return_value=mock_project)

    fx_gitlab_cached_store._cache = fx_gitlab_cache_pop
    return fx_gitlab_cached_store


@pytest.fixture()
def fx_algolia_store(fx_logger: logging.Logger) -> AlgoliaStore:
    """Algolia store."""
    return AlgoliaStore(logger=fx_logger, app_id="x", api_key="x", index="x")


@pytest.fixture()
def fx_fake_repo(fx_logger: logging.Logger, fx_config: Config, fx_fake_store: FakeRecordsStore) -> FakeRepository:
    """Fake repository instance."""
    return FakeRepository(logger=fx_logger, config=fx_config, store=fx_fake_store)


@pytest.fixture()
def fx_records_snapshot(fx_fake_repo: FakeRepository) -> RecordsProtocol:
    """Records snapshot protocol using a fake repository."""
    with fx_fake_repo.snapshot() as snapshot:
        yield snapshot


@pytest.fixture()
def fx_bas_repo(fx_logger: logging.Logger, fx_config: Config) -> BasRepository:
    """BAS Catalogue repository instance."""
    return BasRepository(logger=fx_logger, config=fx_config)


@pytest.fixture()
def fx_bas_repo_cached_store_pop(
    mocker: MockerFixture, fx_bas_repo: BasRepository, fx_gitlab_cached_store_pop: GitLabCachedStore
):
    """BAS Catalogue repository, with frozen and cached GitLab store, populated with a single record."""
    mocker.patch.object(fx_bas_repo, "_make_gitlab_store", return_value=fx_gitlab_cached_store_pop)
    return fx_bas_repo


@pytest.fixture()
def fx_bas_repo_min_cat_record(
    mocker: MockerFixture,
    fx_logger: logging.Logger,
    fx_config: Config,
    fx_bas_repo: BasRepository,
    fx_gitlab_source: GitLabSource,
    fx_item_cat_model_min: ItemCatalogue,
):
    """
    BAS Catalogue record instance, populated with a single minimal catalogue record.

    Mocks repo to return a fixed store, itself mocked to return fixed records.
    """
    record = fx_item_cat_model_min.record
    gitlab = GitLabStore(logger=fx_logger, source=fx_gitlab_source, access_token=fx_config.STORE_GITLAB_TOKEN)
    mocker.patch.object(gitlab, "select", return_value=[record])
    mocker.patch.object(type(gitlab), "head_commit", new_callable=PropertyMock, return_value="x")
    # patched on the type as dunder methods are looked up on the class, not the instance
    # uncached GitLab stores cannot count records, but the store this stands in for (a cached store) can
    mocker.patch.object(type(gitlab), "__len__", return_value=1)
    mocker.patch.object(fx_bas_repo, "_make_gitlab_store", return_value=gitlab)

    mock_algolia = mocker.MagicMock()
    mocker.patch.object(fx_bas_repo, "_make_algolia_store", return_value=mock_algolia)

    return fx_bas_repo


def _index_site_entries(outputs: list[SiteEntry]) -> dict[Path, SiteEntry]:
    """Index site entry outputs by path."""
    return {output.path: output for output in outputs}


@pytest.fixture()
def fx_item_output(
    fx_logger: logging.Logger,
    fx_export_meta: ExportMeta,
    fx_revision_model_min: RecordRevision,
    fx_select_record: SelectRecordProtocol,
) -> ItemCatalogueOutput:
    """Catalogue item output."""
    return ItemCatalogueOutput(
        logger=fx_logger, meta=fx_export_meta, record=fx_revision_model_min, select_record=fx_select_record
    )


@pytest.fixture()
def fx_item_aliases_output(
    fx_logger: logging.Logger, fx_export_meta: ExportMeta, fx_revision_model_min: RecordRevision
) -> ItemAliasesOutput:
    """Catalogue item aliases output."""
    return ItemAliasesOutput(logger=fx_logger, meta=fx_export_meta, record=fx_revision_model_min)


@pytest.fixture()
def fx_record_iso_xml_output(
    fx_logger: logging.Logger, fx_export_meta: ExportMeta, fx_revision_model_min: RecordRevision
) -> RecordIsoXmlOutput:
    """ISO 19115 record XML output."""
    return RecordIsoXmlOutput(logger=fx_logger, meta=fx_export_meta, record=fx_revision_model_min)


@pytest.fixture()
def fx_records_bas_website_output(
    fx_logger: logging.Logger, fx_export_meta: ExportMeta, fx_select_records: SelectRecordsProtocol
) -> ItemsBasWebsiteOutput:
    """BAS Public Website Search items output (empty)."""
    return ItemsBasWebsiteOutput(logger=fx_logger, meta=fx_export_meta, select_records=fx_select_records)


@pytest.fixture()
def fx_records_waf_output(
    fx_logger: logging.Logger, fx_export_meta: ExportMeta, fx_select_records: SelectRecordsProtocol
) -> RecordsWafOutput:
    """Records WAF output (empty)."""
    return RecordsWafOutput(logger=fx_logger, meta=fx_export_meta, select_records=fx_select_records)


@pytest.fixture()
def fx_local_exporter(tmp_path: Path, fx_logger: logging.Logger) -> LocalExporter:
    """Local filesystem exporter using a temporary directory."""
    return LocalExporter(logger=fx_logger, path=tmp_path / "local")


@pytest.fixture()
def fx_rsync_exporter(tmp_path: Path, fx_logger: logging.Logger) -> RsyncExporter:
    """Rsync exporter using a temporary directory."""
    return RsyncExporter(logger=fx_logger, path=tmp_path / "rsync")


@pytest.fixture()
def fx_s3_bucket_name() -> str:
    """S3 bucket name."""
    return "testing"


@pytest.fixture()
def fx_s3_client(mocker: MockerFixture, fx_s3_bucket_name: str) -> S3Client:
    """Mocked S3 client with testing bucket pre-created."""
    mock_config = mocker.Mock()
    type(mock_config).AWS_ACCESS_ID = PropertyMock(return_value="x")
    type(mock_config).AWS_ACCESS_SECRET = PropertyMock(return_value="x")
    type(mock_config).AWS_REGION = PropertyMock(return_value="eu-west-1")

    with mock_aws():
        client = BotoClient(
            "s3",
            aws_access_key_id=mock_config.AWS_ACCESS_ID,
            aws_secret_access_key=mock_config.AWS_ACCESS_SECRET,
            region_name=mock_config.AWS_REGION,
        )

        client.create_bucket(
            Bucket=fx_s3_bucket_name,
            CreateBucketConfiguration={"LocationConstraint": mock_config.AWS_REGION},
        )

        yield client


@pytest.fixture()
def fx_cf_client(mocker: MockerFixture) -> CloudFrontClient:
    """Mocked S3 client with testing distribution pre-created."""
    mock_config = mocker.Mock()
    type(mock_config).AWS_ACCESS_ID = PropertyMock(return_value="x")
    type(mock_config).AWS_ACCESS_SECRET = PropertyMock(return_value="x")
    type(mock_config).AWS_REGION = PropertyMock(return_value="eu-west-1")

    config = {
        "CallerReference": "x",
        "Origins": {
            "Quantity": 1,
            "Items": [
                {
                    "Id": "origin1",
                    "DomainName": f"x.s3.{mock_config.AWS_REGION}.amazonaws.com",
                    "OriginPath": "/example",
                    "S3OriginConfig": {"OriginAccessIdentity": "origin-access-identity/cloudfront/00000000000001"},
                }
            ],
        },
        "DefaultCacheBehavior": {
            "TargetOriginId": "origin1",
            "ViewerProtocolPolicy": "allow-all",
            "MinTTL": 10,
            "ForwardedValues": {"QueryString": False, "Cookies": {"Forward": "none"}},
        },
        "Comment": "optional comment that's not actually optional",
        "Enabled": True,
    }

    with mock_aws():
        client = BotoClient(
            "cloudfront",
            aws_access_key_id=mock_config.AWS_ACCESS_ID,
            aws_secret_access_key=mock_config.AWS_ACCESS_SECRET,
            region_name=mock_config.AWS_REGION,
        )
        # noinspection PyTypeChecker
        client.create_distribution(DistributionConfig=config)

        yield client


@pytest.fixture()
def fx_cf_distribution_id(fx_cf_client: CloudFrontClient) -> str:
    """
    CloudFront distribution name.

    Dynamically generated so retrieved from CloudFront client (opposite to S3 where we supply the ID).
    """
    return fx_cf_client.list_distributions()["DistributionList"]["Items"][0]["Id"]


@pytest.fixture()
def fx_s3_exporter(fx_logger: logging.Logger, fx_s3_client: S3Client, fx_s3_bucket_name: str) -> S3Exporter:
    """S3 exporter using mocked s3 client."""
    return S3Exporter(logger=fx_logger, s3=fx_s3_client, bucket=fx_s3_bucket_name, parallel_jobs=1)


@pytest.fixture()
def fx_cf_exporter(
    fx_logger: logging.Logger, fx_cf_client: CloudFrontClient, fx_cf_distribution_id: str
) -> CloudFrontExporter:
    """S3 exporter using mocked s3 client."""
    return CloudFrontExporter(logger=fx_logger, cloudfront=fx_cf_client, distribution=fx_cf_distribution_id)


@pytest.fixture()
def fx_reset_site_singletons() -> Generator[None]:
    """Reset singletons for test isolation."""
    reset_site_singletons()

    yield

    reset_site_singletons()


@pytest.fixture()
def fx_site(fx_logger: logging.Logger, fx_export_meta: ExportMeta, fx_records_snapshot: RecordsProtocol) -> Site:
    """Site generator using fake/test records."""
    return Site(logger=fx_logger, meta=fx_export_meta, records=fx_records_snapshot)


@pytest.fixture()
def fx_checker(mocker: MockerFixture, fx_logger: logging.Logger, fx_config: Config) -> Checker:
    """
    Checks generator.

    Check methods are disabled to avoid making real requests.
    """
    mocker.patch.object(CheckRunner, "run", return_value=None)
    return Checker(logger=fx_logger, config=fx_config)


@pytest.fixture()
def fx_fake_catalogue(tmp_path: Path, fx_logger: logging.Logger, fx_config: Config):
    """Fake catalogue instance."""
    return FakeCatalogue(logger=fx_logger, config=fx_config, base_path=tmp_path / "output")


@pytest.fixture()
def fx_bas_cat_untrusted(
    fx_logger: logging.Logger,
    fx_config: Config,
    fx_bas_repo_min_cat_record: BasRepository,
    fx_s3_client: S3Client,
    fx_s3_bucket_name: str,
) -> BasCatUntrusted:
    """
    BAS untrusted catalogue instance.

    Sets S3 export to local mock via mocked config.
    """
    return BasCatUntrusted(
        logger=fx_logger,
        config=fx_config,
        repo=fx_bas_repo_min_cat_record,
        s3=fx_s3_client,
        bucket=fx_s3_bucket_name,
        distribution=None,
        env="testing",
    )


@pytest.fixture()
def fx_bas_cat_trusted(
    tmp_path: Path,
    fx_logger: logging.Logger,
    fx_config: Config,
    fx_bas_repo_min_cat_record: BasRepository,
    fx_s3_client: S3Client,
    fx_s3_bucket_name: str,
) -> BasCatTrusted:
    """
    BAS trusted catalogue instance.

    Sets Rsync export to a temp directory.
    """
    return BasCatTrusted(
        logger=fx_logger,
        config=fx_config,
        repo=fx_bas_repo_min_cat_record,
        host=None,
        path=tmp_path / "rsync",
        env="testing",
    )


@pytest.fixture()
def fx_bas_cat_env(
    mocker: MockerFixture,
    fx_logger: logging.Logger,
    fx_config: Config,
    fx_bas_repo_min_cat_record: BasRepository,
    fx_s3_client: S3Client,
    fx_s3_bucket_name: str,
    fx_bas_cat_untrusted: BasCatUntrusted,
    fx_bas_cat_trusted: BasCatTrusted,
) -> BasCatEnv:
    """
    BAS catalogue testing environment instance.

    Mocks checks to return fixed (empty) results.

    Sets S3 export to local mock via mocked config.
    """
    mock_checker = mocker.MagicMock()
    mock_checker.check.return_value = [
        SiteContent(content="", path=Path("-/checks/data.json"), media_type="application/json")
    ]
    mocker.patch("lantern.catalogues.bas.Checker", return_value=mock_checker)

    cat = BasCatEnv(logger=fx_logger, config=fx_config, repo=fx_bas_repo_min_cat_record, s3=fx_s3_client, env="testing")
    cat._bucket = fx_s3_bucket_name
    cat._untrusted = fx_bas_cat_untrusted
    cat._trusted = fx_bas_cat_trusted
    return cat


@pytest.fixture()
def fx_bas_catalogue(
    fx_logger: logging.Logger,
    fx_config: Config,
    fx_bas_repo: BasRepository,
    fx_s3_client: S3Client,
    fx_s3_bucket_name: str,
    fx_bas_cat_env: BasCatEnv,
) -> BasCatalogue:
    """
    BAS catalogue instance.

    Overrides repo constructed by on catalogue init to carry any behaviours applied upstream.

    Mocks remote export locations (to local S3 and temp directory) via config.

    Mocks checks to return fixed results.
    """
    cat = BasCatalogue(logger=fx_logger, config=fx_config, s3=fx_s3_client)
    cat.repo = fx_bas_repo
    cat._envs = dict.fromkeys(get_args(SiteEnvironment), fx_bas_cat_env)
    return cat


@pytest.fixture(scope="session")
def fx_session_tmp_dir() -> Generator[Path]:
    """
    Session-scoped temporary directory.

    Used for session-scoped fixtures that need isolated storage.
    """
    with TemporaryDirectory() as tmp_dir:
        yield Path(tmp_dir)


@pytest.fixture(scope="session")
def fx_static_site(fx_session_tmp_dir: Path) -> TemporaryDirectory:
    """
    Build static site and export to a temp directory.

    Session scoped for performance. This means usual fixtures for logging, stores, etc. can't be used and are duplicated.
    """
    # Reset singletons to prevent pollution from previous tests
    reset_site_singletons()

    # Set cache path to session temp directory to avoid leaking into project
    cache_path = fx_session_tmp_dir / "cache"
    os.environ["LANTERN_STORE_GITLAB_CACHE_PATH"] = str(cache_path)

    site_dir = TemporaryDirectory()
    site_path = Path(site_dir.name)

    logger = logging.getLogger("lantern")
    logger.setLevel(logging.DEBUG)

    config = Config()
    store = FakeRecordsStore(logger=logger)
    meta = ExportMeta.from_config(config=config, env="testing", build_repo_ref="83fake48", trusted=True)
    exporter = LocalExporter(logger=logger, path=site_path)
    site = Site(logger=logger, meta=meta, records=store)

    content = site.generate_content(
        global_outputs=[
            SiteResourcesOutput,
            SiteIndexOutput,
            SitePagesOutput,
            SiteApiOutput,
            SiteHealthOutput,
            RecordsWafOutput,
            ItemsBasWebsiteOutput,
        ],
        individual_outputs=[
            ItemCatalogueOutput,
            ItemAliasesOutput,
            RecordIsoJsonOutput,
            RecordIsoXmlOutput,
            RecordIsoHtmlOutput,
        ],
    )
    exporter.export(content)
    if not Path(site_dir.name).joinpath("favicon.ico").exists():
        msg = "Failed to generate static site"
        raise RuntimeError(msg) from None

    return site_dir


@pytest.fixture(scope="session")
def fx_static_server_port(worker_id: str) -> int:
    """Return a unique HTTP server port for each xdist worker to avoid port conflicts when running tests in parallel."""
    base_port = 8123
    if os.environ.get("CI") or worker_id in ("master", "gw0"):
        return base_port
    # worker_id is "gw0", "gw1", etc. — derive an offset from the numeric part
    worker_num = int(worker_id[2:])
    return base_port + worker_num


@pytest.fixture(scope="session")
def fx_static_server_url(fx_static_server_port: int) -> str:
    """Return the base URL for the static site server used in e2e tests."""
    return f"http://localhost:{fx_static_server_port}"


@pytest.fixture(scope="session")
def fx_exporter_static_server(fx_static_site: TemporaryDirectory, fx_static_server_port: int):
    """Expose static site from a local server."""
    site_dir = fx_static_site.name

    if os.environ.get("CI"):
        # In CI, requests to this local server won't resolve, instead we need to symlink the site_dir to within the
        # build/ directory and then return (don't need to clean up the temp dir given the container is destroyed)
        link = Path(os.environ["STATIC_SITE_PATH"])
        link.unlink(missing_ok=True)
        link.symlink_to(site_dir)
        yield None
    else:
        python_bin = sys.executable
        args = [python_bin, "-m", "http.server", str(fx_static_server_port), "--directory", site_dir]
        process = Popen(args, stdout=PIPE)  # noqa: S603
        retries = 5

        while retries > 0:
            try:
                conn = HTTPConnection(f"localhost:{fx_static_server_port}")
                conn.request("HEAD", "/")
                response = conn.getresponse()
                if response is not None:
                    break
            except ConnectionRefusedError:
                time.sleep(1)
                retries -= 1
        if not retries:
            process.terminate()
            process.wait()
            msg = "Failed to start http server"
            raise RuntimeError(msg) from None
        try:
            yield process
        finally:
            process.terminate()
            process.wait()
            fx_static_site.cleanup()


@pytest.fixture()
def fx_lib_artefact_file(tmp_path: Path) -> ArtefactLocalFile:
    """
    Local file artefact based on known temporary file.

    File has non-minimal content to allow chunked upload testing.
    """
    file = tmp_path / "file.csv"
    with file.open(mode="w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerows(
            [
                ["x", "y"],
                [10, 19],
                [20, 29],
                [30, 39],
                [40, 49],
                [50, 59],
                [60, 69],
                [70, 79],
                [80, 89],
                [90, 99],
            ]
        )
    return ArtefactLocalFile(resource_id="x", artefact_path=file)


@pytest.fixture()
def fx_lib_sharepoint_client(mocker: MockerFixture, fx_logger: logging.Logger) -> SharePointClient:
    """
    MAGIC Resource Distribution service SharePoint client, with fake credentials.

    Mocks getting MS Graph access token.
    """
    client = SharePointClient(
        logger=fx_logger,
        tenant_id="x",
        app_client_id="x",
        app_client_secret="x",  # noqa: S106
        site_id="x",
        library_name="x",
    )
    mocker.patch.object(type(client), "_graph_token", new_callable=PropertyMock, return_value="x")
    mocker.patch.object(type(client), "_drive_id", new_callable=PropertyMock, return_value="x")
    return client


@pytest.fixture()
def fx_lib_artefact_sharepoint() -> ArtefactSharePointFile:
    """Remote, non-existent, SharePoint hosted file."""
    return ArtefactSharePointFile(
        drive_item={
            "id": "123",
            "name": "x",
            "file": {"hashes": {"quickXorHash": "x"}},  # not related to fx_lib_artefact_file
            "size": 206,  # not related to fx_lib_artefact_file
            "webUrl": "x",
            "@microsoft.graph.downloadUrl": "x",
        },
        resource_id="x",
        artefact_id="x",
    )


@pytest.fixture()
def fx_lib_magic_dist_client(mocker: MockerFixture, fx_logger: logging.Logger) -> MagicResourceDistributionClient:
    """
    MAGIC Resource Distribution service SharePoint client, with fake credentials.

    Mocks getting MS Graph access token.
    """
    client = MagicResourceDistributionClient(
        logger=fx_logger,
        tenant_id="x",
        app_client_id="x",
        app_client_secret="x",  # noqa: S106
        site_id="x",
        library_name="x",
    )
    mocker.patch.object(SharePointClient, "_graph_token", new_callable=PropertyMock, return_value="x")
    mocker.patch.object(SharePointClient, "_drive_id", new_callable=PropertyMock, return_value="x")
    return client


@pytest.fixture()
def fx_lib_artefact_magic_metadata(fx_lib_artefact_sharepoint: ArtefactSharePointFile) -> ArtefactMetadata:
    """Artefact metadata for a MAGIC Resource Distribution service SharePoint hosted file."""
    return ArtefactMetadata(
        resource_id=fx_lib_artefact_sharepoint.resource_id,
        artefact_id=fx_lib_artefact_sharepoint.artefact_id,
        artefact_fmt="CSV",
        artefact_sha256="x",
        unrestricted=False,
    )


@pytest.fixture()
def fx_lib_artefact_magic_resource(
    fx_lib_artefact_sharepoint: ArtefactSharePointFile, fx_lib_artefact_magic_metadata: ArtefactMetadata
) -> ArtefactMAGICResourceDistributionFile:
    """Remote, non-existent, MAGIC Resource Distribution service SharePoint hosted file."""
    return ArtefactMAGICResourceDistributionFile(
        drive_item=fx_lib_artefact_sharepoint._drive_item, list_metadata=fx_lib_artefact_magic_metadata
    )


@pytest.fixture()
def fx_lib_arcgis_item_properties() -> ArcGisItemProperties:
    """
    Minimal ArcGIS Item properties instance.

    Contains invalid additional/external metadata.
    """
    return ArcGisItemProperties(title="x", item_type=ArcGisItemType.FEATURE_SERVICE, metadata="x")


@pytest.fixture()
def fx_lib_arcgis_item(fx_lib_arcgis_item_properties: ArcGisItemProperties) -> ArcGisItem:
    """Minimal ArcGIS Item instance."""
    return ArcGisItem(
        id="x",
        owner="x",
        org_id="x",
        url="https://example.com",
        properties=fx_lib_arcgis_item_properties,
        sharing_level=ArcGisSharingLevel.PRIVATE,
    )


@pytest.fixture()
def fx_lib_arcgis_service_artefact(fx_lib_arcgis_item: ArcGisItem) -> ArtefactArcGisService:
    """Service artefact for an ArcGIS Item."""
    format_label_item = ArtefactFormats.get_by_label(ArtefactFormatLabel.ARCGIS_FEATURE_LAYER).label

    return ArtefactArcGisService(resource_id="x", item=fx_lib_arcgis_item, format_label=format_label_item)


@pytest.fixture()
def fx_lib_arcgis_client(mocker: MockerFixture, fx_logger: logging.Logger) -> ArcGisClient:
    """
    ArcGIS client, with fake credentials.

    Mocks getting ArcGIS access token.
    """
    client = ArcGisClient(
        logger=fx_logger,
        app_client_id="x",
        app_client_secret="x",  # noqa: S106
    )
    mocker.patch.object(type(client), "_access_token", new_callable=PropertyMock, return_value="x")

    return client
