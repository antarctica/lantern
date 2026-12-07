from __future__ import annotations

import pytest

from lantern.lib.magic_distribution.formats import ArtefactFormatLabel, ArtefactFormats, ArtefactFormatUnknownError
from lantern.lib.magic_distribution.ramadda.models.artefact import ArtefactRamaddaFile
from lantern.lib.metadata_library.models.record.elements.common import Contact
from lantern.lib.metadata_library.models.record.elements.distribution import Distribution, TransferOption
from lantern.lib.metadata_library.models.record.enums import OnlineResourceFunctionCode


class TestArtefactRamaddaFile:
    """Test remote Ramadda hosted file Artefact class."""

    def test_init(self):
        """Can create a Ramadda hosted file artefact."""
        expected_str = "x"
        expected_name = "x.csv"
        expected_size = 206
        expected_fmt = ArtefactFormats.get_by_label(ArtefactFormatLabel.CSV)
        expected_url = "https://example.com/entry/get?entryid=x"
        expected_artefact_id = "87acf077-d25f-5307-afb9-05488629e285"  # based on URL

        artefact = ArtefactRamaddaFile(
            resource_id=expected_str,
            entry_metadata={
                "id": expected_str,
                "filename": expected_name,
                "filesize": expected_size,
                "services": [{"url": "https://example.com/entry/show?entryid=x"}],
            },
        )

        assert (
            repr(artefact)
            == f"<ArtefactRamaddaFile: {expected_artefact_id} (synthId: {expected_str}), {expected_fmt.label.name}, {expected_size} bytes>"
        )
        assert artefact.resource_id == expected_str
        assert artefact.artefact_id == expected_artefact_id
        assert artefact.name == expected_name
        assert artefact.format == expected_fmt
        assert artefact.size_bytes == expected_size
        assert artefact.url == expected_url
        assert artefact.validate_format() is None

        # getting data isn't supported
        with pytest.raises(NotImplementedError):
            _ = artefact.data
        # getting checksums isn't supported
        with pytest.raises(NotImplementedError):
            _ = artefact.sha256
        with pytest.raises(NotImplementedError):
            _ = artefact.quickxor

    @pytest.mark.parametrize("filename", ["x.INVALID", "", None])
    def test_unsupported(self, filename: str | None):
        """Cannot create a valid Ramadda hosted file artefact for an unsupported or missing format."""
        artefact = ArtefactRamaddaFile(
            resource_id="x",
            entry_metadata={
                "id": "x",
                "filename": "x",
                "filesize": 0,
                "services": [{"url": "https://example.com/entry/show?entryid=x"}],
            },
        )

        with pytest.raises(ArtefactFormatUnknownError):
            artefact.validate_format()
        with pytest.raises(ArtefactFormatUnknownError):
            _ = artefact.format

    def test_distribution(self):
        """Can get ISO distribution and component elements based on artefact for item and service if applicable."""
        _format = ArtefactFormats.get_by_label(ArtefactFormatLabel.CSV)
        artefact = ArtefactRamaddaFile(
            resource_id="x",
            entry_metadata={
                "id": "x",
                "filename": "x.csv",
                "filesize": 206,
                "services": [{"url": "https://example.com/entry/show?entryid=x"}],
            },
        )

        assert isinstance(artefact.distribution_option, Distribution)
        assert isinstance(artefact.distributor, Contact)
        # distribution_format is part of ArtefactBase
        assert isinstance(artefact.distribution_transfer_opt, TransferOption)

        _online_resource = artefact.distribution_transfer_opt.online_resource
        assert _online_resource.title == _format.label.name
        assert _online_resource.description == _format.description
        assert _online_resource.href == artefact.url
        assert _online_resource.function == OnlineResourceFunctionCode.DOWNLOAD
