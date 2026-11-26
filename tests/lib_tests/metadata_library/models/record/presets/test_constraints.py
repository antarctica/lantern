from lantern.lib.metadata_library.models.record.presets.constraints import (
    AIR_UNIT_TEAM,
    BAS_STAFF,
    CC_BY_ND_V4,
    CLOSED_ACCESS,
    FOM_TEAM,
    MAGIC_PRODUCTS_V1,
    MAGIC_TEAM,
    OGL_V3,
    OPEN_ACCESS,
)


class TestOpenAccess:
    """Test `OPEN_ACCESS` preset access constant."""

    def test_default(self):
        """Can get constant."""
        result = OPEN_ACCESS
        assert result.statement == "Open Access (Anonymous)"


class TestClosedAccess:
    """Test `CLOSED_ACCESS` preset access constant."""

    def test_default(self):
        """Can get constant."""
        result = CLOSED_ACCESS
        assert result.statement == "Closed Access (Restricted)"


class TestBasStaffAccess:
    """Test `BAS_STAFF` preset access constant."""

    def test_default(self):
        """Can get constant."""
        result = BAS_STAFF
        assert result.statement == "Closed Access (British Antarctic Survey staff only)"


class TestMagicTeamAccess:
    """Test `MAGIC_TEAM` preset constant."""

    def test_default(self):
        """Can get constant."""
        result = MAGIC_TEAM
        assert (
            result.statement
            == "Closed Access (British Antarctic Survey, Mapping and Geographic Information Centre (MAGIC) staff only)"
        )


class TestAirUnitTeamAccess:
    """Test `MAGIC_TEAM` preset constant."""

    def test_default(self):
        """Can get constant."""
        result = AIR_UNIT_TEAM
        assert result.statement == "Closed Access (British Antarctic Survey, Air Unit staff only)"


class TestFomTeamAccess:
    """Test `FOM_TEAM` preset constant."""

    def test_default(self):
        """Can get constant."""
        result = FOM_TEAM
        assert result.statement == "Closed Access (British Antarctic Survey, Field Operations Managers (FOMs) only)"


class TestOglV3:
    """Test `OGL_V3` preset constant."""

    def test_default(self):
        """Can get constant."""
        result = OGL_V3
        assert result.href == "https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/"


class TestCcByNdV4:
    """Test `CC_BY_ND_V4` preset constant."""

    def test_default(self):
        """Can get constant."""
        result = CC_BY_ND_V4
        assert result.href == "https://creativecommons.org/licenses/by-nd/4.0/"


class TestMagicProductsV1:
    """Test `MagicProductsV1` preset constant."""

    def test_default(self):
        """Can get constant."""
        result = MAGIC_PRODUCTS_V1
        assert result.href == "https://metadata-resources.data.bas.ac.uk/licences/magic-products-v1/"
