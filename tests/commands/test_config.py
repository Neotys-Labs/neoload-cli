from click.testing import CliRunner

from commands.config import cli as config
from neoload_cli_lib.config_global import __config_file
import os


def test_config_basic():
    if os.path.exists(__config_file):
        os.unlink(__config_file)

    runner = CliRunner()
    result = runner.invoke(config, ["set", "toto=titi"])
    assert result.exit_code == 0

    result = runner.invoke(config, ["set", "test=y"])
    assert result.exit_code == 0

    result = runner.invoke(config, ["ls"])
    assert result.exit_code == 0
    assert 'toto = titi' in result.output
    assert 'test = True' in result.output

    result = runner.invoke(config, ["set", "toto="])
    assert result.exit_code == 0

    result = runner.invoke(config, ["ls"])
    assert result.exit_code == 0
    assert 'toto' not in result.output
    assert 'test = True' in result.output

    os.unlink(__config_file)


def test_config_keeps_checkvu_version_and_java_path_as_strings():
    if os.path.exists(__config_file):
        os.unlink(__config_file)

    runner = CliRunner()
    assert runner.invoke(config, ["set", "checkvu.version=2026.10"]).exit_code == 0
    assert runner.invoke(config, ["set", "checkvu.java.path=/opt/jdk-21/bin/java"]).exit_code == 0

    from neoload_cli_lib import config_global
    assert config_global.get_attr("checkvu.version") == "2026.10"
    assert isinstance(config_global.get_attr("checkvu.version"), str)
    assert config_global.get_attr("checkvu.java.path") == "/opt/jdk-21/bin/java"

    assert runner.invoke(config, ["set", "checkvu.version="]).exit_code == 0
    assert config_global.get_attr("checkvu.version") is None

    config_global.set_attr("checkvu.version", "  2026.3  ")
    assert config_global.get_non_empty_str("checkvu.version") == "2026.3"
    config_global.set_attr("checkvu.version", "   ")
    assert config_global.get_non_empty_str("checkvu.version") is None
    assert config_global.get_non_empty_str("missing.key", "fallback") == "fallback"

    os.unlink(__config_file)

