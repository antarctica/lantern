from __future__ import annotations

import json
from copy import deepcopy
from datetime import UTC, datetime
from typing import TYPE_CHECKING
from unittest.mock import PropertyMock

import pytest
from bas_metadata_library.standards.magic_administration.v1 import AdministrationMetadata, Permission

from lantern.lib.metadata_library.models.record.elements.common import (
    Constraint,
    Constraints,
    ContactIdentity,
    Date,
    Identifier,
    Identifiers,
    OnlineResource,
    Series,
)
from lantern.lib.metadata_library.models.record.elements.common import Contact as RecordContact
from lantern.lib.metadata_library.models.record.elements.common import Contacts as RecordContacts
from lantern.lib.metadata_library.models.record.elements.data_quality import DataQuality, Lineage
from lantern.lib.metadata_library.models.record.elements.distribution import Distribution, Distributions, TransferOption
from lantern.lib.metadata_library.models.record.elements.identification import (
    Aggregation,
    Aggregations,
    BoundingBox,
    ExtentGeographic,
    GraphicOverview,
    GraphicOverviews,
)
from lantern.lib.metadata_library.models.record.elements.identification import Extent as RecordExtent
from lantern.lib.metadata_library.models.record.elements.identification import Extents as RecordExtents
from lantern.lib.metadata_library.models.record.elements.projection import Code, ReferenceSystemInfo
from lantern.lib.metadata_library.models.record.enums import (
    AggregationAssociationCode,
    AggregationInitiativeCode,
    ConstraintRestrictionCode,
    ConstraintTypeCode,
    ContactRoleCode,
    HierarchyLevelCode,
    OnlineResourceFunctionCode,
)
from lantern.lib.metadata_library.models.record.presets.projections import EPSG_4326
from lantern.lib.metadata_library.models.record.utils.admin import AdministrationKeys, set_admin
from lantern.models.item.base.elements import Contact, Contacts, Extent, Extents
from lantern.models.item.base.enums import AccessLevel, Licence, ResourceTypeIcon, ResourceTypeLabel
from lantern.models.item.base.item import ItemBase, ItemCore, ItemSummaryBase

if TYPE_CHECKING:
    from pytest_mock import MockerFixture

    from lantern.models.record.record import Record
    from lantern.models.record.revision import RecordRevision


