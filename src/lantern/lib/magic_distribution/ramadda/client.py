from __future__ import annotations

from http import HTTPMethod
from typing import TYPE_CHECKING, Any

import requests
from requests import Response

from lantern.lib.magic_distribution.ramadda.models.artefact import ArtefactRamaddaFile

if TYPE_CHECKING:
    import logging


class RamaddaClient:
    """
    Lightweight client to access content in Ramadda.

    See `docs/libraries.md#ramadda` for more information.

    Supported features:
    -------------------
    - fetching lists of files within entries
    - fetching details about specific files
    """

    def __init__(self, logger: logging.Logger) -> None:
        self._logger = logger
        self._timeout = 10

    def _request(self, method: HTTPMethod, url: str, **kwargs: Any) -> Response:
        """Make HTTP request with default content-type, authentication and error handling."""
        timeout = kwargs.pop("timeout", self._timeout)
        params = kwargs.pop("params", {})

        self._logger.debug("Calling %s %s ...", method.value, url)
        res = requests.request(
            method=method.value,
            url=url,
            timeout=timeout,
            params=params,
            **kwargs,
        )
        # check for HTTP errors
        res.raise_for_status()
        return res

    def get_entry_artefacts(self, resource_id: str, entry_url: str) -> list[ArtefactRamaddaFile]:
        """Get Ramadda artefacts for files within an entry."""
        parts = self._request(method=HTTPMethod.GET, url=entry_url, params={"output": "json"}).json()
        return [ArtefactRamaddaFile(resource_id=resource_id, entry_metadata=part) for part in parts]
