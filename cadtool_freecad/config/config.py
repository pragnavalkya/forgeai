# cadtool_freecad/config/config.py
import tomllib
from pathlib import Path
from dataclasses import dataclass, field

@dataclass
class ProviderConfig:
    name: str = "claude"
    api_key: str = ""
    model: str = "claude-sonnet-4-6"
    base_url: str = ""
    context_limit: int = 100_000

@dataclass
class AppConfig:
    provider: ProviderConfig = field(default_factory=ProviderConfig)

def load_config() -> AppConfig:
    config_path = Path.home() / ".cadtool" / "config.toml"
    if not config_path.exists():
        return AppConfig()
    with open(config_path, "rb") as f:
        data = tomllib.load(f)
    p = data.get("provider", {})
    return AppConfig(
        provider=ProviderConfig(
            name=p.get("name", "claude"),
            api_key=p.get("api_key", ""),
            model=p.get("model", "claude-sonnet-4-6"),
            base_url=p.get("base_url", ""),
            context_limit=p.get("context_limit", 100_000),
        )
    )