class TestItemCore:
    """Test core item."""

    @pytest.mark.parametrize("class_", ["Record", "RecordRevision"])
    @pytest.mark.parametrize("has_admin_keys", [False, True])
    def test_init(
        self,
        fx_record_model_min: Record,
        fx_revision_model_min: RecordRevision,
        fx_admin_meta_keys: AdministrationKeys,
        class_: str,
        has_admin_keys: bool,
    ):
        """Can create an ItemCore from a Record and optional admin access keys."""
        model = fx_record_model_min if class_ == "Record" else fx_revision_model_min
        keys = fx_admin_meta_keys if has_admin_keys else None

        item = ItemCore(record=model, admin_keys=keys)
        assert item._record == model
        assert item._admin_keys == keys
        assert item._admin_metadata is None

    @pytest.mark.cov()
    def test_record(self, fx_revision_model_min: RecordRevision, fx_admin_meta_keys: AdministrationKeys):
        """Can get and set underlying Record."""
        record_a = fx_revision_model_min
        record_b = deepcopy(record_a)
        record_b.file_identifier = "y"
        item = ItemCore(record=record_a, admin_keys=None)

        assert item.record == record_a
        item.record = record_b
        assert item._record == record_b
        assert item.record == record_b

    @pytest.mark.parametrize("has_keys", [False, True])
    @pytest.mark.parametrize("has_admin", [False, True])
    def test_admin_metadata(
        self,
        fx_revision_model_min: RecordRevision,
        fx_admin_meta_element: AdministrationMetadata,
        fx_admin_meta_keys: AdministrationKeys,
        has_keys: bool,
        has_admin: bool,
    ):
        """Can get admin metadata if present."""
        keys = fx_admin_meta_keys if has_keys else None
        if has_admin:
            fx_admin_meta_element.id = fx_revision_model_min.file_identifier
            set_admin(keys=fx_admin_meta_keys, record=fx_revision_model_min, admin_meta=fx_admin_meta_element)

        item = ItemCore(record=fx_revision_model_min, admin_keys=keys)
        if has_admin and has_keys:
            assert item.admin_metadata == fx_admin_meta_element
        else:
            assert item.admin_metadata is None

    @pytest.mark.cov()
    def test_cached_admin_metadata(
        self,
        fx_revision_model_min: RecordRevision,
        fx_admin_meta_element: AdministrationMetadata,
        fx_admin_meta_keys: AdministrationKeys,
    ):
        """Can cache admin metadata if present, and cache is reset if record is changed."""
        record_a = fx_revision_model_min
        admin_a = deepcopy(fx_admin_meta_element)
        admin_a.id = record_a.file_identifier
        set_admin(keys=fx_admin_meta_keys, record=record_a, admin_meta=admin_a)

        record_b = deepcopy(fx_revision_model_min)
        record_b.file_identifier = "y"
        admin_b = deepcopy(fx_admin_meta_element)
        admin_b.id = record_b.file_identifier
        set_admin(keys=fx_admin_meta_keys, record=record_b, admin_meta=admin_b)

        item = ItemCore(record=fx_revision_model_min, admin_keys=fx_admin_meta_keys)
        assert item._admin_metadata is None
        assert item.admin_metadata == fx_admin_meta_element
        assert item._admin_metadata == fx_admin_meta_element

        item.record = record_b
        assert item._admin_metadata is None
        assert item.admin_metadata == admin_b
        assert item._admin_metadata == admin_b

    @pytest.mark.parametrize(
        ("has_admin_metadata", "permissions", "expected"),
        [
            # no admin metadata
            (False, [], {AccessLevel.NONE}),
            # no permissions
            (True, [], {AccessLevel.NONE}),
            # exclusive permissions
            (True, [Permission(directory="*", group="*")], {AccessLevel.OPEN_ACCESS}),
            (True, [Permission(directory="~nerc", group="~bas-staff")], {AccessLevel.BAS_STAFF}),
            # multiple non-exclusive permissions
            (
                True,
                [
                    Permission(directory="~nerc", group="~air-unit-team"),
                    Permission(directory="~nerc", group="~fom-team"),
                ],
                {AccessLevel.AIR_UNIT_TEAM, AccessLevel.FOM_TEAM},
            ),
            # custom/unknown permissions
            (True, [Permission(directory="x", group="x"), Permission(directory="y", group="y")], {AccessLevel.UNKNOWN}),
        ],
    )
    def test_admin_access_level(
        self,
        fx_revision_model_min: RecordRevision,
        fx_admin_meta_element: AdministrationMetadata,
        fx_admin_meta_keys: AdministrationKeys,
        has_admin_metadata: bool,
        permissions: list[Permission],
        expected: set[AccessLevel],
    ):
        """
        Can resolve metadata and resource access types from admin metadata.

        Implicitly tests `ItemCore._compute_access_level`.

        This method should test the minimum set of cases necessary to check specially handled cases. It MUST NOT test
        all possible combinations of permissions as that will be handled upstream.
        """
        if has_admin_metadata:
            fx_admin_meta_element.id = fx_revision_model_min.file_identifier
            fx_admin_meta_element.metadata_permissions = permissions
            fx_admin_meta_element.resource_permissions = permissions
            set_admin(keys=fx_admin_meta_keys, record=fx_revision_model_min, admin_meta=fx_admin_meta_element)

        item = ItemCore(record=fx_revision_model_min, admin_keys=fx_admin_meta_keys)
        assert item.admin_metadata_access == expected
        assert item.admin_resource_access == expected


