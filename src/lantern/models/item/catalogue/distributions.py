from __future__ import annotations

import base64
import re
from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Any
from urllib.parse import parse_qsl, unquote, urlencode, urlparse, urlunparse

from humanize import naturalsize

from lantern.lib.magic_distribution.arcgis.models.artefact import ArtefactArcGisService
from lantern.lib.magic_distribution.formats import ArtefactFormats
from lantern.models.item.base.elements import Link
from lantern.models.item.base.utils import md_as_html_unwrapped
from lantern.models.item.catalogue.enums import DistributionType

if TYPE_CHECKING:
    from lantern.lib.metadata_library.models.record.elements.distribution import Distribution as RecordDistribution


class Distribution(ABC):
    """
    Item Catalogue Distribution.

    Represents a distribution type supported by the BAS Data Catalogue. Types include both file downloads and services.
    Some types are composites, combing multiple Record distributions into a single Item distribution.

    Classes use a `matches()` class method to determine if a Record has the required distribution options.
    """

    def __init__(self, option: RecordDistribution, restricted: bool = False, **kwargs: Any) -> None:
        self._option = option
        self._restricted = restricted
        self._unrestricted_btn_variant = "default"
        self._unrestricted_btn_icon = "fa-regular fa-square"

    @classmethod
    @abstractmethod
    def matches(cls, option: RecordDistribution, other_options: list[RecordDistribution]) -> bool:
        """Whether this class matches the distribution option."""
        ...

    @staticmethod
    def _encode_url(url: str) -> str:
        """
        Encode URL for use as a DOM selector.

        Base64 encodes URL and removes any non-alphanumeric characters.
        """
        return re.sub(r"\W", "", base64.b64encode(url.encode("utf-8")).decode("utf-8"))

    @property
    @abstractmethod
    def format_type(self) -> DistributionType:
        """
        Format type including label.

        No longer shown in item template but retained for future use.
        """
        ...

    @property
    @abstractmethod
    def label(self) -> str:
        """Distinguishing identifier across other distribution options."""
        ...

    @property
    def label_fmt(self) -> str:
        """Label with Markdown formatting encoded as HTML."""
        return md_as_html_unwrapped(self.label, render_blocks=False)

    @property
    @abstractmethod
    def description(self) -> str | None:
        """
        Optional hint or additional context.

        For detailed information, use an action that opens an info box or similar.
        """
        ...

    @property
    def description_fmt(self) -> str | None:
        """Optional description with Markdown formatting, if present, encoded as HTML."""
        return None if self.description is None else md_as_html_unwrapped(self.description)

    @property
    @abstractmethod
    def size(self) -> str:
        """Size if applicable."""
        ...

    @property
    @abstractmethod
    def action(self) -> Link:
        """
        Link to distribution if applicable.

        Where an `access_trigger` is set, the returned `Link.href` should be set to None.
        """
        ...

    @property
    def action_btn_variant(self) -> str:
        """Variant of button to display for action link based on resource access."""
        return self._unrestricted_btn_variant if not self._restricted else "warning"

    @property
    def action_btn_icon(self) -> str:
        """
        Font Awesome icon classes to display in action link or trigger.

        See https://fontawesome.com/v7/search?ip=classic&s=regular for choices (in available version and recommended style).
        """
        return self._unrestricted_btn_icon if not self._restricted else "fa-regular fa-lock-keyhole"

    @property
    @abstractmethod
    def access_target(self) -> str | None:
        """Optional DOM selector of element showing more information on accessing distribution."""
        ...


