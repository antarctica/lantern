from __future__ import annotations

from copy import deepcopy
from http import HTTPMethod, HTTPStatus
from json import JSONDecodeError
from pathlib import PurePath
from typing import TYPE_CHECKING
from unittest.mock import PropertyMock

import pytest
from pytest_httpserver import HTTPServer, RequestMatcher
from requests import Response
from requests.exceptions import HTTPError
from werkzeug import Response as ServerResponse

from lantern.lib.magic_distribution.models.artefact import (
    ArtefactLocalFile,
)
from lantern.lib.magic_distribution.sharepoint.client import (
    ArtefactHashMismatchError,
    ArtefactPermissionsNotSupportedError,
    DriveItemNotFoundError,
    DriveNotFoundError,
    DuplicateArtefactError,
    MagicResourceDistributionClient,
    SharePointClient,
    SiteNotFoundError,
)
from lantern.lib.magic_distribution.sharepoint.models.artefact import (
    ArtefactMAGICResourceDistributionFile,
    ArtefactSharePointFile,
)
from lantern.lib.magic_distribution.sharepoint.models.types import ArtefactMetadata, ResourceMetadata

if TYPE_CHECKING:
    import logging
    from pathlib import Path

    from pytest_mock import MockerFixture


class TestSharePointClient:
    """
    Test base SharePoint client.

    Tests for this class largely rely on VCR recordings made for real interactions, adapted to use fake entities.

    To test new methods:
    - configure the test to use real parameters
    - update the `fx_lib_sharepoint_client` fixture to use real credentials and disable mocks
    - record the test (see dev.md#pytest-recording)
    - review the cassette and refactor to use faked values
    - remove the first two exchanges (for getting an access token and drive ID), which are skipped in the mocked fixture
    - restore the fixture and re-run the test to confirm
    """

    def test_init(self, fx_logger: logging.Logger):
        """Can initialise client with required parameters."""
        client = SharePointClient(
            logger=fx_logger,
            tenant_id="x",
            app_client_id="x",
            app_client_secret="x",  # noqa: S106
            site_id="x",
            library_name="x",
        )
        assert isinstance(client, SharePointClient)

    @pytest.mark.vcr
    @pytest.mark.block_network
    def test_graph_token(self, fx_logger: logging.Logger):
        """Can get an MS Graph access token."""
        client = SharePointClient(
            logger=fx_logger,
            tenant_id="x",
            app_client_id="x",
            app_client_secret="x",  # noqa: S106
            site_id="x",
            library_name="x",
        )
        result = client._graph_token
        assert len(result) > 0

    @pytest.mark.cov()
    def test_drive_id(self, mocker: MockerFixture, fx_logger: logging.Logger):
        """Can lookup drive ID for configured library and site."""
        client = SharePointClient(
            logger=fx_logger,
            tenant_id="x",
            app_client_id="x",
            app_client_secret="x",  # noqa: S106
            site_id="x",
            library_name="x",
        )
        mocker.patch.object(type(client), "_graph_token", new_callable=PropertyMock, return_value="x")
        mocker.patch.object(type(client), "_get_drive_id", return_value="x")

        assert client._drive_id == "x"

    @pytest.mark.cov()
    def test_request(self, fx_lib_sharepoint_client: SharePointClient, httpserver: HTTPServer):
        """Can attach bearer token and content-type to a request."""
        _route = "/"
        _status = HTTPStatus.ACCEPTED
        httpserver.expect_request(_route).respond_with_response(ServerResponse(status=_status))

        fx_lib_sharepoint_client._request(method=HTTPMethod.HEAD, url=httpserver.url_for(_route))

        httpserver.assert_request_made(RequestMatcher(_route))
        for request, response in httpserver.iter_matching_requests(RequestMatcher(_route)):
            assert request.headers["Authorization"] == f"Bearer {fx_lib_sharepoint_client._graph_token}"
            assert request.headers["Accept"] == "application/json"
            assert response.status_code == _status

    @pytest.mark.vcr
    @pytest.mark.block_network
    @pytest.mark.parametrize("site_id", ["x", "missing"])
    @pytest.mark.parametrize("library_name", ["ok", "unknown"])
    def test_get_drive_id(self, mocker: MockerFixture, fx_logger: logging.Logger, site_id: str, library_name: str):
        """Can get the MS Graph Drive ID for a SharePoint library within a site if it or the site exists."""
        client = SharePointClient(
            logger=fx_logger,
            tenant_id="x",
            app_client_id="x",
            app_client_secret="x",  # noqa: S106
            site_id=site_id,
            library_name=library_name,
        )
        mocker.patch.object(type(client), "_graph_token", new_callable=PropertyMock, return_value="x")

        if site_id == "missing":
            with pytest.raises(SiteNotFoundError):
                client._get_drive_id(site_id=site_id, library_name=library_name)
            return

        if library_name == "unknown":
            with pytest.raises(DriveNotFoundError):
                client._get_drive_id(site_id=site_id, library_name=library_name)
            return

        drive_id = client._get_drive_id(site_id="x", library_name=library_name)
        assert len(drive_id) > 0

    # noinspection bad-argument-type
    @pytest.mark.vcr
    @pytest.mark.block_network
    @pytest.mark.parametrize("item_id", [None, "x", "unknown"])
    @pytest.mark.parametrize("item_path", [None, PurePath("path/ok"), PurePath("path/unknown")])
    @pytest.mark.parametrize(
        "item_url",
        [
            None,
            "https://x.sharepoint.com/sites/x/Main/x/file.ext",
            "https://x.sharepoint.com/sites/x/Main/x/unknown",
        ],
    )
    def test_get_drive_item(
        self,
        fx_lib_sharepoint_client: SharePointClient,
        item_id: str | None,
        item_path: PurePath | None,
        item_url: str | None,
    ):
        """Can get an MS Graph Drive Item within a given Drive at a given path, if it exists."""
        if sum(value is not None for value in (item_id, item_path, item_url)) > 1:
            with pytest.raises(ValueError, match=r"Only one of Drive Item ID, path or URL allowed, multiple supplied."):
                fx_lib_sharepoint_client._get_drive_item(item_id=item_id, item_path=item_path, item_url=item_url)
            return
        if not item_id and not item_path and not item_url:
            with pytest.raises(ValueError, match=r"Drive Item ID, path or URL required, none supplied."):
                fx_lib_sharepoint_client._get_drive_item(item_path=item_path, item_url=item_url)
            return

        if (
            item_id == "unknown"
            or item_path == PurePath("path/unknown")
            or item_url == "https://x.sharepoint.com/sites/x/Main/x/unknown"
        ):
            with pytest.raises(DriveItemNotFoundError):
                fx_lib_sharepoint_client._get_drive_item(item_id=item_id, item_path=item_path, item_url=item_url)
            return

        drive_id = fx_lib_sharepoint_client._get_drive_item(item_id=item_id, item_path=item_path, item_url=item_url)
        assert len(drive_id) > 0

    @pytest.mark.vcr
    @pytest.mark.block_network
    def test_delete_drive_item(self, fx_lib_sharepoint_client: SharePointClient):
        """Can delete an MS Graph Drive Item within a given Drive at a given path, if it exists."""
        item_id = "x"

        fx_lib_sharepoint_client._delete_drive_item(item_id=item_id)

        # check
        with pytest.raises(DriveItemNotFoundError):
            fx_lib_sharepoint_client._get_drive_item(item_id=item_id)

    @pytest.mark.vcr
    @pytest.mark.block_network
    @pytest.mark.parametrize("with_meta", [False, True])
    def test_get_drive_item_fields(self, fx_lib_sharepoint_client: SharePointClient, with_meta: bool):
        """Can get optional list fields for a Drive Item."""
        metadata = fx_lib_sharepoint_client._get_drive_item_fields(item_id="x")

        assert isinstance(metadata, dict)
        if with_meta:
            assert len(metadata) > 1
        else:
            assert len(metadata) == 1

    @pytest.mark.vcr
    @pytest.mark.block_network
    def test_set_drive_item_fields(self, fx_lib_sharepoint_client: SharePointClient):
        """Can set list fields for a Drive Item."""
        expected = {"x": "x"}
        fx_lib_sharepoint_client._set_drive_item_fields(item_id="x", fields=expected)

        check = fx_lib_sharepoint_client._get_drive_item_fields(item_id="x")
        assert check["x"] == expected["x"]

    @pytest.mark.vcr
    @pytest.mark.block_network
    def test_get_permissions(self, fx_lib_sharepoint_client: SharePointClient):
        """Can get permissions applied to a file from MS Graph for a drive item."""
        permissions = fx_lib_sharepoint_client._get_permissions(item_id="x")
        assert isinstance(permissions, list)

    @pytest.mark.vcr
    @pytest.mark.block_network
    @pytest.mark.parametrize("state", ["none", "existing", "set"])
    def test_set_permissions(self, fx_lib_sharepoint_client: SharePointClient, state: str):
        """Can set permissions to a file using the MS Graph through a drive item."""
        expected = {"y"} if state != "none" else set()
        fx_lib_sharepoint_client._set_permissions(item_id="x", groups=expected)

        if state == "none":
            return
        check = fx_lib_sharepoint_client._get_permissions(item_id="x")
        results = {p["grantedToV2"]["group"]["id"] for p in check if "group" in p.get("grantedToV2", {})}
        assert expected.issubset(results)

    @pytest.mark.vcr
    @pytest.mark.block_network
    @pytest.mark.parametrize("state", ["exists", "missing", "file"])
    def test_get_folder_path_id(self, fx_lib_sharepoint_client: SharePointClient, state: str):
        """Can get the ID of a folder path within a Drive, if it exists and is a folder."""
        if state == "missing":
            with pytest.raises(DriveItemNotFoundError):
                fx_lib_sharepoint_client._get_folder_path_id(path=PurePath("x"))
            return
        if state == "file":
            with pytest.raises(NotADirectoryError):
                fx_lib_sharepoint_client._get_folder_path_id(path=PurePath("x.txt"))
            return

        folder_id = fx_lib_sharepoint_client._get_folder_path_id(path=PurePath("x"))
        assert len(folder_id) > 0

    @pytest.mark.vcr
    @pytest.mark.block_network
    @pytest.mark.parametrize("parent_id", [None, "x"])
    def test_create_folder(self, fx_lib_sharepoint_client: SharePointClient, parent_id: str | None):
        """Can create a folder within a parent."""
        folder_id = fx_lib_sharepoint_client._create_folder(name="X", parent_id=parent_id)
        assert len(folder_id) > 0

    @pytest.mark.vcr
    @pytest.mark.block_network
    @pytest.mark.parametrize("state", ["invalid", "empty", "exists", "new-all", "new-leaf", "new-permissions"])
    def test_ensure_folder_path(self, fx_lib_sharepoint_client: SharePointClient, state: str):
        """Can ensure a folder exists in the Drive, with any required permissions using the MS Graph."""
        access_groups = {"x"} if state == "new-permissions" else None
        expected = "x", "new" in state

        if state == "invalid":
            with pytest.raises(ValueError, match=r"Invalid SharePoint path: '..'"):
                fx_lib_sharepoint_client._ensure_folder_path(path=PurePath(".."))
            return
        if state == "empty":
            with pytest.raises(ValueError, match=r"Empty SharePoint path"):
                fx_lib_sharepoint_client._ensure_folder_path(path=PurePath())
            return

        result = fx_lib_sharepoint_client._ensure_folder_path(path=PurePath("X/Y"), access_groups=access_groups)
        assert result == expected

    @pytest.mark.vcr
    @pytest.mark.block_network
    def test_get_folder_path_items(self, fx_lib_sharepoint_client: SharePointClient):
        """Can get all direct file Drive Items within a Drive Item representing a folder identified by path."""
        results = fx_lib_sharepoint_client._get_folder_path_items(path=PurePath("x/x"))
        assert len(results) > 0
        assert all(isinstance(i, dict) for i in results)

    @pytest.mark.vcr
    @pytest.mark.block_network
    @pytest.mark.parametrize("state", ["small", "large", "broken-large"])
    def test_upload_file_path(
        self,
        mocker: MockerFixture,
        tmp_path: Path,
        fx_lib_sharepoint_client: SharePointClient,
        fx_lib_artefact_file: ArtefactLocalFile,
        state: str,
    ):
        """
        Can upload big and small files as Drive Items.

        Implicitly tests `_upload_file()`, `_upload_small_file()` and `_upload_big_file()` methods.

        Also tests edge case where a chunked large upload fails to upload an empty file.

        Uses a file artefact as a wrapper around a local file.
        """
        file_path = fx_lib_artefact_file._artefact

        if state == "large":
            # to trigger use of upload_big_file()
            mocker.patch.object(SharePointClient, "_max_simple_upload_size", 40)
            # to trigger at least two chunks within upload session
            mocker.patch.object(SharePointClient, "_upload_chunk_size", 40)

        if state == "broken-large":
            file_path.unlink()
            file_path.touch()  # to clear file contents
            # to trigger use of upload_big_file()
            mocker.patch.object(SharePointClient, "_max_simple_upload_size", -1)

            with pytest.raises(RuntimeError):
                _ = fx_lib_sharepoint_client._upload_file_path(file=file_path, path=PurePath("x"))
            return

        result = fx_lib_sharepoint_client._upload_file_path(file=file_path, path=PurePath("x"))
        assert isinstance(result, dict)


