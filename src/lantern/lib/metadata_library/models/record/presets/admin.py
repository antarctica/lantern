from bas_metadata_library.standards.magic_administration.v1 import Permission

OPEN_ACCESS = Permission(
    directory="*",
    group="*",
    comment="For public release.",
)

BAS_STAFF = Permission(
    directory="~nerc",
    group="~bas-staff",
    comment="Restricted to staff employed at the British Antarctic Survey.",
)

MAGIC_TEAM = Permission(
    directory="~nerc",
    group="~magic-team",
    comment="Restricted to British Antarctic Survey (BAS), Mapping and Geographic Information Centre (MAGIC) team members.",
)

AIR_UNIT_TEAM = Permission(
    directory="~nerc",
    group="~air-unit-team",
    comment="Restricted to British Antarctic Survey (BAS), Air Unit team members.",
)

FOM_TEAM = Permission(
    directory="~nerc",
    group="~fom-team",
    comment="Restricted to British Antarctic Survey (BAS), Field Operations Managers (FOMs).",
)
