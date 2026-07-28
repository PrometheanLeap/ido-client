"""Configuration for the Ido client."""

from __future__ import annotations

import os
from dataclasses import dataclass

#: The HTTP header name used to authenticate with the Ido server.
IDO_API_KEY_HEADER = "X-Ido-Api-Key"


@dataclass
class IdoConfig:
    """Connection configuration for an Ido server.

    Parameters
    ----------
    base_url:
        Root URL of the Ido proxy, e.g. ``http://localhost:8645``.
    api_key:
        API key (``ido_k_...``). Required for all non-dev modes.
    protocol:
        Which protocol to use for surface operations: ``"rest"``, ``"a2a"``,
        or ``"mcp"``. REST is the default and simplest.
    timeout:
        HTTP request timeout in seconds.
    """

    base_url: str
    api_key: str | None = None
    protocol: str = "rest"
    timeout: float = 30.0

    @classmethod
    def from_env(cls) -> IdoConfig:
        """Build a config from environment variables.

        Reads ``IDO_BASE_URL``, ``IDO_API_KEY``, ``IDO_PROTOCOL``,
        and ``IDO_TIMEOUT``.
        """
        return cls(
            base_url=os.environ.get("IDO_BASE_URL", "http://localhost:8645").rstrip("/"),
            api_key=os.environ.get("IDO_API_KEY"),
            protocol=os.environ.get("IDO_PROTOCOL", "rest"),
            timeout=float(os.environ.get("IDO_TIMEOUT", "30")),
        )

    @property
    def api_v1(self) -> str:
        return f"{self.base_url}/api/v1"

    def headers(self) -> dict[str, str]:
        h = {"Content-Type": "application/json", "Accept": "application/json"}
        if self.api_key:
            h[IDO_API_KEY_HEADER] = self.api_key
        return h
