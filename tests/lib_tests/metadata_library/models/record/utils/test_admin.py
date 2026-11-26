from __future__ import annotations

import json
import re
from typing import TYPE_CHECKING

import pytest
from bas_metadata_library.standards.magic_administration.v1 import Permission
from bas_metadata_library.standards.magic_administration.v1.utils import (
    AdministrationKeys,
    AdministrationMetadataSubjectMismatchError,
    AdministrationWrapper,
)

from lantern.lib.metadata_library.models.record.enums import MagicAccessFrameworkPermission
from lantern.lib.metadata_library.models.record.presets.admin import (
    AIR_UNIT_TEAM,
    BAS_STAFF,
    FOM_TEAM,
    MAGIC_TEAM,
    OPEN_ACCESS,
)
from lantern.lib.metadata_library.models.record.utils.admin import (
    framework_presets_to_permissions,
    get_admin,
    permissions_to_framework_presets,
    set_admin,
)

if TYPE_CHECKING:
    from bas_metadata_library.standards.magic_administration.v1 import AdministrationMetadata

    from lantern.lib.metadata_library.models.record.record import Record


class TestAdministrationGetSet:
    """Tests for get/set Administration metadata wrappers."""

    @pytest.mark.parametrize("value", [False, True])
    def test_get(
        self,
        fx_admin_meta_keys: AdministrationKeys,
        fx_admin_meta_element: AdministrationMetadata,
        fx_admin_wrapper: AdministrationWrapper,
        fx_lib_record_model_min_iso: Record,
        value: bool,
    ):
        """Can get administration metadata from a record if present."""
        expected = None
        if value:
            fx_lib_record_model_min_iso.file_identifier = "x"
            fx_admin_meta_element.id = fx_lib_record_model_min_iso.file_identifier
            fx_lib_record_model_min_iso.identification.supplemental_information = json.dumps(
                {"admin_metadata": fx_admin_wrapper.encode(fx_admin_meta_element)}
            )
            expected = fx_admin_meta_element

        result = get_admin(keys=fx_admin_meta_keys, record=fx_lib_record_model_min_iso)
        assert result == expected

    def test_get_mismatched_subject(
        self,
        fx_admin_meta_keys: AdministrationKeys,
        fx_admin_meta_element: AdministrationMetadata,
        fx_admin_wrapper: AdministrationWrapper,
        fx_lib_record_model_min_iso: Record,
    ):
        """Cannot get administration metadata that doesn't relate to the record that contains it."""
        fx_lib_record_model_min_iso.file_identifier = "x"
        fx_admin_meta_element.id = "y"
        fx_lib_record_model_min_iso.identification.supplemental_information = json.dumps(
            {"admin_metadata": fx_admin_wrapper.encode(fx_admin_meta_element)}
        )

        with pytest.raises(AdministrationMetadataSubjectMismatchError):
            get_admin(keys=fx_admin_meta_keys, record=fx_lib_record_model_min_iso)

    def test_set(
        self,
        fx_admin_meta_keys: AdministrationKeys,
        fx_admin_meta_element: AdministrationMetadata,
        fx_admin_wrapper: AdministrationWrapper,
        fx_lib_record_model_min_iso: Record,
    ):
        """Can set administration metadata in a record."""
        fx_lib_record_model_min_iso.file_identifier = "x"
        fx_admin_meta_element.id = fx_lib_record_model_min_iso.file_identifier

        set_admin(keys=fx_admin_meta_keys, record=fx_lib_record_model_min_iso, admin_meta=fx_admin_meta_element)
        result = json.loads(fx_lib_record_model_min_iso.identification.supplemental_information)
        # Can't directly compare tokens as they contain unique headers so check decoded contents.
        assert fx_admin_wrapper.decode(result["admin_metadata"]) == fx_admin_meta_element

    def test_set_mismatched_subject(
        self,
        fx_admin_meta_keys: AdministrationKeys,
        fx_admin_meta_element: AdministrationMetadata,
        fx_admin_wrapper: AdministrationWrapper,
        fx_lib_record_model_min_iso: Record,
    ):
        """Cannot set administration metadata that doesn't relate to the record that contains it."""
        fx_lib_record_model_min_iso.file_identifier = "x"
        fx_admin_meta_element.id = "y"

        with pytest.raises(AdministrationMetadataSubjectMismatchError):
            set_admin(keys=fx_admin_meta_keys, record=fx_lib_record_model_min_iso, admin_meta=fx_admin_meta_element)


