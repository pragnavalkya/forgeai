# tests/unit/test_config.py
import tomllib
from pathlib import Path
from unittest.mock import patch, mock_open
from cadtool_freecad.config.config import load_config, AppConfig, ProviderConfig

def test_load_config_returns_default_when_no_file():
    with patch("pathlib.Path.exists", return_value=False):
        config = load_config()
    assert isinstance(config, AppConfig)
    assert config.provider.name == "claude"
    assert config.provider.model == "claude-sonnet-4-6"

def test_load_config_reads_toml():
    toml_content = b'[provider]\nname = "openai"\nmodel = "gpt-4o"\napi_key = "sk-test"'
    with patch("pathlib.Path.exists", return_value=True):
        with patch("builtins.open", mock_open(read_data=toml_content)):
            config = load_config()
    assert config.provider.name == "openai"
    assert config.provider.model == "gpt-4o"
    assert config.provider.api_key == "sk-test"

def test_provider_config_default_context_limit():
    cfg = ProviderConfig(name="claude")
    assert cfg.context_limit == 100_000
