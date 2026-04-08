import pytest
from db.database import DatabaseManager
from mcp.manager import MCPManager
from db.models import MCPConfig


@pytest.fixture
def db_manager():
    return DatabaseManager(":memory:")


@pytest.fixture
def manager(db_manager):
    return MCPManager(db_manager)


def test_load_all_configs(manager):
    configs = manager.load_all_configs()
    assert isinstance(configs, list)


def test_load_enabled_configs(manager):
    configs = manager.load_enabled_configs()
    assert isinstance(configs, list)


def test_start_stop_client(manager):
    config = MCPConfig(
        name="test_mcp",
        transport_type="stdio",
        command="python",
        enabled=True,
    )

    import asyncio

    result = asyncio.run(manager.start_client(config))
    assert result is False

    result = asyncio.run(manager.stop_client("test_mcp"))
    assert result is False
