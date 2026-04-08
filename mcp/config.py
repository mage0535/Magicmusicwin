from dataclasses import dataclass
from typing import Optional


@dataclass
class MCPConfig:
    id: Optional[int] = None
    name: str = ""
    description: str = ""
    transport_type: str = "stdio"
    command: str = ""
    args: str = "[]"
    url: str = ""
    headers: str = "{}"
    env_vars: str = "{}"
    is_default: bool = False
    enabled: bool = True
    created_at: str = ""
    updated_at: str = ""