class ArcGisDistribution(Distribution, ABC):
    """
    Base (abstract) ArcGIS distribution option.

    Represents common properties of ArcGIS distribution types supported by the BAS Data Catalogue.

    Note: This class refers to ArcGIS resources generically as layers but covers other types, such as web maps.
    """

    def __init__(
        self,
        option: RecordDistribution,
        restricted: bool = False,
        **kwargs: Any,
    ) -> None:
        super().__init__(option, restricted, **kwargs)
        self._layer = option
        self._unrestricted_btn_variant = "primary"
        self._unrestricted_btn_icon = "fa-regular fa-layer-plus"

    @property
    def label(self) -> str:
        """
        Generic label based on layer type.

        Allows a custom value to give context (where multiple options of the same type are included in a record for
        example). Evaluates to the conventional default value set by ArcGIS artefacts for consistency.
        """
        value = self._layer.transfer_option.online_resource.title
        if value and value != ArtefactArcGisService.transfer_opt_title:
            return value
        return self.format_type.value

    @property
    def description(self) -> str | None:
        """
        Optional hint or additional context, in addition to info box.

        Allows for a custom value to give context (where multiple options of the same type are included in a record for
        example), as the contents of the information box shown are fixed and type specific.

        Evaluates to None where the conventional default value set by ArcGIS artefacts is used to avoid clutter.
        """
        value = self._layer.transfer_option.online_resource.description
        if not self._layer.format or not self._layer.format.href:
            return value

        format_label = ArtefactFormats.get_by_registration(self._layer.format.href).label
        default = ArtefactArcGisService.transfer_opt_description_item(format_label)
        return None if value == default else value

    @property
    def size(self) -> str:
        """Not applicable for services."""
        return ""

    @property
    def item_link(self) -> Link:
        """Link to portal item."""
        href = self._layer.transfer_option.online_resource.href
        return Link(value=href, href=href, external=True)

    @property
    def action(self) -> Link:
        """Link to distribution without href due to using `access_trigger`."""
        return Link(value="Add to GIS", href=None)

    @property
    def access_target(self) -> str:
        """DOM selector of element showing more information on accessing layer."""
        if not self.item_link.href:
            raise TypeError() from None
        return f"#item-data-info-{self._encode_url(self.item_link.href)}"


class ArcGisServiceLayerDistribution(ArcGisDistribution, ABC):
    """
    Layer and service (abstract) ArcGIS distribution option.

    Represents common logic for ArcGIS services with corresponding layers supported by the BAS Data Catalogue.
    """

    service_media_href = ""

    def __init__(
        self,
        option: RecordDistribution,
        other_options: list[RecordDistribution],
        restricted: bool = False,
        **kwargs: Any,
    ) -> None:
        super().__init__(option, restricted, **kwargs)
        self._service = self._get_service_option(other_options, self.service_media_href)

    @staticmethod
    def _get_service_option(options: list[RecordDistribution], target_href: str) -> RecordDistribution:
        """Get corresponding service option for layer."""
        try:
            return next(option for option in options if option.format is not None and option.format.href == target_href)
        except StopIteration:
            msg = "Required corresponding service option not found in resource distributions."
            raise ValueError(msg) from None

    @staticmethod
    def _matches(target_hrefs: list[str], option: RecordDistribution, other_options: list[RecordDistribution]) -> bool:
        """Whether this class matches the distribution option."""
        if option.format is None or option.format.href is None:
            return False

        item_hrefs = [
            option.format.href
            for option in [option, *other_options]
            if option.format is not None and option.format.href is not None
        ]
        match = all(href in item_hrefs for href in target_hrefs)
        # avoid matching for each target href by only returning True if the first target matches
        return match and option.format.href == target_hrefs[0]

    @property
    def service_endpoint(self) -> str:
        """Link to service endpoint."""
        return self._service.transfer_option.online_resource.href


class FileDistribution(Distribution, ABC):
    """
    Base (abstract) file based distribution option.

    Represents common properties of file based distribution types supported by the BAS Data Catalogue.
    """

    def __init__(self, option: RecordDistribution, restricted: bool = False, **kwargs: Any) -> None:
        super().__init__(option, restricted, **kwargs)
        self._unrestricted_btn_icon = "fa-regular fa-file-arrow-down"

    @property
    def label(self) -> str:
        """Distinguishing identifier from transfer option if available, or generic value based on file type."""
        title = self._option.transfer_option.online_resource.title
        return title or self.format_type.value

    @property
    def description(self) -> str | None:
        """Optional hint or additional context."""
        return self._option.transfer_option.online_resource.description

    @property
    def size(self) -> str:
        """Size if known."""
        size = self._option.transfer_option.size
        if size is None:
            return ""
        if size.unit == "bytes":
            return naturalsize(size.magnitude)
        return f"{size.magnitude} {size.unit}"

    @property
    def action(self) -> Link:
        """
        Link to resource artefact.

        Strips any `sha256` and `quickxor` query parameters in URLs for future internal use.
        """
        url = urlparse(self._option.transfer_option.online_resource.href)
        query = parse_qsl(url.query, keep_blank_values=True)
        query_stripped = [(key, value) for key, value in query if key not in {"sha256", "quickxor"}]
        url_stripped = urlunparse(url._replace(query=urlencode(query_stripped)))
        return Link(value="Download", href=url_stripped)

    @property
    def access_target(self) -> None:
        """Not applicable for files."""
        return None