class TestItemBase:
    """Test base item."""

    @pytest.mark.cov()
    def test_init(self, fx_revision_model_min: RecordRevision):
        """Can create an ItemBase from a Record and optional admin access keys."""
        model = fx_revision_model_min

        item = ItemBase(record=model)
        assert isinstance(item, ItemBase)

    @pytest.mark.parametrize(
        ("has_admin_metadata", "issues", "expected"),
        [
            (False, [], []),
            (True, [], []),
            (True, ["https://gitlab.com/group/project/-/issues/1"], ["https://gitlab.com/group/project/-/issues/1"]),
        ],
    )
    def test_admin_gitlab_issues(
        self,
        fx_revision_model_min: RecordRevision,
        fx_admin_meta_element: AdministrationMetadata,
        fx_admin_meta_keys: AdministrationKeys,
        has_admin_metadata: bool,
        issues: list[str],
        expected: list[str],
    ):
        """Can get GitLab issues from admin metadata if present."""
        if has_admin_metadata:
            fx_admin_meta_element.id = fx_revision_model_min.file_identifier
            fx_admin_meta_element.gitlab_issues = issues
            set_admin(keys=fx_admin_meta_keys, record=fx_revision_model_min, admin_meta=fx_admin_meta_element)

        item = ItemBase(record=fx_revision_model_min, admin_keys=fx_admin_meta_keys)
        assert item.admin_gitlab_issues == expected

    def test_aggregations(self, fx_revision_model_min: RecordRevision):
        """Can get aggregations from record."""
        expected = Aggregation(
            identifier=Identifier(identifier="x", href="x", namespace="x"),
            association_type=AggregationAssociationCode.LARGER_WORK_CITATION,
            initiative_type=AggregationInitiativeCode.COLLECTION,
        )
        fx_revision_model_min.identification.aggregations = Aggregations([expected])
        item = ItemBase(fx_revision_model_min)

        result = item.aggregations

        assert isinstance(result, Aggregations)
        assert len(result) > 0

    @pytest.mark.parametrize("has_extent", [False, True])
    def test_bounding_extent(self, fx_revision_model_min: RecordRevision, has_extent: bool):
        """Can get bounding extent from record if present."""
        expected = None
        rec_extent = RecordExtent(
            identifier="bounding",
            geographic=ExtentGeographic(
                bounding_box=BoundingBox(west_longitude=1.0, east_longitude=1.0, south_latitude=1.0, north_latitude=1.0)
            ),
        )
        if has_extent:
            fx_revision_model_min.identification.extents = RecordExtents([rec_extent])
            expected = Extent(rec_extent)
        item = ItemBase(fx_revision_model_min)

        result = item.bounding_extent
        assert result == expected

    @pytest.mark.parametrize("expected", ["x", None])
    def test_citation_raw(self, fx_revision_model_min: RecordRevision, expected: str | None):
        """Raw citation."""
        fx_revision_model_min.identification.other_citation_details = expected
        item = ItemBase(fx_revision_model_min)

        assert item.citation_raw == expected

    @pytest.mark.parametrize("expected", ["_x_", None])
    def test_citation_md(self, fx_revision_model_min: RecordRevision, expected: str | None):
        """Citation with Markdown formatting if present."""
        fx_revision_model_min.identification.other_citation_details = expected
        item = ItemBase(fx_revision_model_min)

        assert item.citation_md == expected

    @pytest.mark.parametrize(("value", "expected"), [("x", "<p>x</p>"), ("_x_", "<p><em>x</em></p>"), (None, None)])
    def test_citation_html(self, fx_revision_model_min: RecordRevision, value: str | None, expected: str | None):
        """
        Citation with Markdown formatting, if present, encoded as HTML.

        Parameters used to test handling of optional value.
        """
        fx_revision_model_min.identification.other_citation_details = value
        item = ItemBase(fx_revision_model_min)

        if value is None:
            assert item.citation_html is None
        if value is not None:
            assert item.citation_html.startswith("<p>")
            assert item.citation_html.endswith("</p>")
        if value == "_Markdown_":
            assert "<em>Markdown</em>" in item.citation_html

    def test_contacts(self, fx_revision_model_min: RecordRevision):
        """Can get record contacts as item contacts."""
        rec_contact = RecordContact(
            organisation=ContactIdentity(name="x", title="ror", href="x"), role={ContactRoleCode.POINT_OF_CONTACT}
        )
        fx_revision_model_min.identification.contacts = RecordContacts([rec_contact])
        expected = Contact(rec_contact)
        item = ItemBase(fx_revision_model_min)

        result = item.contacts
        assert isinstance(result, Contacts)
        assert expected in result

        # check underlying record contacts haven't been modified
        assert type(item._record.identification.contacts) is not type(result)
        assert item._record.identification.contacts != result
        assert item._record.identification.contacts[0] != result[0]
        with pytest.raises(AttributeError):
            # noinspection PyUnresolvedReferences
            _ = item._record.identification.contacts[0].ror

    def test_constraints(self, fx_revision_model_min: RecordRevision):
        """Can get resource constraints from record."""
        expected = Constraint(type=ConstraintTypeCode.ACCESS)
        fx_revision_model_min.identification.constraints = Constraints([expected])
        item = ItemBase(fx_revision_model_min)

        result = item.constraints

        assert isinstance(result, Constraints)
        assert len(result) > 0

    def test_description_raw(self, fx_revision_model_min: RecordRevision):
        """Can get raw abstract/description."""
        expected = "x"
        fx_revision_model_min.identification.abstract = expected
        item = ItemBase(fx_revision_model_min)

        assert item.description_raw == expected

    def test_description_md(self, fx_revision_model_min: RecordRevision):
        """Can get abstract/description with Markdown formatting if present."""
        expected = "x"
        fx_revision_model_min.identification.abstract = expected
        item = ItemBase(fx_revision_model_min)

        assert item.description_md == expected

    def test_description_html(self, fx_revision_model_min: RecordRevision):
        """Can get abstract/description with Markdown formatting, if present, encoded as HTML."""
        value = "_x_"
        expected = "<p><em>x</em></p>"
        fx_revision_model_min.identification.abstract = value
        item = ItemBase(fx_revision_model_min)

        assert item.description_html == expected

    def test_distributions(self, fx_revision_model_min: RecordRevision):
        """Can get record distributions as item distributions."""
        expected = Distributions(
            [
                Distribution(
                    distributor=RecordContact(
                        organisation=ContactIdentity(name="x"), role={ContactRoleCode.DISTRIBUTOR}
                    ),
                    transfer_option=TransferOption(
                        online_resource=OnlineResource(href="x", function=OnlineResourceFunctionCode.DOWNLOAD)
                    ),
                )
            ]
        )
        fx_revision_model_min.distribution = expected

        item = ItemBase(fx_revision_model_min)

        assert item.distributions == expected

    def test_edition(self, fx_revision_model_min: RecordRevision):
        """Can get edition."""
        expected = "x"
        fx_revision_model_min.identification.edition = "x"
        item = ItemBase(fx_revision_model_min)

        assert item.edition == expected

    def test_extents(self, fx_revision_model_min: RecordRevision):
        """Can get record extents as item extents."""
        rec_extent = RecordExtent(
            identifier="bounding",
            geographic=ExtentGeographic(
                bounding_box=BoundingBox(west_longitude=1.0, east_longitude=1.0, south_latitude=1.0, north_latitude=1.0)
            ),
        )
        fx_revision_model_min.identification.extents = RecordExtents([rec_extent])
        expected = Extent(rec_extent)
        item = ItemBase(fx_revision_model_min)

        result = item.extents
        assert isinstance(result, Extents)
        assert expected in result

        # check underlying record extents haven't been modified
        assert type(item._record.identification.extents) is not type(result)
        assert item._record.identification.extents != result
        assert item._record.identification.extents[0] != result[0]
        with pytest.raises(AttributeError):
            # noinspection PyUnresolvedReferences
            _ = item._record.identification.extents[0].bounding_box

    def test_graphics(self, fx_revision_model_min: RecordRevision):
        """Can get graphic overviews from record."""
        expected = GraphicOverview(identifier="x", href="x", mime_type="x")
        fx_revision_model_min.identification.graphic_overviews = GraphicOverviews([expected])
        item = ItemBase(fx_revision_model_min)

        result = item.graphics

        assert isinstance(result, GraphicOverviews)
        assert len(result) > 0

    def test_href(self, fx_revision_model_min: RecordRevision):
        """Can get item href."""
        expected = f"/items/{fx_revision_model_min.file_identifier}/"
        item = ItemBase(fx_revision_model_min)

        assert item.href == expected

    def test_identifiers(self, fx_revision_model_min: RecordRevision):
        """Can get identifiers from record."""
        expected = Identifier(identifier="x", href="x", namespace="x")
        fx_revision_model_min.identification.identifiers = Identifiers([expected])
        item = ItemBase(fx_revision_model_min)

        result = item.identifiers

        assert isinstance(result, Identifiers)
        assert len(result) > 0

    @pytest.mark.parametrize(
        "value",
        [
            Constraint(
                type=ConstraintTypeCode.USAGE,
                restriction_code=ConstraintRestrictionCode.LICENSE,
                href="x",
                statement="x",
            ),
            None,
        ],
    )
    def test_licence(self, fx_revision_model_min: RecordRevision, value: Constraint | None):
        """Can get optional licence usage constraint."""
        if value is not None:
            fx_revision_model_min.identification.constraints = Constraints([value])
        item = ItemBase(fx_revision_model_min)

        assert item.licence == value

    @pytest.mark.parametrize(
        ("value", "expected"),
        [
            (None, None),
            (
                Constraint(
                    type=ConstraintTypeCode.USAGE,
                    restriction_code=ConstraintRestrictionCode.LICENSE,
                    href="x",
                    statement="x",
                ),
                None,
            ),
            (
                Constraint(
                    type=ConstraintTypeCode.USAGE,
                    restriction_code=ConstraintRestrictionCode.LICENSE,
                    href=Licence.OGL_UK_3_0.value,
                    statement="x",
                ),
                Licence.OGL_UK_3_0,
            ),
        ],
    )
    def test_licence_enum(
        self, fx_revision_model_min: RecordRevision, value: Constraint | None, expected: Licence | None
    ):
        """Can get optional licence usage constraint as an enumeration member."""
        if value is not None:
            fx_revision_model_min.identification.constraints = Constraints([value])
        item = ItemBase(fx_revision_model_min)

        assert item.licence_enum == expected

    @pytest.mark.parametrize("expected", ["x", None])
    def test_lineage_raw(self, fx_revision_model_min: RecordRevision, expected: str | None):
        """Can get raw lineage statement."""
        if expected is not None:
            fx_revision_model_min.data_quality = DataQuality(lineage=Lineage(statement=expected))
        item = ItemBase(fx_revision_model_min)

        assert item.lineage_raw == expected

    @pytest.mark.parametrize("expected", ["_x_", None])
    def test_lineage_md(self, fx_revision_model_min: RecordRevision, expected: str | None):
        """Can get lineage statement with Markdown formatting if present."""
        if expected is not None:
            fx_revision_model_min.data_quality = DataQuality(lineage=Lineage(statement=expected))
        item = ItemBase(fx_revision_model_min)

        assert item.lineage_md == expected

    @pytest.mark.parametrize(("value", "expected"), [("x", "<p>x</p>"), ("_x_", "<p><em>x</em></p>"), (None, None)])
    def test_lineage_html(self, fx_revision_model_min: RecordRevision, value: str | None, expected: str | None):
        """Can get lineage statement with Markdown formatting, if present, encoded as HTML."""
        if expected is not None:
            fx_revision_model_min.data_quality = DataQuality(lineage=Lineage(statement=expected))
        item = ItemBase(fx_revision_model_min)

        assert item.lineage_html == expected

    @pytest.mark.parametrize(
        "value",
        [
            GraphicOverviews([]),
            GraphicOverviews([GraphicOverview(identifier="x", href="x", mime_type="x")]),
            GraphicOverviews([GraphicOverview(identifier="overview", href="x", mime_type="x")]),
            GraphicOverviews(
                [
                    GraphicOverview(identifier="overview", href="x", mime_type="x"),
                    GraphicOverview(identifier="overview", href="y", mime_type="y"),
                ]
            ),
        ],
    )
    def test_overview_graphic(self, fx_revision_model_min: RecordRevision, value: GraphicOverviews):
        """Can get graphic overviews from record."""
        fx_revision_model_min.identification.graphic_overviews = value
        item = ItemBase(fx_revision_model_min)

        result = item.overview_graphic

        if len(value) == 0:
            assert result is None
        if len(value) > 0 and value[0].identifier != "overview":
            assert result is None
        if len(value) > 0 and value[0].identifier == "overview":
            assert isinstance(result, GraphicOverview)

    @pytest.mark.parametrize(
        ("value", "expected"),
        [
            (None, None),
            (
                ReferenceSystemInfo(
                    code=Code(
                        value="x",
                    )
                ),
                None,
            ),
            (
                EPSG_4326,
                Identifier(identifier="EPSG:4326", href="http://www.opengis.net/def/crs/EPSG/0/4326", namespace="epsg"),
            ),
        ],
    )
    def test_projection(
        self, fx_revision_model_min: RecordRevision, value: ReferenceSystemInfo | None, expected: str | None
    ):
        """Can get projection if present and an EPSG code."""
        fx_revision_model_min.reference_system_info = value
        item = ItemBase(fx_revision_model_min)

        assert item.projection == expected

    def test_resource_id(self, fx_revision_model_min: RecordRevision):
        """Can get resource/file identifier."""
        expected = "x"
        item = ItemBase(fx_revision_model_min)
        item._record.file_identifier = expected

        assert item.resource_id == expected

    @pytest.mark.parametrize("class_", ["Record", "RecordRevision"])
    def test_resource_revision(self, fx_record_model_min: Record, fx_revision_model_min: RecordRevision, class_: str):
        """Can get resource/file revision."""
        expected = "x" if class_ == "RecordRevision" else None
        model = fx_record_model_min if class_ == "Record" else fx_revision_model_min
        item = ItemBase(model)
        if class_ == "RecordRevision":
            item._record.file_revision = expected

        assert item.resource_revision == expected

    def test_resource_type(self, fx_revision_model_min: RecordRevision):
        """Can get resource type / hierarchy level."""
        expected = HierarchyLevelCode.PRODUCT
        item = ItemBase(fx_revision_model_min)

        assert item.resource_type == expected

    @pytest.mark.parametrize(
        ("series", "sheet", "expected"),
        [
            (None, None, None),
            (Series(name="x", edition="x"), None, Series(name="x", edition="x")),
            (Series(name="x", page="x", edition="x"), None, Series(name="x", page="x", edition="x")),
            (Series(name="x", page="x", edition="x"), "y", Series(name="x", page="x", edition="x")),
            (Series(name="x", edition="x"), "y", Series(name="x", page="y", edition="x")),
        ],
    )
    def test_series_descriptive(
        self,
        fx_revision_model_min: RecordRevision,
        series: Series,
        sheet: str | None,
        expected: Series | None,
    ):
        """Can get optional descriptive series including sheet number via workaround."""
        fx_revision_model_min.identification.series = series
        if sheet:
            fx_revision_model_min.identification.supplemental_information = json.dumps({"sheet_number": sheet})
        item = ItemBase(fx_revision_model_min)

        assert item.series_descriptive == expected

    @pytest.mark.parametrize("expected", ["x", None])
    def test_summary_raw(self, fx_revision_model_min: RecordRevision, expected: str | None):
        """Can get optional raw Summary (purpose)."""
        fx_revision_model_min.identification.purpose = expected
        item = ItemBase(fx_revision_model_min)

        assert item.summary_raw == expected

    @pytest.mark.parametrize("expected", ["_x_", None])
    def test_summary_md(self, fx_revision_model_min: RecordRevision, expected: str | None):
        """Can get optional summary (purpose) with Markdown formatting."""
        fx_revision_model_min.identification.purpose = expected
        item = ItemBase(fx_revision_model_min)

        assert item.summary_md == expected

    @pytest.mark.parametrize(("value", "expected"), [("x", "<p>x</p>"), ("_x_", "<p><em>x</em></p>"), (None, None)])
    def test_summary_html(self, fx_revision_model_min: RecordRevision, value: str | None, expected: str | None):
        """Can get summary (purpose) with Markdown formatting, if present, encoded as HTML."""
        if expected is not None:
            fx_revision_model_min.identification.purpose = value
        item = ItemBase(fx_revision_model_min)

        assert item.summary_html == expected

    @pytest.mark.parametrize(("value", "expected"), [("x", "x"), ("_x_", "x")])
    def test_summary_plain(self, fx_revision_model_min: RecordRevision, value: str, expected: str):
        """Can get optional summary (purpose) without Markdown formatting."""
        fx_revision_model_min.identification.purpose = value
        item = ItemBase(fx_revision_model_min)

        assert item.summary_plain == expected

    @pytest.mark.parametrize(
        ("value", "expected"), [(None, {}), ("", {}), ({}, {}), ('{"x":"x"}', {"x": "x"}), ("[]", {}), ("⭐", {})]
    )
    def test_kv(self, fx_revision_model_min: RecordRevision, value: str | None, expected: dict[str, str]):
        """Can get supplemental information as a key value dict."""
        fx_revision_model_min.identification.supplemental_information = value
        item = ItemBase(fx_revision_model_min)

        assert item.kv == expected

    def test_title_raw(self, fx_revision_model_min: RecordRevision):
        """Can get raw title."""
        item = ItemBase(fx_revision_model_min)

        assert item.title_raw == "x"

    def test_title_md(self, fx_revision_model_min: RecordRevision):
        """Can get title with Markdown formatting."""
        item = ItemBase(fx_revision_model_min)

        assert item.title_md == "x"

    @pytest.mark.parametrize(("value", "expected"), [("x", "x"), ("_x_", "x")])
    def test_title_plain(self, fx_revision_model_min: RecordRevision, value: str, expected: str):
        """Can get title without Markdown formatting."""
        fx_revision_model_min.identification.title = value
        item = ItemBase(fx_revision_model_min)

        assert item.title_plain == expected


