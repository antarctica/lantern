from __future__ import annotations

from lantern.lib.magic_distribution.formats import ArtefactFormat, ArtefactFormats
from lantern.lib.magic_distribution.models.artefact import ArtefactFile
from lantern.lib.metadata_library.models.record.elements.common import Contact, OnlineResource
from lantern.lib.metadata_library.models.record.elements.distribution import Distribution, Size, TransferOption
from lantern.lib.metadata_library.models.record.enums import OnlineResourceFunctionCode
from lantern.lib.metadata_library.models.record.presets.contacts import PDC_DISTRIBUTOR


class ArtefactRamaddaFile(ArtefactFile):
    """
    File artefact for a remote file stored in a Ramadda repository.

    Intended for file artefacts deposited in the UK PDC Ramadda repository as server side files type entries.

    Uses metadata recorded about a file controlled by Ramadda to state its format, size, name, etc. Does not support
    reading file content.

    Provides an access URL to download files directly, and a distribution option for use within metadata records.

    Artefact ID
    -----------

    File entries are assumed to be 'synthetic' (rather than 'native') and have a Ramadda issued synth ID value used as
    an artefact ID.

    Artefact format
    ---------------

    As determining the artefact format accurately requires access to file contents (e.g. for geo-PDFs), and Ramadda
    does not record an `ArtefactFormatLabel` or other variant with equivalent precision, formats can only be checked
    non-strictly and therefore somewhat ambitiously.
    """

    def __init__(self, resource_id: str, entry_metadata: dict) -> None:
        self._entry_meta = entry_metadata
        self._synth_id = self._entry_meta["id"]
        super().__init__(resource_id=resource_id)

    def __repr__(self) -> str:
        """Class representation."""
        return f"<ArtefactRamaddaFile: {self.artefact_id} (synthId: {self._synth_id}), {self.format.name}, {self.size_bytes} bytes>"

    @property
    def _artefact_hash(self) -> str:
        """
        Value to use for constructing the artefact ID.

        Based on external ID issued by Ramadda rather a hash of the file content as this isn't available.

        Assumed to be stable and unique for a file but known not be based on the file itself (see artefact ID note).
        """
        return self._synth_id

    @property
    def format(self) -> ArtefactFormat:
        """
        Artefact format if supported, based on file extension only.

        Will be ambiguous for formats that cannot be determined without access to file content (e.g. GeoPDFs).
        """
        return ArtefactFormats.get_file_format(file=None, name=self._entry_meta["filename"], strict=False)

    def validate_format(self) -> None:
        """Check file is a supported type, based on file extension only."""
        _ = self.format  # will trigger ArtefactFormatUnknownError if not supported

    @property
    def name(self) -> str:
        """Artefact name."""
        return self._entry_meta["filename"]

    @property
    def data(self) -> bytes:
        """Artefact content as bytes."""
        raise NotImplementedError() from None

    @property
    def size_bytes(self) -> int:
        """Artefact size in bytes."""
        return self._entry_meta["filesize"]

    @property
    def quickxor(self) -> str:  # ty: ignore[incompatible-property-override]
        """Checksums are not available through Ramadda API."""
        raise NotImplementedError() from None

    @property
    def sha256(self) -> str:  # ty: ignore[incompatible-property-override]
        """Checksums are not available through Ramadda API."""
        raise NotImplementedError() from None

    @property
    def url(self) -> str:
        """Direct access URL."""
        return str(self._entry_meta["services"][0]["url"]).replace("/show", "/get")

    @property
    def distributor(self) -> Contact:
        """
        Artefact ISO distributor.

        Static value based on service type.
        """
        return PDC_DISTRIBUTOR

    @property
    def distribution_transfer_opt(self) -> TransferOption:
        """Generate artefact ISO transfer option with optional transfer option title/description."""
        return TransferOption(
            size=Size(unit="bytes", magnitude=self.size_bytes),
            online_resource=OnlineResource(
                href=self.url,
                title=self.format.name,
                description=self.format.description,
                function=OnlineResourceFunctionCode.DOWNLOAD,
            ),
        )

    @property
    def distribution_option(self) -> Distribution:
        """Artefact ISO transfer option for item."""
        return Distribution(
            format=self.distribution_format,
            distributor=self.distributor,
            transfer_option=self.distribution_transfer_opt,
        )