class ArcGisFeatureLayer(ArcGisServiceLayerDistribution):
    """
    ArcGIS Feature Layer distribution option.

    Consisting of a Feature Service and Feature Layer option.
    """

    service_media_href = "https://metadata-resources.data.bas.ac.uk/media-types/x-service/arcgis+service+feature"

    @classmethod
    def matches(cls, option: RecordDistribution, other_options: list[RecordDistribution]) -> bool:
        """Whether this class matches the distribution option."""
        target_hrefs = [
            "https://metadata-resources.data.bas.ac.uk/media-types/x-service/arcgis+layer+feature",
            cls.service_media_href,
        ]
        return ArcGisServiceLayerDistribution._matches(
            target_hrefs=target_hrefs, option=option, other_options=other_options
        )

    @property
    def format_type(self) -> DistributionType:
        """Format type."""
        return DistributionType.ARCGIS_FEATURE_LAYER


class ArcGisOgcApiFeatures(ArcGisServiceLayerDistribution):
    """
    ArcGIS OGC API Features distribution option.

    Represents an ArcGIS specific implementation of the OGC API Features standard.

    Consisting of an ArcGIS OGC Feature Service and ArcGIS OGC Feature Layer option.
    """

    service_media_href = "https://metadata-resources.data.bas.ac.uk/media-types/x-service/ogc+api+feature"

    @classmethod
    def matches(cls, option: RecordDistribution, other_options: list[RecordDistribution]) -> bool:
        """Whether this class matches the distribution option."""
        target_hrefs = [
            "https://metadata-resources.data.bas.ac.uk/media-types/x-service/arcgis+layer+feature+ogc",
            cls.service_media_href,
        ]
        return ArcGisServiceLayerDistribution._matches(
            target_hrefs=target_hrefs, option=option, other_options=other_options
        )

    @property
    def format_type(self) -> DistributionType:
        """Format type."""
        return DistributionType.ARCGIS_OGC_FEATURE_LAYER


class ArcGisVectorTileLayer(ArcGisServiceLayerDistribution):
    """
    ArcGIS Vector Tile Layer distribution option.

    Consisting of a vector tile service and vector tile layer option.
    """

    service_media_href = "https://metadata-resources.data.bas.ac.uk/media-types/x-service/arcgis+service+tile+vector"

    @classmethod
    def matches(cls, option: RecordDistribution, other_options: list[RecordDistribution]) -> bool:
        """Whether this class matches the distribution option."""
        target_hrefs = [
            "https://metadata-resources.data.bas.ac.uk/media-types/x-service/arcgis+layer+tile+vector",
            cls.service_media_href,
        ]
        return ArcGisServiceLayerDistribution._matches(
            target_hrefs=target_hrefs, option=option, other_options=other_options
        )

    @property
    def format_type(self) -> DistributionType:
        """Format type."""
        return DistributionType.ARCGIS_VECTOR_TILE_LAYER


class ArcGisRasterTileLayer(ArcGisServiceLayerDistribution):
    """
    ArcGIS Raster Tile Layer distribution option.

    Consisting of a (raster) tile service and (raster) tile layer option.
    """

    service_media_href = "https://metadata-resources.data.bas.ac.uk/media-types/x-service/arcgis+service+tile+raster"

    @classmethod
    def matches(cls, option: RecordDistribution, other_options: list[RecordDistribution]) -> bool:
        """Whether this class matches the distribution option."""
        target_hrefs = [
            "https://metadata-resources.data.bas.ac.uk/media-types/x-service/arcgis+layer+tile+raster",
            cls.service_media_href,
        ]
        return ArcGisServiceLayerDistribution._matches(
            target_hrefs=target_hrefs, option=option, other_options=other_options
        )

    @property
    def format_type(self) -> DistributionType:
        """Format type."""
        return DistributionType.ARCGIS_RASTER_TILE_LAYER


