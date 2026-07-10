"""A2A agent card discovery tests.

Tests the agent card model parsing and the IdoClient.discover() flow.
"""

from __future__ import annotations

import json

import httpx
import pytest
import respx

from ido_client import AgentCard, AgentSkill, IdoClient
from ido_client.exceptions import IdoError


class TestAgentCardModel:
    """Agent card model parsing and validation."""

    def test_parse_minimal_card(self) -> None:
        card = AgentCard.model_validate({
            "name": "Test Agent",
            "description": "A test agent",
            "url": "http://localhost:8645/api/v1/a2a",
        })
        assert card.name == "Test Agent"
        assert card.url == "http://localhost:8645/api/v1/a2a"
        assert card.version == "1.0.0"
        assert len(card.skills) == 0

    def test_parse_full_card_with_skills(self) -> None:
        card_data = {
            "name": "Ido Gateway",
            "description": "Human-in-the-loop gateway",
            "url": "https://ido.example.com/api/v1/a2a",
            "version": "2.0.0",
            "provider": {"name": "Ido Corp", "url": "https://ido.example.com"},
            "capabilities": {
                "streaming": False,
                "push_notifications": True,
                "state_transition_history": True,
            },
            "skills": [
                {
                    "id": "ido_send_task",
                    "name": "Send Task",
                    "description": "Create a surface",
                    "tags": ["interrupt"],
                    "input_modes": ["text"],
                    "output_modes": ["text"],
                },
                {
                    "id": "ido_check_task",
                    "name": "Check Task",
                    "description": "Poll status",
                    "tags": ["poll"],
                },
            ],
            "auth_schemes": [{"type": "bearer"}],
            "default_input_modes": ["text", "json"],
            "default_output_modes": ["text", "json"],
        }
        card = AgentCard.model_validate(card_data)
        assert len(card.skills) == 2
        assert card.skills[0].id == "ido_send_task"
        assert card.skills[0].tags == ["interrupt"]
        assert card.capabilities.push_notifications is True
        assert card.provider == {"name": "Ido Corp", "url": "https://ido.example.com"}
        assert card.auth_schemes == [{"type": "bearer"}]


class TestAgentCardDiscovery:
    """IdoClient.discover() — zero-hardcoding A2A setup."""

    @respx.mock
    @pytest.mark.asyncio
    async def test_discover_fetches_card_and_configures_client(self) -> None:
        """Fetch agent card → auto-configure IdoClient with A2A protocol."""
        card = {
            "name": "Ido",
            "description": "HITL gateway",
            "url": "http://localhost:8645/api/v1/a2a",
        }
        respx.get("http://localhost:8645/.well-known/agent-card.json").mock(
            return_value=httpx.Response(200, json=card)
        )

        client = await IdoClient.discover("http://localhost:8645")

        assert client.config.protocol == "a2a"
        assert client.config.base_url == "http://localhost:8645"

    @respx.mock
    @pytest.mark.asyncio
    async def test_discover_with_trailing_slash(self) -> None:
        """Trailing slash on base_url is handled."""
        card = {
            "name": "Ido",
            "description": "HITL gateway",
            "url": "http://localhost:8645/api/v1/a2a",
        }
        respx.get("http://localhost:8645/.well-known/agent-card.json").mock(
            return_value=httpx.Response(200, json=card)
        )

        client = await IdoClient.discover("http://localhost:8645/")
        assert client.config.protocol == "a2a"

    @respx.mock
    @pytest.mark.asyncio
    async def test_discover_card_not_found(self) -> None:
        """404 on agent card → IdoError."""
        respx.get("http://localhost:8645/.well-known/agent-card.json").mock(
            return_value=httpx.Response(404)
        )

        with pytest.raises(IdoError, match="Agent card not found"):
            await IdoClient.discover("http://localhost:8645")

    @respx.mock
    @pytest.mark.asyncio
    async def test_discover_invalid_json(self) -> None:
        """Invalid JSON in agent card → validation error."""
        respx.get("http://localhost:8645/.well-known/agent-card.json").mock(
            return_value=httpx.Response(200, json={"name": "Missing url field"})
        )

        with pytest.raises(Exception):  # pydantic ValidationError
            await IdoClient.discover("http://localhost:8645")


class TestAgentSkill:
    """AgentSkill model parsing."""

    def test_skill_minimal(self) -> None:
        skill = AgentSkill(id="s1", name="Skill One")
        assert skill.id == "s1"
        assert skill.tags == []

    def test_skill_full(self) -> None:
        skill = AgentSkill(
            id="s2",
            name="Skill Two",
            description="Does things",
            tags=["a", "b"],
            examples=["Try asking X"],
            input_modes=["text"],
            output_modes=["json"],
        )
        assert len(skill.tags) == 2
        assert skill.examples == ["Try asking X"]
