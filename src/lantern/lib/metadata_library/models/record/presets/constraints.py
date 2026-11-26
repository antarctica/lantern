from lantern.lib.metadata_library.models.record.elements.common import Constraint
from lantern.lib.metadata_library.models.record.enums import ConstraintRestrictionCode, ConstraintTypeCode

# Permissions

OPEN_ACCESS = Constraint(
    type=ConstraintTypeCode.ACCESS,
    restriction_code=ConstraintRestrictionCode.UNRESTRICTED,
    statement="Open Access (Anonymous)",
)

CLOSED_ACCESS = Constraint(
    type=ConstraintTypeCode.ACCESS,
    restriction_code=ConstraintRestrictionCode.RESTRICTED,
    statement="Closed Access (Restricted)",
)

BAS_STAFF = Constraint(
    type=ConstraintTypeCode.ACCESS,
    restriction_code=ConstraintRestrictionCode.RESTRICTED,
    statement="Closed Access (British Antarctic Survey staff only)",
)

MAGIC_TEAM = Constraint(
    type=ConstraintTypeCode.ACCESS,
    restriction_code=ConstraintRestrictionCode.RESTRICTED,
    statement="Closed Access (British Antarctic Survey, Mapping and Geographic Information Centre (MAGIC) staff only)",
)

AIR_UNIT_TEAM = Constraint(
    type=ConstraintTypeCode.ACCESS,
    restriction_code=ConstraintRestrictionCode.RESTRICTED,
    statement="Closed Access (British Antarctic Survey, Air Unit staff only)",
)

FOM_TEAM = Constraint(
    type=ConstraintTypeCode.ACCESS,
    restriction_code=ConstraintRestrictionCode.RESTRICTED,
    statement="Closed Access (British Antarctic Survey, Field Operations Managers (FOMs) only)",
)

# Licences

OGL_V3 = Constraint(
    type=ConstraintTypeCode.USAGE,
    restriction_code=ConstraintRestrictionCode.LICENSE,
    href="https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/",
    statement="This information is licensed under the Open Government Licence v3.0. To view this licence, visit https://www.nationalarchives.gov.uk/doc/open-government-licence/.",
)

CC_BY_ND_V4 = Constraint(
    type=ConstraintTypeCode.USAGE,
    restriction_code=ConstraintRestrictionCode.LICENSE,
    href="https://creativecommons.org/licenses/by-nd/4.0/",
    statement="This information is licensed under the Creative Commons Attribution-NoDerivatives 4.0 International Licence (CC BY-ND 4.0). To view this licence, visit https://creativecommons.org/licenses/by-nd/4.0/",
)

MAGIC_PRODUCTS_V1 = Constraint(
    type=ConstraintTypeCode.USAGE,
    restriction_code=ConstraintRestrictionCode.LICENSE,
    href="https://metadata-resources.data.bas.ac.uk/licences/magic-products-v1/",
    statement="This information is licensed under the (Local) MAGIC Products v1 licence. To view this licence, visit https://metadata-resources.data.bas.ac.uk/licences/magic-products-v1/.",
)