class ArcGisWebScene(ArcGisDistribution):
    """
    ArcGIS Web Scene distribution option.

    Does not include a service so cannot use ArcGIS base class.
    """

    def __init__(self, option: RecordDistribution, restricted: bool = False, **kwargs: Any) -> None:
        super().__init__(option, restricted, **kwargs)
        self._unrestricted_btn_variant = "primary"
        self._unrestricted_btn_icon = "fa-regular fa-mountains"

    @classmethod
    def matches(cls, option: RecordDistribution, other_options: list[RecordDistribution]) -> bool:
        """Whether this class matches the distribution option."""
        return (
            option.format is not None
            and option.format.href == "https://metadata-resources.data.bas.ac.uk/media-types/x-service/arcgis+web+scene"
        )

    @property
    def format_type(self) -> DistributionType:
        """Format type."""
        return DistributionType.ARCGIS_WEB_SCENE

    @property
    def action(self) -> Link:
        """Link to distribution without href due to using `access_trigger`."""
        return Link(value="Open in GIS", href=None)


class ArcGisWebMap(ArcGisDistribution):
    """
    ArcGIS Web Map distribution option.

    Does not include a service so cannot use ArcGIS base class.
    """

    def __init__(self, option: RecordDistribution, restricted: bool = False, **kwargs: Any) -> None:
        super().__init__(option, restricted, **kwargs)
        self._unrestricted_btn_variant = "primary"
        self._unrestricted_btn_icon = "fa-regular fa-picture-in-picture"

    @classmethod
    def matches(cls, option: RecordDistribution, other_options: list[RecordDistribution]) -> bool:
        """Whether this class matches the distribution option."""
        return (
            option.format is not None
            and option.format.href == "https://metadata-resources.data.bas.ac.uk/media-types/x-service/arcgis+web+map"
        )

    @property
    def format_type(self) -> DistributionType:
        """Format type."""
        return DistributionType.ARCGIS_WEB_MAP

    @property
    def action(self) -> Link:
        """Link to distribution without href due to using `access_trigger`."""
        return Link(value="Open in GIS", href=None)


class BasPublishedMap(Distribution):
    """
    BAS published map distribution option.

    Provides information to users on how to purchase BAS maps.
    """

    def __init__(self, option: RecordDistribution, restricted: bool = False, **kwargs: Any) -> None:
        super().__init__(option, restricted, **kwargs)
        self._unrestricted_btn_icon = "fa-regular fa-basket-shopping"

    @classmethod
    def matches(cls, option: RecordDistribution, other_options: list[RecordDistribution]) -> bool:
        """Whether this class matches the distribution option."""
        return option.transfer_option.online_resource.href == "https://data.bas.ac.uk/guides/map-purchasing/"

    @property
    def format_type(self) -> DistributionType:
        """Format type."""
        return DistributionType.X_BAS_PAPER_MAP

    @property
    def label(self) -> str:
        """Fixed value."""
        return self.format_type.value

    @property
    def description(self) -> None:
        """Not applicable as info box provides additional context."""
        return None

    @property
    def size(self) -> str:
        """Not applicable."""
        return ""

    @property
    def action(self) -> Link:
        """Link to distribution without href due to using `access_trigger`."""
        return Link(value="Purchase", href=None)

    @property
    def access_target(self) -> str | None:
        """DOM selector of element showing more information on purchasing item."""
        return "#item-data-info-map-purchase"


