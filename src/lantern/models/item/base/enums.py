from enum import Enum


class AccessLevel(Enum):
    """
    Item access levels.

    Extends and aligns with the `lantern.lib.metadata_library.models.record.enums.MagicAccessFrameworkPermission` enum.

    Where:
    - 'NONE' is a fallback value that should not be needed (as items with no access would not be catalogued)
    - 'UNKNOWN' represents undefined access that will be resolved when accessing the item (legacy measure)
    - 'MAGIC_TEAM' represents team members of the Mapping and Geographic Information Centre (MAGIC) as BAS
    - 'AIR_UNIT_TEAM' represents team members of the Air Unit at BAS
    - 'FOM_TEAM' represents Field Operations Managers at BAS
    - 'BAS_STAFF' represents general access by staff employed by UKRI at British Antarctic Survey
    - 'PUBLIC' represents unrestricted public access
    """

    UNKNOWN = "unknown"
    # as per MAGIC Access Permissions Framework
    NONE = "none"
    MAGIC_TEAM = "magic_team"
    AIR_UNIT_TEAM = "air_unit_team"
    FOM_TEAM = "fom_team"
    BAS_STAFF = "bas_staff"
    OPEN_ACCESS = "open_access"


class ResourceTypeLabel(Enum):
    """Partial mapping of the Hierarchy Level code list to friendlier terms."""

    COLLECTION = "COLLECTION"
    DATASET = "DATASET"
    INITIATIVE = "INITIATIVE (PROJECT)"
    PRODUCT = "PRODUCT"
    MAP_PRODUCT = "PRODUCT (MAP)"
    PAPER_MAP_PRODUCT = "PRODUCT (PAPER MAP)"
    WEB_MAP_PRODUCT = "PRODUCT (WEB MAP)"


class ResourceTypeIcon(Enum):
    """Partial mapping of the Hierarchy Level code list against Font Awesome icon classes."""

    COLLECTION = "fa-regular fa-shapes"
    DATASET = "fa-regular fa-cube"
    INITIATIVE = "fa-regular fa-cassette-betamax"
    PRODUCT = "fa-regular fa-file-fragment"
    MAP_PRODUCT = "fa-regular fa-frame"
    PAPER_MAP_PRODUCT = "fa-regular fa-map"
    WEB_MAP_PRODUCT = "fa-regular fa-picture-in-picture"


class Licence(Enum):
    """Supported resource licences."""

    OGL_UK_3_0 = "https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/"
    CC_BY_4_0 = "https://creativecommons.org/licenses/by/4.0/"
    COPERNICUS_SENTINEL_DATA_1 = "https://cds.climate.copernicus.eu/licences/ec-sentinel"
    X_ALL_RIGHTS_RESERVED_1 = "https://metadata-resources.data.bas.ac.uk/licences/all-rights-reserved-v1/"
    X_OPERATIONS_MAPPING_1 = "https://metadata-resources.data.bas.ac.uk/licences/operations-mapping-v1/"
    X_MAGIC_PRODUCTS_1 = "https://metadata-resources.data.bas.ac.uk/licences/magic-products-v1/"