class TestItemSummaryBase:
    """Test base summary item."""

    def test_init(self, fx_revision_model_min: RecordRevision):
        """Can create an ItemSummaryBase from a Record and optional admin access keys."""
        model = fx_revision_model_min

        item = ItemSummaryBase(record=model)
        assert isinstance(item, ItemSummaryBase)

    def test_resource_type_label(self, fx_item_summary_base_model_min: ItemSummaryBase):
        """Can get friendly(er) label for resource type."""
        expected = ResourceTypeLabel[fx_item_summary_base_model_min.record.hierarchy_level.name].value
        assert fx_item_summary_base_model_min.resource_type_label == expected

    def test_resource_type_icon(self, fx_item_summary_base_model_min: ItemSummaryBase):
        """Can get icon for resource type."""
        expected = ResourceTypeIcon[fx_item_summary_base_model_min.record.hierarchy_level.name].value
        assert fx_item_summary_base_model_min.resource_type_icon == expected

    def test_href(self, fx_item_summary_base_model_min: ItemSummaryBase):
        """Can get URL to item."""
        assert fx_item_summary_base_model_min.href == f"/items/{fx_item_summary_base_model_min.record.file_identifier}/"

    def test_title_fmt(self, fx_item_summary_base_model_min: ItemSummaryBase):
        """Can get title with HTML formatting but without wrapping paragraph tags."""
        fx_item_summary_base_model_min.record.identification.title = "_x_"
        assert fx_item_summary_base_model_min.title_fmt == "<em>x</em>"

    @pytest.mark.parametrize(("value", "expected"), [(None, None), ("_x_", "<p><em>x</em></p>")])
    def test_summary_fmt(
        self, fx_item_summary_base_model_min: ItemSummaryBase, value: str | None, expected: str | None
    ):
        """Can get summary (purpose) with HTML formatting if defined."""
        fx_item_summary_base_model_min.record.identification.purpose = value
        assert fx_item_summary_base_model_min.summary_fmt == expected

    @pytest.mark.parametrize(
        ("value", "expected"),
        [
            ({AccessLevel.NONE}, True),
            ({AccessLevel.UNKNOWN}, True),
            ({AccessLevel.BAS_STAFF}, True),
            ({AccessLevel.OPEN_ACCESS}, False),
        ],
    )
    def test_restricted(
        self,
        mocker: MockerFixture,
        fx_item_summary_base_model_min: ItemSummaryBase,
        value: set[AccessLevel],
        expected: bool,
    ):
        """Can get binary restricted status based on resource access level."""
        mocker.patch.object(
            type(fx_item_summary_base_model_min),
            "admin_resource_access",  # type: ignore[unresolved-references]
            new_callable=PropertyMock,
            return_value=value,
        )

        assert fx_item_summary_base_model_min.restricted == expected

    @pytest.mark.parametrize(
        ("resource_type", "value", "expected"),
        [
            (HierarchyLevelCode.PRODUCT, None, None),
            (HierarchyLevelCode.PRODUCT, "x", "Ed. x"),
            (HierarchyLevelCode.DATASET, "X", "vX"),
            (HierarchyLevelCode.COLLECTION, "x", None),
        ],
    )
    def test_edition_fmt(
        self,
        fx_item_summary_base_model_min: ItemSummaryBase,
        resource_type: HierarchyLevelCode,
        value: str | None,
        expected: str | None,
    ):
        """Can get edition with conventional formatting based on resource type."""
        fx_item_summary_base_model_min.record.hierarchy_level = resource_type
        fx_item_summary_base_model_min.record.identification.edition = value

        assert fx_item_summary_base_model_min.edition_fmt == expected

    @pytest.mark.parametrize(
        ("resource_type", "has_value", "expected"),
        [
            (HierarchyLevelCode.PRODUCT, False, None),
            (HierarchyLevelCode.PRODUCT, True, Date(date=datetime(2014, 6, 30, tzinfo=UTC).date(), precision=None)),
            (HierarchyLevelCode.COLLECTION, True, None),
        ],
    )
    def test_date(
        self,
        fx_item_summary_base_model_min: ItemSummaryBase,
        resource_type: HierarchyLevelCode,
        has_value: bool,
        expected: str | None,
    ):
        """Can get date representing summary based on resource type."""
        fx_item_summary_base_model_min.record.hierarchy_level = resource_type
        if has_value:
            fx_item_summary_base_model_min.record.identification.dates.publication = Date(
                date=datetime(2014, 6, 30, tzinfo=UTC).date()
            )

        assert fx_item_summary_base_model_min.date == expected

    @pytest.mark.parametrize(("value", "expected"), [(None, None), ("x", "x")])
    def test_graphic_href(
        self,
        fx_item_summary_base_model_min: ItemSummaryBase,
        value: str | None,
        expected: str | None,
    ):
        """Can get overview graphic if defined."""
        if value is not None:
            fx_item_summary_base_model_min.record.identification.graphic_overviews.append(
                GraphicOverview(identifier="overview", href=value, mime_type="x")
            )

        assert fx_item_summary_base_model_min.graphic_href == expected

    @pytest.mark.parametrize(
        ("resource_type", "count", "expected"),
        [
            (HierarchyLevelCode.PRODUCT, 0, None),
            (HierarchyLevelCode.COLLECTION, 0, None),
            (HierarchyLevelCode.COLLECTION, 1, "1 item"),
            (HierarchyLevelCode.COLLECTION, 2, "2 items"),
            (HierarchyLevelCode.PAPER_MAP_PRODUCT, 1, "1 side"),
            (HierarchyLevelCode.PAPER_MAP_PRODUCT, 2, "2 sides"),
        ],
    )
    def test_children(
        self,
        fx_item_summary_base_model_min: ItemSummaryBase,
        resource_type: HierarchyLevelCode,
        count: int,
        expected: int,
    ):
        """Can get formatted count of parent -> child relations."""
        fx_item_summary_base_model_min.record.hierarchy_level = resource_type
        for _ in range(count):
            aggregation = Aggregation(
                identifier=Identifier(identifier="x", namespace="x"),
                association_type=AggregationAssociationCode.IS_COMPOSED_OF,
                initiative_type=AggregationInitiativeCode.PAPER_MAP
                if HierarchyLevelCode.PAPER_MAP_PRODUCT
                else AggregationInitiativeCode.COLLECTION,
            )
            fx_item_summary_base_model_min.record.identification.aggregations.append(aggregation)

        assert fx_item_summary_base_model_min.children == expected

    def test_children_not_layers(self, fx_item_summary_base_model_min: ItemSummaryBase):
        """Cannot get formatted count of excluded parent -> child layer relations."""
        fx_item_summary_base_model_min.record.identification.aggregations = Aggregations(
            [
                Aggregation(
                    identifier=Identifier(identifier="x", namespace="x"),
                    association_type=AggregationAssociationCode.IS_COMPOSED_OF,
                    initiative_type=AggregationInitiativeCode.MAP_LAYER,
                )
            ]
        )
        assert fx_item_summary_base_model_min.children is None