class BasSan(Distribution):
    """
    BAS SAN distribution option.

    Provides information to users on how to access data from the SAN.
    """

    _sigil = "sftp://san.nerc-bas.ac.uk/"

    def __init__(self, option: RecordDistribution, restricted: bool = False, **kwargs: Any) -> None:
        super().__init__(option, restricted, **kwargs)
        self._unrestricted_btn_icon = "fa-regular fa-server"

    @classmethod
    def matches(cls, option: RecordDistribution, other_options: list[RecordDistribution]) -> bool:
        """Whether this class matches the distribution option."""
        return option.transfer_option.online_resource.href.startswith(BasSan._sigil)

    @property
    def format_type(self) -> DistributionType:
        """Fixed (fake) Format type."""
        return DistributionType.X_BAS_SAN

    @property
    def label(self) -> str:
        """Distinguishing identifier from transfer option if available, or generic value based on file type."""
        title = self._option.transfer_option.online_resource.title
        return title or "BAS SAN"

    @property
    def description(self) -> None:
        """Not applicable as info box provides additional context."""
        return None

    @property
    def size(self) -> str:
        """Not applicable."""
        return ""

    @property
    def posix_path(self) -> str:
        """SAN path formatted for use on Linux machines where SAN volumes are mounted under `/data`."""
        return urlparse(unquote(self._option.transfer_option.online_resource.href)).path

    @property
    def unc_path(self) -> str:
        """SAN path formatted as a UNC path for use on Windows machines where SAN volumes can be accessed via Samba."""
        samba_endpoint = r"\\samba.nerc-bas.ac.uk\data"
        raw = self.posix_path.replace("/data", "")
        return samba_endpoint + raw.replace("/", "\\")

    @property
    def action(self) -> Link:
        """Link to distribution without href due to using `access_trigger`."""
        return Link(value="Access Data", href=None)

    @property
    def access_target(self) -> str | None:
        """DOM selector of element showing more information on accessing item."""
        return "#item-data-info-san-access"


class Csv(FileDistribution):
    """CSV distribution option."""

    @classmethod
    def matches(cls, option: RecordDistribution, other_options: list[RecordDistribution]) -> bool:
        """Whether this class matches the distribution option."""
        return (
            option.format is not None and option.format.href == "https://www.iana.org/assignments/media-types/text/csv"
        )

    @property
    def format_type(self) -> DistributionType:
        """Format type."""
        return DistributionType.CSV


class Fpl(FileDistribution):
    """FPL distribution option."""

    @classmethod
    def matches(cls, option: RecordDistribution, other_options: list[RecordDistribution]) -> bool:
        """Whether this class matches the distribution option."""
        return (
            option.format is not None
            and option.format.href == "https://metadata-resources.data.bas.ac.uk/media-types/application/fpl+xml"
        )

    @property
    def format_type(self) -> DistributionType:
        """Format type."""
        return DistributionType.FPL


class Gpx(FileDistribution):
    """GPX distribution option."""

    @classmethod
    def matches(cls, option: RecordDistribution, other_options: list[RecordDistribution]) -> bool:
        """Whether this class matches the distribution option."""
        return (
            option.format is not None
            and option.format.href == "https://metadata-resources.data.bas.ac.uk/media-types/application/gpx+xml"
        )

    @property
    def format_type(self) -> DistributionType:
        """Format type."""
        return DistributionType.GPX


class Jpeg(FileDistribution):
    """JPEG distribution option."""

    @classmethod
    def matches(cls, option: RecordDistribution, other_options: list[RecordDistribution]) -> bool:
        """Whether this class matches the distribution option."""
        return (
            option.format is not None
            and option.format.href == "https://www.iana.org/assignments/media-types/image/jpeg"
        )

    @property
    def format_type(self) -> DistributionType:
        """Format type."""
        return DistributionType.JPEG


class GeoJson(FileDistribution):
    """
    GeoJSON distribution option.

    Note: Non-geo JSON files are not supported.
    """

    @classmethod
    def matches(cls, option: RecordDistribution, other_options: list[RecordDistribution]) -> bool:
        """Whether this class matches the distribution option."""
        return (
            option.format is not None
            and option.format.href == "https://www.iana.org/assignments/media-types/application/geo+json"
        )

    @property
    def format_type(self) -> DistributionType:
        """Format type."""
        return DistributionType.JSON_GEO


class GeoPackage(FileDistribution):
    """
    GeoPackage distribution option.

    With support for optional zip compression.
    """

    def __init__(self, option: RecordDistribution, restricted: bool, **kwargs: Any) -> None:
        super().__init__(option, restricted, **kwargs)
        self._compressed = self._is_compressed(option)

    @classmethod
    def matches(cls, option: RecordDistribution, other_options: list[RecordDistribution]) -> bool:
        """Whether this class matches the distribution option."""
        target_hrefs = [
            "https://www.iana.org/assignments/media-types/application/geopackage+sqlite3",
            "https://metadata-resources.data.bas.ac.uk/media-types/application/geopackage+sqlite3+zip",
        ]
        return option.format is not None and option.format.href in target_hrefs

    @staticmethod
    def _is_compressed(option: RecordDistribution) -> bool:
        """Check if GeoPackage is compressed based on self-reported format."""
        target_href = "https://metadata-resources.data.bas.ac.uk/media-types/application/geopackage+sqlite3+zip"
        if not option.format:
            raise TypeError() from None
        return option.format.href == target_href

    @property
    def format_type(self) -> DistributionType:
        """Format type."""
        if self._compressed:
            return DistributionType.GEOPACKAGE_ZIP
        return DistributionType.GEOPACKAGE


