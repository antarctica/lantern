from __future__ import annotations

from typing import TYPE_CHECKING

from bas_metadata_library.standards.magic_administration.v1.utils import (
    AdministrationKeys,
)
from bas_metadata_library.standards.magic_administration.v1.utils import (
    get_admin as _get_admin,
)
from bas_metadata_library.standards.magic_administration.v1.utils import (
    set_admin as _set_admin,
)

from lantern.lib.metadata_library.models.record.enums import MagicAccessFrameworkPermission
from lantern.lib.metadata_library.models.record.presets.admin import (
    AIR_UNIT_TEAM,
    BAS_STAFF,
    FOM_TEAM,
    MAGIC_TEAM,
    OPEN_ACCESS,
)

if TYPE_CHECKING:
    from bas_metadata_library.standards.magic_administration.v1 import AdministrationMetadata, Permission

    from lantern.lib.metadata_library.models.record.record import Record


def get_admin(keys: AdministrationKeys, record: Record) -> AdministrationMetadata | None:
    """
    Get administrative metadata for record if available.

    Checks loaded administrative metadata relates to parent discovery metadata record via resource (file) identifier.
    """
    return _get_admin(keys=keys, config=record.dumps(strip_admin=False))


def set_admin(keys: AdministrationKeys, record: Record, admin_meta: AdministrationMetadata) -> None:
    """Set administrative metadata for record."""
    config = record.dumps(strip_admin=False)
    _set_admin(keys=keys, config=config, admin_meta=admin_meta)
    record.identification.supplemental_information = config["identification"]["supplemental_information"]


def permissions_to_framework_presets(permissions: list[Permission]) -> set[MagicAccessFrameworkPermission]:
    """
    Convert access permissions to MAGIC Access Permissions Framework (v1) presets.

    An empty set of permissions returns the `(none)` preset.
    """
    if len(permissions) == 0:
        return {MagicAccessFrameworkPermission.NONE}
    if permissions == [OPEN_ACCESS]:
        return {MagicAccessFrameworkPermission.OPEN_ACCESS}
    if permissions == [BAS_STAFF]:
        return {MagicAccessFrameworkPermission.BAS_STAFF}

    mapping = set()
    if MAGIC_TEAM in permissions:
        mapping.add(MagicAccessFrameworkPermission.MAGIC_TEAM)
    if AIR_UNIT_TEAM in permissions:
        mapping.add(MagicAccessFrameworkPermission.AIR_UNIT_TEAM)
    if FOM_TEAM in permissions:
        mapping.add(MagicAccessFrameworkPermission.FOM_TEAM)

    if mapping:
        return mapping
    return {MagicAccessFrameworkPermission.CUSTOM_GROUPS}


def framework_presets_to_permissions(presets: set[MagicAccessFrameworkPermission]) -> set[Permission]:
    """
    Convert well known presets in the MAGIC Access Permissions Framework (v1) to access permission using presets.

    `(custom-groups)` permissions are silently skipped as they can't be mapped to a preset.

    `(none)`, `'OPEN-ACCESS'` and `'BAS-STAFF'` permissions are treated as exclusive and cannot be combined with other
    permissions. An empty set of presets returns a corresponding empty set of permissions.
    """
    exclusive = {
        MagicAccessFrameworkPermission.OPEN_ACCESS,
        MagicAccessFrameworkPermission.BAS_STAFF,
    }
    mapping = {
        MagicAccessFrameworkPermission.OPEN_ACCESS: OPEN_ACCESS,
        MagicAccessFrameworkPermission.BAS_STAFF: BAS_STAFF,
        MagicAccessFrameworkPermission.MAGIC_TEAM: MAGIC_TEAM,
        MagicAccessFrameworkPermission.AIR_UNIT_TEAM: AIR_UNIT_TEAM,
        MagicAccessFrameworkPermission.FOM_TEAM: FOM_TEAM,
    }

    if len(presets) == 0:
        return set()
    if MagicAccessFrameworkPermission.NONE in presets or (presets & exclusive and len(presets) > 1):
        msg = "(none), 'OPEN-ACCESS' and/or 'BAS-STAFF' permissions cannot be combined with other permissions."
        raise ValueError(msg)

    return {mapping[preset] for preset in presets if preset != MagicAccessFrameworkPermission.CUSTOM_GROUPS}