class TestPermissionsPresetsConversion:
    """Tests for converting between access permissions and MAGIC access framework presets."""

    @pytest.mark.parametrize(
        ("permissions", "expected"),
        [
            # no permissions
            ([], {MagicAccessFrameworkPermission.NONE}),
            # exclusive permissions
            ([Permission(directory="*", group="*")], {MagicAccessFrameworkPermission.OPEN_ACCESS}),
            ([Permission(directory="~nerc", group="~bas-staff")], {MagicAccessFrameworkPermission.BAS_STAFF}),
            # multiple exclusive permissions
            (
                [Permission(directory="*", group="*"), Permission(directory="~nerc", group="~bas-staff")],
                {MagicAccessFrameworkPermission.CUSTOM_GROUPS},
            ),
            # non-exclusive permissions
            ([Permission(directory="~nerc", group="~magic-team")], {MagicAccessFrameworkPermission.MAGIC_TEAM}),
            ([Permission(directory="~nerc", group="~air-unit-team")], {MagicAccessFrameworkPermission.AIR_UNIT_TEAM}),
            ([Permission(directory="~nerc", group="~fom-team")], {MagicAccessFrameworkPermission.FOM_TEAM}),
            # multiple permissions
            (
                [
                    Permission(directory="~nerc", group="~air-unit-team"),
                    Permission(directory="~nerc", group="~fom-team"),
                ],
                {MagicAccessFrameworkPermission.AIR_UNIT_TEAM, MagicAccessFrameworkPermission.FOM_TEAM},
            ),
            # de-duplicated permissions
            (
                [
                    Permission(directory="~nerc", group="~magic-team"),
                    Permission(directory="~nerc", group="~magic-team"),
                ],
                {MagicAccessFrameworkPermission.MAGIC_TEAM},
            ),
            # unknown permissions
            (
                [Permission(directory="x", group="x"), Permission(directory="y", group="y")],
                {MagicAccessFrameworkPermission.CUSTOM_GROUPS},
            ),
        ],
    )
    def test_permissions_to_framework_presets(
        self,
        permissions: list[Permission],
        expected: set[MagicAccessFrameworkPermission],
    ):
        """Can convert supported access permissions to a MAGIC Access Permissions Framework supported permission."""
        assert permissions_to_framework_presets(permissions) == expected

    @pytest.mark.parametrize(
        ("presets", "expected"),
        [
            # no permissions
            (set(), set()),
            # exclusive permissions
            ({MagicAccessFrameworkPermission.OPEN_ACCESS}, {OPEN_ACCESS}),
            ({MagicAccessFrameworkPermission.BAS_STAFF}, {BAS_STAFF}),
            # non-exclusive permissions
            ({MagicAccessFrameworkPermission.MAGIC_TEAM}, {MAGIC_TEAM}),
            ({MagicAccessFrameworkPermission.AIR_UNIT_TEAM}, {AIR_UNIT_TEAM}),
            ({MagicAccessFrameworkPermission.FOM_TEAM}, {FOM_TEAM}),
            # multiple permissions
            (
                {MagicAccessFrameworkPermission.AIR_UNIT_TEAM, MagicAccessFrameworkPermission.FOM_TEAM},
                {AIR_UNIT_TEAM, FOM_TEAM},
            ),
            # de-duplicated permissions
            ({MagicAccessFrameworkPermission.MAGIC_TEAM, MagicAccessFrameworkPermission.MAGIC_TEAM}, {MAGIC_TEAM}),
            # skipped custom groups
            ({MagicAccessFrameworkPermission.CUSTOM_GROUPS}, set()),
            (
                {MagicAccessFrameworkPermission.CUSTOM_GROUPS, MagicAccessFrameworkPermission.MAGIC_TEAM},
                {MAGIC_TEAM},
            ),
        ],
    )
    def test_framework_presets_to_permissions(
        self,
        presets: set[MagicAccessFrameworkPermission],
        expected: set[Permission],
    ):
        """Can convert MAGIC Access Permissions Framework presets to access permissions."""
        assert framework_presets_to_permissions(presets) == expected

    @pytest.mark.parametrize(
        "presets",
        [
            {MagicAccessFrameworkPermission.NONE},
            {MagicAccessFrameworkPermission.OPEN_ACCESS, MagicAccessFrameworkPermission.BAS_STAFF},
        ],
    )
    def test_framework_presets_to_permissions_unsupported(self, presets: set[MagicAccessFrameworkPermission]):
        """Cannot convert unsupported MAGIC Access Permissions Framework presets into access permissions."""
        with pytest.raises(
            ValueError,
            match=re.escape(
                "(none), 'OPEN-ACCESS' and/or 'BAS-STAFF' permissions cannot be combined with other permissions."
            ),
        ):
            assert framework_presets_to_permissions(presets)
