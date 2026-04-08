import pytest
from mcp.client import StdioMCPClient, HTTPMCPClient


@pytest.fixture
def stdio_config():
    return {
        "command": "python",
        "args": '["-m", "http.server", "8080"]',
        "env_vars": "{}",
    }


@pytest.fixture
def http_config():
    return {
        "url": "http://localhost:8080/mcp",
        "headers": "{}",
    }


def test_stdio_client_creation(stdio_config):
    client = StdioMCPClient("test", stdio_config)
    assert client.name == "test"
    assert client.config["command"] == "python"


def test_http_client_creation(http_config):
    client = HTTPMCPClient("test", http_config)
    assert client.name == "test"
    assert client._url == "http://localhost:8080/mcp"
