import logging

import pytest

from lantern.lib.magic_distribution.ramadda.client import RamaddaClient


class TestRamaddaClient:
    """
    Test Ramadda client.

    Tests for this class largely rely on VCR recordings made for real interactions, adapted to use fake entities.
    """

    def test_init(self, fx_logger: logging.Logger):
        """Can initialise client with required parameters."""
        client = RamaddaClient(logger=fx_logger)
        assert isinstance(client, RamaddaClient)

    @pytest.mark.vcr
    @pytest.mark.block_network
    def test_get_entry_artefacts(self, fx_logger: logging.Logger):
        """Can fetch artefacts for a Ramadda entry."""
        client = RamaddaClient(logger=fx_logger)
        artefacts = client.get_entry_artefacts(
            resource_id="test",
            entry_url="https://example.com/entry/show?entryid=x",
        )
        assert len(artefacts) > 0