class TestMagicResourceDistributionClient:
    """
    Test MAGIC Resource Distribution service SharePoint client.

    Tests for this class largely rely on mocking calls to the base SharePointClient, which handles low level Graph API
    calls via VCR recordings. For maintainability, this approach SHOULD NOT be used in subclasses.
    """

    def test_init(self, fx_logger: logging.Logger):
        """Can initialise client with required parameters."""
        client = MagicResourceDistributionClient(
            logger=fx_logger,
            tenant_id="x",
            app_client_id="x",
            app_client_secret="x",  # noqa: S106
            site_id="x",
            library_name="x",
            proxy_url="x",
        )
        assert isinstance(client, MagicResourceDistributionClient)

    @pytest.mark.parametrize(
        ("entity", "value"),
        [
            (
                "resource",
                {
                    "@odata.context": "https://graph.microsoft.com/v1.0/$metadata#drives(''x'')/items(''x'')/listItem/fields/$entity",
                    "resource_id": "x",
                    "unrestricted": False,
                    "id": "x",
                },
            ),
            (
                "artefact",
                {
                    "@odata.context": "https://graph.microsoft.com/v1.0/$metadata#drives(''x'')/items(''x'')/listItem/fields/$entity",
                    "resource_id": "x",
                    "artefact_id": "x",
                    "artefact_fmt": "CSV",
                    "artefact_sha256": "x",
                    "unrestricted": False,
                    "id": "x",
                },
            ),
        ],
    )
    def test_get_metadata(
        self, mocker: MockerFixture, fx_lib_magic_dist_client: MagicResourceDistributionClient, entity: str, value: dict
    ):
        """Can get artefact/resource metadata for a file or folder."""
        mocker.patch.object(SharePointClient, "_get_drive_item_fields", return_value=value)

        metadata = fx_lib_magic_dist_client._get_metadata(item_id="x")
        assert isinstance(metadata, dict)
        assert "resource_id" in metadata
        if entity == "artefact":
            assert "artefact_id" in metadata
        else:
            assert "artefact_id" not in metadata

    @pytest.mark.cov()
    def test_set_metadata(
        self,
        mocker: MockerFixture,
        fx_lib_artefact_magic_metadata: ArtefactMetadata,
        fx_lib_magic_dist_client: MagicResourceDistributionClient,
    ):
        """
        Can set artefact/resource metadata for a file or folder.

        This is effectively an empty test as unique logic for `_set_metadata()` is for error handling.

        Note: conflict handling (for the 'artefact_id' unique constraint) is tested in `test_upload_artefact` (conflict).
        """
        mocker.patch.object(SharePointClient, "_set_drive_item_fields", return_value=None)

        expected = fx_lib_artefact_magic_metadata
        fx_lib_magic_dist_client._set_metadata(item_id="x", metadata=expected)

    @pytest.mark.cov()
    def test_set_metadata_invalid_error(
        self, mocker: MockerFixture, fx_lib_magic_dist_client: MagicResourceDistributionClient
    ):
        """Cannot detect unique constraint error if error is not JSON encoded."""
        response = Response()
        response.status_code = 400
        response.reason = "Bad Request"
        response._content = b"x"
        error = HTTPError(response=response)
        mocker.patch.object(SharePointClient, "_set_drive_item_fields", side_effect=error)

        with pytest.raises(JSONDecodeError):
            fx_lib_magic_dist_client._set_metadata(item_id="x", metadata={})  # type: ignore[bad-argument-type]

    @pytest.mark.cov()
    def test_set_metadata_other_error(
        self, mocker: MockerFixture, fx_lib_magic_dist_client: MagicResourceDistributionClient
    ):
        """Can pass through non-constraint errors."""
        response = Response()
        response.status_code = 400
        response.reason = "Bad Request"
        response._content = b'{"error":{"code":"invalidRequest","message":"x"}}'
        error = HTTPError(response=response)
        mocker.patch.object(SharePointClient, "_set_drive_item_fields", side_effect=error)

        with pytest.raises(HTTPError):
            fx_lib_magic_dist_client._set_metadata(item_id="x", metadata={})  # type: ignore[bad-argument-type]

    @pytest.mark.cov()
    def test_set_metadata_conflict(
        self, mocker: MockerFixture, fx_lib_magic_dist_client: MagicResourceDistributionClient
    ):
        """Can error where unique constraint is violated for duplicate artefact IDs."""
        response = Response()
        response.status_code = 400
        response.reason = "Bad Request"
        response._content = b'{"error":{"code":"invalidRequest","message":"One or more fields with unique constraints already has the provided value."}}'
        error = HTTPError(response=response)
        mocker.patch.object(SharePointClient, "_set_drive_item_fields", side_effect=error)

        with pytest.raises(DuplicateArtefactError):
            fx_lib_magic_dist_client._set_metadata(item_id="x", metadata={"artefact_id": "x"})  # type: ignore[bad-argument-type]

    @pytest.mark.parametrize("state", ["new", "existing"])
    def test_create_resource_folder(
        self, mocker: MockerFixture, fx_lib_magic_dist_client: MagicResourceDistributionClient, state: str
    ):
        """Can ensure a folder exists with required permissions and metadata."""
        mocker.patch.object(SharePointClient, "_ensure_folder_path", return_value=("x", state == "new"))
        set_metadata = mocker.patch.object(fx_lib_magic_dist_client, "_set_metadata", return_value=None)

        fx_lib_magic_dist_client._create_resource_folder(resource_id="x", access_groups={"y"}, unrestricted=False)
        if state == "new":
            set_metadata.assert_called_once_with(
                item_id="x", metadata=ResourceMetadata(resource_id="x", unrestricted=False)
            )
        else:
            set_metadata.assert_not_called()

    def test_create_mrd_artefact(
        self,
        mocker: MockerFixture,
        fx_lib_artefact_magic_metadata: ArtefactMetadata,
        fx_lib_magic_dist_client: MagicResourceDistributionClient,
    ):
        """Can create a Resource Distribution file artefact from a drive item and fetched related list metadata."""
        mocker.patch.object(fx_lib_magic_dist_client, "_get_metadata", return_value=fx_lib_artefact_magic_metadata)
        drive_item = {
            "id": "123",
            "name": "x",
            "file": {"hashes": {"quickXorHash": "x"}},
            "size": 206,
            "webUrl": "x",
        }

        artefact = fx_lib_magic_dist_client._create_mrd_artefact(drive_item=drive_item)
        assert isinstance(artefact, ArtefactMAGICResourceDistributionFile)

    def test_upload_file_artefact_new(
        self,
        mocker: MockerFixture,
        tmp_path: Path,
        fx_lib_artefact_magic_metadata: ArtefactMetadata,
        fx_lib_magic_dist_client: MagicResourceDistributionClient,
        fx_lib_artefact_file: ArtefactLocalFile,
        fx_lib_artefact_sharepoint: ArtefactSharePointFile,
    ):
        """Can upload a file artefact."""
        _drive_item = deepcopy(fx_lib_artefact_sharepoint._drive_item)
        _drive_item["file"]["hashes"]["quickXorHash"] = fx_lib_artefact_file.quickxor
        mocker.patch.object(SharePointClient, "_get_drive_item", side_effect=DriveItemNotFoundError)
        mocker.patch.object(fx_lib_magic_dist_client, "_get_metadata", return_value=fx_lib_artefact_magic_metadata)
        mocker.patch.object(fx_lib_magic_dist_client, "_set_metadata", return_value=None)
        upload_file = mocker.patch.object(SharePointClient, "_upload_file", return_value=_drive_item)

        result = fx_lib_magic_dist_client._upload_file_artefact(artefact=fx_lib_artefact_file, unrestricted=False)
        assert isinstance(result[0], ArtefactMAGICResourceDistributionFile)
        assert result[1] is True
        upload_file.assert_called_once()

    def test_upload_file_artefact_new_hash_miss(
        self,
        mocker: MockerFixture,
        tmp_path: Path,
        fx_lib_artefact_magic_metadata: ArtefactMetadata,
        fx_lib_magic_dist_client: MagicResourceDistributionClient,
        fx_lib_artefact_file: ArtefactLocalFile,
        fx_lib_artefact_sharepoint: ArtefactSharePointFile,
    ):
        """Cannot upload a file artefact where the uploaded file has a different hash value."""
        _drive_item = deepcopy(fx_lib_artefact_sharepoint._drive_item)
        _drive_item["file"]["hashes"]["quickXorHash"] = "invalid"
        mocker.patch.object(SharePointClient, "_get_drive_item", side_effect=DriveItemNotFoundError)
        mocker.patch.object(fx_lib_magic_dist_client, "_get_metadata", return_value=fx_lib_artefact_magic_metadata)
        mocker.patch.object(fx_lib_magic_dist_client, "_set_metadata", return_value=None)
        upload_file = mocker.patch.object(SharePointClient, "_upload_file", return_value=_drive_item)

        with pytest.raises(ArtefactHashMismatchError):
            fx_lib_magic_dist_client._upload_file_artefact(artefact=fx_lib_artefact_file, unrestricted=False)
        upload_file.assert_called_once()

    def test_upload_file_artefact_existing(
        self,
        mocker: MockerFixture,
        tmp_path: Path,
        fx_lib_artefact_magic_metadata: ArtefactMetadata,
        fx_lib_magic_dist_client: MagicResourceDistributionClient,
        fx_lib_artefact_file: ArtefactLocalFile,
        fx_lib_artefact_sharepoint: ArtefactSharePointFile,
    ):
        """Can skip uploading a file artefact that already exists based on file hash."""
        _drive_item = deepcopy(fx_lib_artefact_sharepoint._drive_item)
        _drive_item["file"]["hashes"]["quickXorHash"] = fx_lib_artefact_file.quickxor
        mocker.patch.object(SharePointClient, "_get_drive_item", return_value=_drive_item)
        mocker.patch.object(fx_lib_magic_dist_client, "_get_metadata", return_value=fx_lib_artefact_magic_metadata)
        mocker.patch.object(fx_lib_magic_dist_client, "_set_metadata", return_value=None)
        upload_file = mocker.patch.object(SharePointClient, "_upload_file", return_value=None)

        result = fx_lib_magic_dist_client._upload_file_artefact(artefact=fx_lib_artefact_file, unrestricted=False)
        assert isinstance(result[0], ArtefactMAGICResourceDistributionFile)
        assert result[1] is False
        upload_file.assert_not_called()

    def test_upload_file_artefact_existing_hash_miss(
        self,
        mocker: MockerFixture,
        tmp_path: Path,
        fx_lib_artefact_magic_metadata: ArtefactMetadata,
        fx_lib_magic_dist_client: MagicResourceDistributionClient,
        fx_lib_artefact_file: ArtefactLocalFile,
        fx_lib_artefact_sharepoint: ArtefactSharePointFile,
    ):
        """Can upload a file artefact that exists by name but has different content (i.e. overwrite)."""
        _drive_item_check = deepcopy(fx_lib_artefact_sharepoint._drive_item)
        _drive_item_check["file"]["hashes"]["quickXorHash"] = "different"
        _drive_item_upload = deepcopy(fx_lib_artefact_sharepoint._drive_item)
        _drive_item_upload["file"]["hashes"]["quickXorHash"] = fx_lib_artefact_file.quickxor

        mocker.patch.object(SharePointClient, "_get_drive_item", return_value=_drive_item_check)
        mocker.patch.object(fx_lib_magic_dist_client, "_get_metadata", return_value=fx_lib_artefact_magic_metadata)
        mocker.patch.object(fx_lib_magic_dist_client, "_set_metadata", return_value=None)
        upload_file = mocker.patch.object(SharePointClient, "_upload_file", return_value=_drive_item_upload)

        result = fx_lib_magic_dist_client._upload_file_artefact(artefact=fx_lib_artefact_file, unrestricted=False)
        assert isinstance(result[0], ArtefactMAGICResourceDistributionFile)
        assert result[1] is True
        upload_file.assert_called_once()

    @pytest.mark.cov()
    def test_upload_file_artefact_conflict(
        self,
        mocker: MockerFixture,
        fx_lib_artefact_file: ArtefactLocalFile,
        fx_lib_artefact_sharepoint: ArtefactSharePointFile,
        fx_lib_magic_dist_client: MagicResourceDistributionClient,
    ):
        """Cannot upload the same file contents under a different name."""
        _drive_item_check = deepcopy(fx_lib_artefact_sharepoint._drive_item)
        _drive_item_check["file"]["hashes"]["quickXorHash"] = "different"
        _drive_item_upload = deepcopy(fx_lib_artefact_sharepoint._drive_item)
        _drive_item_upload["file"]["hashes"]["quickXorHash"] = fx_lib_artefact_file.quickxor

        mocker.patch.object(SharePointClient, "_get_drive_item", return_value=_drive_item_check)
        mocker.patch.object(SharePointClient, "_upload_file", return_value=_drive_item_upload)
        mocker.patch.object(
            fx_lib_magic_dist_client,
            "_set_metadata",
            side_effect=DuplicateArtefactError(artefact_id=fx_lib_artefact_file.artefact_id),
        )
        delete_file = mocker.patch.object(SharePointClient, "_delete_drive_item", return_value=None)

        with pytest.raises(DuplicateArtefactError):
            fx_lib_magic_dist_client._upload_file_artefact(artefact=fx_lib_artefact_file, unrestricted=False)
        delete_file.assert_called_once()

    @pytest.mark.parametrize("groups", [set(), {"x"}])
    @pytest.mark.parametrize("unrestricted", [False, True])
    def test_deposit_artefact(
        self,
        mocker: MockerFixture,
        fx_lib_artefact_file: ArtefactLocalFile,
        fx_lib_artefact_magic_resource: ArtefactMAGICResourceDistributionFile,
        fx_lib_magic_dist_client: MagicResourceDistributionClient,
        groups: set[str],
        unrestricted: bool,
    ):
        """Can deposit a file to SharePoint with correct permissions."""
        _new_upload = True
        mocker.patch.object(fx_lib_magic_dist_client, "_create_resource_folder", return_value=None)
        mocker.patch.object(
            fx_lib_magic_dist_client,
            "_upload_file_artefact",
            return_value=[fx_lib_artefact_magic_resource, _new_upload],
        )
        mocker.patch.object(fx_lib_magic_dist_client, "_set_metadata", return_value=None)

        if not unrestricted and not groups:
            with pytest.raises(ArtefactPermissionsNotSupportedError):
                _ = fx_lib_magic_dist_client.deposit_artefact(
                    artefact=fx_lib_artefact_file, access_groups=groups, unrestricted=unrestricted
                )
            return

        result = fx_lib_magic_dist_client.deposit_artefact(
            artefact=fx_lib_artefact_file, access_groups=groups, unrestricted=unrestricted
        )
        assert isinstance(result[0], ArtefactMAGICResourceDistributionFile)
        assert result[1] == _new_upload

    @pytest.mark.cov()
    def test_lookup_artefact(
        self,
        mocker: MockerFixture,
        fx_lib_artefact_magic_resource: ArtefactMAGICResourceDistributionFile,
        fx_lib_magic_dist_client: MagicResourceDistributionClient,
    ):
        """Can get previously deposited artefact by unproxied access URL."""
        mocker.patch.object(SharePointClient, "_get_drive_item", return_value=None)
        mocker.patch.object(
            fx_lib_magic_dist_client, "_create_mrd_artefact", return_value=fx_lib_artefact_magic_resource
        )

        assert fx_lib_magic_dist_client.lookup_artefact(url="x") == fx_lib_artefact_magic_resource

    @pytest.mark.cov()
    def test_get_resource_artefacts(
        self,
        mocker: MockerFixture,
        fx_lib_magic_dist_client: MagicResourceDistributionClient,
        fx_lib_artefact_magic_resource: ArtefactMAGICResourceDistributionFile,
    ):
        """Can get all artefacts associated with a resource ID."""
        drive_items = [
            {
                "@odata.context": "https://graph.microsoft.com/v1.0/$metadata#drives(''x'')/root/$entity",
                "id": "x",
                "file": {"hashes": {"quickXorHash": "vBt+32zMV3FjA3neqwmyIqtOE58="}},
                "name": "file.csv",
            },
            {
                "@odata.context": "https://graph.microsoft.com/v1.0/$metadata#drives(''x'')/root/$entity",
                "id": "y",
                "file": {"hashes": {"quickXorHash": "..."}},
                "name": "file2.csv",
            },
        ]
        mocker.patch.object(SharePointClient, "_get_folder_path_items", return_value=drive_items)
        mocker.patch.object(
            fx_lib_magic_dist_client, "_create_mrd_artefact", return_value=fx_lib_artefact_magic_resource
        )
        results = fx_lib_magic_dist_client.get_resource_artefacts(resource_id="x")
        assert len(results) > 0
        assert all(isinstance(r, ArtefactMAGICResourceDistributionFile) for r in results)

    @pytest.mark.vcr
    @pytest.mark.block_network
    @pytest.mark.cov()
    def test_download_artefact(
        self,
        mocker: MockerFixture,
        tmp_path: Path,
        fx_lib_magic_dist_client: MagicResourceDistributionClient,
        fx_lib_artefact_magic_resource: ArtefactMAGICResourceDistributionFile,
    ):
        """Can get file for a previously deposited artefact."""
        mocker.patch.object(
            type(fx_lib_artefact_magic_resource),
            "presigned_url",  # type: ignore[unresolved-references]
            new_callable=PropertyMock,
            return_value="https://data.bas.ac.uk/static/txt/heartbeat.txt",
        )
        file_path = tmp_path / "file.txt"

        result = fx_lib_magic_dist_client.download_artefact(artefact=fx_lib_artefact_magic_resource, path=file_path)
        assert isinstance(result, ArtefactLocalFile)
        assert result.data == b"badump, badump"

    @pytest.mark.cov()
    def test_remove_artefact(
        self,
        mocker: MockerFixture,
        fx_lib_magic_dist_client: MagicResourceDistributionClient,
        fx_lib_artefact_magic_resource: ArtefactMAGICResourceDistributionFile,
    ):
        """Can trigger deletion of a previously deposited artefact."""
        delete_file = mocker.patch.object(SharePointClient, "_delete_drive_item", return_value=None)

        fx_lib_magic_dist_client.remove_artefact(artefact=fx_lib_artefact_magic_resource)
        delete_file.assert_called_once()