class MapboxVectorTiles(FileDistribution):
    """Mapbox Vector Tiles distribution option."""

    @classmethod
    def matches(cls, option: RecordDistribution, other_options: list[RecordDistribution]) -> bool:
        """Whether this class matches the distribution option."""
        return (
            option.format is not None
            and option.format.href == "https://www.iana.org/assignments/media-types/application/vnd.mapbox-vector-tile"
        )

    @property
    def format_type(self) -> DistributionType:
        """Format type."""
        return DistributionType.MAPBOX_VECTOR_TILE


class Pdf(FileDistribution):
    """
    PDF distribution option.

    Specifically for non-georeferenced PDFs. Georeferenced PDFs are represented separately.
    """

    def __init__(self, option: RecordDistribution, restricted: bool, **kwargs: Any) -> None:
        super().__init__(option, restricted, **kwargs)

    @classmethod
    def matches(cls, option: RecordDistribution, other_options: list[RecordDistribution]) -> bool:
        """Whether this class matches the distribution option."""
        target_hrefs = ["https://www.iana.org/assignments/media-types/application/pdf"]
        return option.format is not None and option.format.href in target_hrefs

    @property
    def format_type(self) -> DistributionType:
        """Format type."""
        return DistributionType.PDF


class GeoPdf(FileDistribution):
    """Geo-referenced PDF distribution option."""

    def __init__(self, option: RecordDistribution, restricted: bool, **kwargs: Any) -> None:
        super().__init__(option, restricted, **kwargs)

    @classmethod
    def matches(cls, option: RecordDistribution, other_options: list[RecordDistribution]) -> bool:
        """Whether this class matches the distribution option."""
        target_hrefs = [
            "https://metadata-resources.data.bas.ac.uk/media-types/application/pdf+geo",  # deprecated
            "https://metadata-resources.data.bas.ac.uk/media-types/application/geo+pdf",
        ]
        return option.format is not None and option.format.href in target_hrefs

    @property
    def format_type(self) -> DistributionType:
        """Format type."""
        return DistributionType.PDF_GEO


class Png(FileDistribution):
    """PNG distribution option."""

    @classmethod
    def matches(cls, option: RecordDistribution, other_options: list[RecordDistribution]) -> bool:
        """Whether this class matches the distribution option."""
        return (
            option.format is not None and option.format.href == "https://www.iana.org/assignments/media-types/image/png"
        )

    @property
    def format_type(self) -> DistributionType:
        """Format type."""
        return DistributionType.PNG


class Shapefile(FileDistribution):
    """
    Shapefile distribution option.

    Supports zip compressed shapefiles only.
    """

    @classmethod
    def matches(cls, option: RecordDistribution, other_options: list[RecordDistribution]) -> bool:
        """Whether this class matches the distribution option."""
        return (
            option.format is not None
            and option.format.href == "https://metadata-resources.data.bas.ac.uk/media-types/application/vnd.shp+zip"
        )

    @property
    def format_type(self) -> DistributionType:
        """Format type."""
        return DistributionType.SHAPEFILE_ZIP


class GeoTiff(FileDistribution):
    """
    GeoTIFF distribution option.

    Note: Non-geo TIFF files are not supported.
    """

    @classmethod
    def matches(cls, option: RecordDistribution, other_options: list[RecordDistribution]) -> bool:
        """Whether this class matches the distribution option."""
        return (
            option.format is not None
            and option.format.href == "https://metadata-resources.data.bas.ac.uk/media-types/image/geo+tiff"
        )

    @property
    def format_type(self) -> DistributionType:
        """Format type."""
        return DistributionType.TIFF_GEO
