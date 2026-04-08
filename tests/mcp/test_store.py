import pytest
from db.database import DatabaseManager
from mcp.store import MCPStore
from db.models import MCPConfig


@pytest.fixture
def db_manager():
    return DatabaseManager(":memory:")


@pytest.fixture
def store(db_manager):
    return MCPStore(db_manager)


def test_create_and_get(store):
    config = MCPConfig(
        name="test_mcp",
        description="测试 MCP",
        transport_type="stdio",
        command="python",
        enabled=True,
    )
    config_id = store.create(config)
    assert config_id > 0

    retrieved = store.get_by_name("test_mcp")
    assert retrieved is not None
    assert retrieved.name == "test_mcp"


def test_update(store):
    config = MCPConfig(
        name="test_mcp",
        description="原始描述",
        enabled=True,
    )
    config_id = store.create(config)
    config.id = config_id

    config.description = "更新后的描述"
    config.updated_at = "2026-04-07T12:00:00"
    store.update(config)

    retrieved = store.get_by_name("test_mcp")
    assert retrieved.description == "更新后的描述"


def test_delete(store):
    config = MCPConfig(name="test_mcp", enabled=True)
    config_id = store.create(config)

    result = store.delete(config_id)
    assert result == 1

    retrieved = store.get_by_name("test_mcp")
    assert retrieved is None


def test_set_enabled(store):
    config = MCPConfig(name="test_mcp", enabled=True)
    config_id = store.create(config)

    store.set_enabled(config_id, False)
    retrieved = store.get_by_name("test_mcp")
    assert not retrieved.enabled

    store.set_enabled(config_id, True)
    retrieved = store.get_by_name("test_mcp")
    assert retrieved.enabled


def test_get_enabled(store):
    enabled_config = MCPConfig(name="enabled_mcp", enabled=True)
    disabled_config = MCPConfig(name="disabled_mcp", enabled=False)

    store.create(enabled_config)
    store.create(disabled_config)

    enabled_list = store.get_enabled()
    assert len(enabled_list) == 1
    assert enabled_list[0].name == "enabled_mcp"
