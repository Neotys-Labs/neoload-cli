import io
import json
import logging
import os
import zipfile
from unittest import mock

import pytest
from click.testing import CliRunner

from commands.checkvu import cli as checkvu
from neoload_cli_lib import checkvu_runner
import neoload_cli_lib.schema_validation as schema_validation


LINUX_JAR_NAME = "neoload-checkvu-cli-2026.3.0-linux.jar"
LINUX_31_JAR_NAME = "neoload-checkvu-cli-2026.3.1-linux.jar"
LINUX_40_JAR_NAME = "neoload-checkvu-cli-2026.4.0-linux.jar"
MAC_ARM64_JAR_NAME = "neoload-checkvu-cli-2026.3.0-mac_arm64.jar"
OLD_LINUX_JAR_NAME = "neoload-checkvu-cli-2026.2.0-linux.jar"
FILES_TRICENTIS_DOWNLOAD_URL = (
    "https://files.tricentis.com/index.php/s/oMXsYfIeE6tKOx3/download"
)
DEFAULT_IDENTITY = checkvu_runner.JarIdentity("2026.3.0", 21, None)


def _content_disposition(filename):
    return 'attachment; filename*=UTF-8\'\'{0}; filename="{0}"'.format(filename)


def _make_jar_bytes(version_json=None, raw_version_json=None):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("META-INF/MANIFEST.MF", "Manifest-Version: 1.0\n")
        if raw_version_json is not None:
            zf.writestr("version.json", raw_version_json)
        elif version_json is not None:
            zf.writestr("version.json", json.dumps(version_json))
    return buf.getvalue()


def _write_jar(path, version_json=None, raw_version_json=None):
    path.write_bytes(_make_jar_bytes(version_json=version_json, raw_version_json=raw_version_json))
    return path


class FakeJarResponse:
    def __init__(self, content=None, filename=LINUX_JAR_NAME,
                 url=None, status_code=200):
        self.content = _make_jar_bytes() if content is None else content
        self.status_code = status_code
        self.url = url or FILES_TRICENTIS_DOWNLOAD_URL
        self.headers = {
            "Content-Disposition": _content_disposition(filename),
            "content-length": str(len(self.content)),
        }
        self.iter_content_calls = 0

    def raise_for_status(self):
        if self.status_code >= 400:
            raise Exception("HTTP {0}".format(self.status_code))

    def iter_content(self, chunk_size=64):
        self.iter_content_calls += 1
        yield self.content

    def close(self):
        pass

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


def _java_jar(*rest):
    return ["java"] + checkvu_runner.CHECKVU_VM_OPTIONS + ["-jar"] + list(rest)


@pytest.fixture
def signature_checked():
    with mock.patch.object(checkvu_runner.jar_signature,
                           'verify_signed_by_tricentis') as verify:
        yield verify


class TestCheckvuRunner:
    @pytest.mark.parametrize("output,expected", [
        ('openjdk version "21.0.2" 2024-01-16', 21),
        ('java version "17.0.10" 2024-01-16 LTS', 17),
        ('openjdk version "1.8.0_402"', 8),
        ('something without a version', None),
    ])
    def test_parse_java_major_version(self, output, expected):
        assert checkvu_runner.parse_java_major_version(output) == expected

    def test_check_java_version_too_old(self):
        completed = mock.Mock(stdout='openjdk version "17.0.10" 2024-01-16 LTS')
        with mock.patch('subprocess.run', return_value=completed):
            with pytest.raises(checkvu_runner.cli_exception.CliException) as err:
                checkvu_runner.check_java_version("java")
        assert "requires Java 21" in str(err.value)
        assert checkvu_runner.JAVA_CONFIG_HINT in str(err.value)

    def test_check_java_version_too_recent(self):
        completed = mock.Mock(stdout='openjdk version "25" 2025-09-16')
        with mock.patch('subprocess.run', return_value=completed):
            with pytest.raises(checkvu_runner.cli_exception.CliException) as err:
                checkvu_runner.check_java_version("java")
        assert "requires Java 21" in str(err.value)
        assert "major version 25" in str(err.value)

    def test_check_java_version_names_saved_config_path_when_unusable(self):
        completed = mock.Mock(stdout='openjdk version "17.0.10" 2024-01-16 LTS')
        with mock.patch('subprocess.run', return_value=completed):
            with pytest.raises(checkvu_runner.cli_exception.CliException) as err:
                checkvu_runner.check_java_version("/saved/jdk17/bin/java", required_major=25, from_config=True)
        msg = str(err.value)
        assert "checkvu.java.path" in msg
        assert "not usable" in msg
        assert "requires Java 25" in msg
        assert checkvu_runner.JAVA_CONFIG_HINT in msg

    def test_check_java_version_ok(self):
        completed = mock.Mock(stdout='openjdk version "21.0.2" 2024-01-16')
        with mock.patch('subprocess.run', return_value=completed):
            assert checkvu_runner.check_java_version("java") == 21

    def test_resolve_java_prefers_option_then_config_then_java_home_then_path(self, tmp_path, monkeypatch):
        java_home_bin = tmp_path / "jdk-21" / "bin"
        java_home_bin.mkdir(parents=True)
        java_home_java = java_home_bin / ("java.exe" if os.name == "nt" else "java")
        java_home_java.write_text("")
        monkeypatch.setenv("JAVA_HOME", str(tmp_path / "jdk-21"))
        real_which = checkvu_runner.shutil.which

        def which(cmd, *args, **kwargs):
            return "/jdk-25/bin/java" if cmd == "java" else real_which(cmd, *args, **kwargs)

        with mock.patch.object(checkvu_runner.shutil, 'which', side_effect=which), \
                mock.patch.object(checkvu_runner, 'get_configured_java_path', return_value="/cfg/java"):
            assert checkvu_runner.resolve_java_with_source("/opt/java") == ("/opt/java", "option")
            assert checkvu_runner.resolve_java_with_source() == ("/cfg/java", "config")

        with mock.patch.object(checkvu_runner.shutil, 'which', side_effect=which), \
                mock.patch.object(checkvu_runner, 'get_configured_java_path', return_value=None):
            resolved, source = checkvu_runner.resolve_java_with_source()
        assert source == "java_home"
        assert os.path.normcase(resolved) == os.path.normcase(str(java_home_java))

    def test_resolve_java_missing_names_required_major_and_config_command(self, monkeypatch):
        monkeypatch.delenv("JAVA_HOME", raising=False)
        with mock.patch.object(checkvu_runner, 'get_configured_java_path', return_value=None), \
                mock.patch.object(checkvu_runner.shutil, 'which', return_value=None):
            with pytest.raises(checkvu_runner.cli_exception.CliException) as err:
                checkvu_runner.resolve_java_with_source(required_major=25)
        msg = str(err.value)
        assert "Java 25" in msg
        assert checkvu_runner.JAVA_CONFIG_HINT in msg

    def test_read_jar_identity_reads_valid_version_json(self, tmp_path):
        jar = _write_jar(tmp_path / "checkvu.jar", version_json={"version": "2026.3.1", "build": "12345", "java": 21})
        assert checkvu_runner.read_jar_identity(str(jar)) == checkvu_runner.JarIdentity("2026.3.1", 21, "12345")

    def test_read_jar_identity_allows_absent_build(self, tmp_path):
        jar = _write_jar(tmp_path / "checkvu.jar", version_json={"version": "2026.4.0", "java": 25})
        assert checkvu_runner.read_jar_identity(str(jar)) == checkvu_runner.JarIdentity("2026.4.0", 25, None)

    def test_read_jar_identity_falls_back_when_file_is_absent(self, tmp_path):
        jar = _write_jar(tmp_path / "legacy.jar")
        assert checkvu_runner.read_jar_identity(str(jar)) == checkvu_runner.JarIdentity("2026.3.0", 21, None)

    @pytest.mark.parametrize("raw", [
        "{not json",
        "[]",
        json.dumps({"java": 21}),
        json.dumps({"version": "2026.3.1"}),
        json.dumps({"version": "2026.3.1", "java": True}),
        json.dumps({"version": "2026.3.1", "java": "21"}),
    ])
    def test_read_jar_identity_rejects_invalid_version_json(self, tmp_path, raw):
        jar = _write_jar(tmp_path / "bad.jar", raw_version_json=raw)
        with pytest.raises(checkvu_runner.cli_exception.CliException) as err:
            checkvu_runner.read_jar_identity(str(jar))
        assert "version.json" in str(err.value)

    def test_build_list_versions_url(self):
        assert checkvu_runner.build_list_versions_url() == (
            "https://www.neotys.com/redirect/redirect.php?product=checkvu&target=list-versions"
        )

    def test_resolve_catalog_version(self):
        versions = ["2026.3.0", "2026.3.2", "2026.3.10", "2026.4.0"]
        assert checkvu_runner.resolve_catalog_version("latest", "2026.3.10", versions) == "2026.3.10"
        assert checkvu_runner.resolve_catalog_version("2026.3", "2026.3.10", versions) == "2026.3.10"
        assert checkvu_runner.resolve_catalog_version("2026.3.0", "2026.3.10", versions) == "2026.3.0"
        assert checkvu_runner.resolve_catalog_version("2026.4", "2026.3.10", versions) == "2026.4.0"
        assert checkvu_runner.resolve_catalog_version("2025.1", "2026.3.10", versions) is None

    def test_build_command(self):
        command = checkvu_runner.build_command("java", "checkvu.jar", "p.yaml",
                                               user_path="myUser")
        assert command == _java_jar("checkvu.jar", "--user-path", "myUser", "p.yaml")

    def test_build_command_play_think_time(self):
        command = checkvu_runner.build_command("java", "checkvu.jar", "p.yaml", play_think_time=True)
        assert command == _java_jar("checkvu.jar", "--play-think-time", "p.yaml")

    def test_build_command_minimal(self):
        command = checkvu_runner.build_command("java", "checkvu.jar", "p.yaml")
        assert command == _java_jar("checkvu.jar", "p.yaml")

    def test_build_nlw_controller_properties_for_saas(self):
        login_data = mock.Mock()
        login_data.get_url.return_value = "https://neoload-api.saas.neotys.com"
        login_data.get_token.return_value = "saas-token"

        properties = checkvu_runner.build_nlw_controller_properties(login_data)

        assert properties == {
            "neoload.web.deployment.type": "SAAS",
            "neoload.web.saas.secretToken": "saas-token",
        }

    def test_build_nlw_controller_properties_for_onpremise(self):
        login_data = mock.Mock()
        login_data.get_url.return_value = "https://nlw.company.test/"
        login_data.get_token.return_value = "onprem-token"

        properties = checkvu_runner.build_nlw_controller_properties(login_data)

        assert properties == {
            "neoload.web.deployment.type": "ONPREMISE",
            "neoload.web.onpremise.url": "https://nlw.company.test/",
            "neoload.web.onpremise.secretToken": "onprem-token",
        }

    def test_prepare_controller_properties_merges_overlay_and_cleans_up(self, tmp_path):
        existing = tmp_path / "controller.properties"
        existing.write_text("custom.property=value")
        login_data = mock.Mock()
        login_data.get_url.return_value = checkvu_runner.SAAS_API_URL
        login_data.get_token.return_value = "current-token"

        with mock.patch.object(checkvu_runner.user_data, "get_user_data",
                               return_value=login_data):
            with checkvu_runner.prepare_controller_properties(str(existing)) as generated:
                generated_path = generated
                with open(generated, encoding="utf-8") as stream:
                    content = stream.read()
                assert os.path.isfile(generated)

        assert content == (
            "custom.property=value\n"
            "[Web]\n"
            "neoload.web.deployment.type=SAAS\n"
            "neoload.web.saas.secretToken=current-token\n"
        )
        assert existing.read_text() == "custom.property=value"
        assert not os.path.exists(generated_path)

    def test_prepare_controller_properties_keeps_overlay_without_login(self, tmp_path):
        existing = tmp_path / "controller.properties"
        existing.write_text("custom.property=value")

        with mock.patch.object(checkvu_runner.user_data, "get_user_data",
                               return_value=None):
            with checkvu_runner.prepare_controller_properties(str(existing)) as resolved:
                assert resolved == str(existing)

        assert existing.is_file()

    def test_prepare_controller_properties_rejects_missing_overlay_when_logged_in(self):
        login_data = mock.Mock()
        login_data.get_url.return_value = checkvu_runner.SAAS_API_URL
        login_data.get_token.return_value = "token"

        with mock.patch.object(checkvu_runner.user_data, "get_user_data",
                               return_value=login_data):
            with pytest.raises(checkvu_runner.cli_exception.CliException) as err:
                with checkvu_runner.prepare_controller_properties("/does/not/exist.properties"):
                    pass

        assert "Controller properties file not found" in str(err.value)

    def test_build_command_overlays(self):
        command = checkvu_runner.build_command(
            "java", "checkvu.jar", "p.yaml",
            controller_properties="/tmp/ctrl.properties",
            load_generator_properties="/tmp/agent.properties",
        )
        assert command == _java_jar(
            "checkvu.jar",
            "--controller-properties", "/tmp/ctrl.properties",
            "--load-generator-properties", "/tmp/agent.properties",
            "p.yaml",
        )

    def test_build_command_proxy(self):
        command = checkvu_runner.build_command(
            "java", "checkvu.jar", "p.yaml",
            app_proxy="proxy.corp:8080",
            app_proxy_username="alice",
            app_proxy_bypass="localhost,internal",
        )
        assert command == _java_jar(
            "checkvu.jar",
            "--app-proxy", "proxy.corp:8080",
            "--app-proxy-username", "alice",
            "--app-proxy-bypass", "localhost,internal",
            "p.yaml",
        )

    def test_build_command_keep_temp_work_dir(self):
        command = checkvu_runner.build_command("java", "checkvu.jar", "p.yaml", keep_temp_work_dir=True)
        assert command == _java_jar("checkvu.jar", "--keep-temp-work-dir", "p.yaml")

    def test_build_command_work_dir(self):
        command = checkvu_runner.build_command("java", "checkvu.jar", "p.yaml", work_dir="/tmp/scratch")
        assert command == _java_jar("checkvu.jar", "--work-dir", "/tmp/scratch", "p.yaml")

    def test_build_command_output(self):
        command = checkvu_runner.build_command("java", "checkvu.jar", "p.yaml", output="/tmp/checkvu-out")
        assert command == _java_jar("checkvu.jar", "--output", "/tmp/checkvu-out", "p.yaml")

    def test_build_command_pins_jvm_options(self):
        command = checkvu_runner.build_command("java", "checkvu.jar", "p.yaml")
        assert command[:7] == [
            "java", "-XX:TieredStopAtLevel=1", "-Xms256m", "-Xmx512m", "-XX:+UseSerialGC",
            "-XX:+ExitOnOutOfMemoryError", "-XX:-UseBASE64Intrinsics",
        ]

    def test_run_checkvu_empties_java_tool_options(self):
        recorded = {}

        def fake_run(command, *args, **kwargs):
            recorded['env'] = kwargs.get('env')
            return mock.Mock(returncode=0)

        with mock.patch.dict(os.environ, {"JAVA_TOOL_OPTIONS": "-Xmx4g"}), \
                mock.patch('subprocess.run', side_effect=fake_run):
            assert checkvu_runner.run_checkvu(_java_jar("checkvu.jar", "p.yaml")) == 0
        assert recorded['env']["JAVA_TOOL_OPTIONS"] == ""

    @pytest.mark.parametrize("spec,expected", [
        ("https://example.com/checkvu.jar", True),
        ("http://example.com/checkvu.jar", True),
        ("/tmp/checkvu.jar", False),
        ("C:\\jars\\checkvu.jar", False),
        (None, False),
    ])
    def test_is_url(self, spec, expected):
        assert checkvu_runner.is_url(spec) == expected

    @pytest.mark.parametrize("system,machine,expected", [
        ("Linux", "x86_64", "linux"),
        ("Linux", "amd64", "linux"),
        ("Linux", "aarch64", "linux-arm64"),
        ("Linux", "arm64", "linux-arm64"),
        ("Darwin", "x86_64", "mac"),
        ("Darwin", "arm64", "mac_arm64"),
        ("Windows", "AMD64", "win32_x64"),
        ("Windows", "x86_64", "win32_x64"),
    ])
    def test_detect_os(self, system, machine, expected):
        assert checkvu_runner.detect_os(system, machine) == expected

    def test_detect_os_windows_arm_unsupported(self):
        with pytest.raises(checkvu_runner.cli_exception.CliException) as err:
            checkvu_runner.detect_os("Windows", "ARM64")
        assert "Windows ARM" in str(err.value)

    def test_detect_os_unknown_fails(self):
        with pytest.raises(checkvu_runner.cli_exception.CliException) as err:
            checkvu_runner.detect_os("SunOS", "sparc")
        assert "Unsupported platform" in str(err.value)

    def test_build_redirect_url(self):
        url = checkvu_runner.build_redirect_url("linux")
        assert url == (
            "https://www.neotys.com/redirect/redirect.php"
            "?product=checkvu&target=direct-download&os=linux&version=latest&format=jar"
        )

    def test_build_redirect_url_all_platforms(self):
        for os_name in checkvu_runner.SUPPORTED_OS:
            url = checkvu_runner.build_redirect_url(os_name)
            assert "product=checkvu" in url
            assert "target=direct-download" in url
            assert "os={0}".format(os_name) in url
            assert "version=latest" in url
            assert "format=jar" in url

    def test_version_from_filename(self):
        assert checkvu_runner.version_from_filename(LINUX_JAR_NAME) == "2026.3.0"
        assert checkvu_runner.version_from_filename(MAC_ARM64_JAR_NAME) == "2026.3.0"
        assert checkvu_runner.version_from_filename("checkvu_2026_3_0_linux.jar") == "2026.3.0"
        assert checkvu_runner.version_from_filename("neoload-checkvu-cli.jar") is None

    def test_filename_from_response_content_disposition(self):
        response = mock.Mock(
            headers={"Content-Disposition": _content_disposition(MAC_ARM64_JAR_NAME)},
            url="https://www.neotys.com/redirect/redirect.php?product=checkvu",
        )
        assert checkvu_runner.filename_from_response(response) == MAC_ARM64_JAR_NAME

    def test_filename_from_response_final_url(self):
        response = mock.Mock(
            headers={},
            url=FILES_TRICENTIS_DOWNLOAD_URL,
        )
        assert checkvu_runner.filename_from_response(response) == checkvu_runner.FALLBACK_JAR_NAME

    def test_select_jar_uses_explicit_local_path_without_version_resolution(self, tmp_path):
        jar = _write_jar(tmp_path / "checkvu.jar", version_json={"version": "2026.3.1", "java": 21})
        with mock.patch.object(checkvu_runner, "fetch_version_catalog") as fetch, \
                mock.patch.object(checkvu_runner, "download_jar_with_identity") as dl:
            path, identity = checkvu_runner.select_jar(engine_jar=str(jar))
        assert path == str(jar)
        assert identity.version == "2026.3.1"
        fetch.assert_not_called()
        dl.assert_not_called()

    def test_select_jar_explicit_local_path_missing_fails(self, tmp_path):
        missing = tmp_path / "missing.jar"
        with pytest.raises(checkvu_runner.cli_exception.CliException) as err:
            checkvu_runner.select_jar(engine_jar=str(missing))
        assert "not found" in str(err.value)

    def test_select_jar_downloads_explicit_url(self):
        with mock.patch.object(checkvu_runner, "download_jar_with_identity",
                               return_value=("downloaded.jar", DEFAULT_IDENTITY)) as dl:
            path, identity = checkvu_runner.select_jar(engine_jar="https://example.com/checkvu.jar")
        assert path == "downloaded.jar"
        assert identity == DEFAULT_IDENTITY
        dl.assert_called_once_with("https://example.com/checkvu.jar", ssl_cert="")

    def test_select_jar_unconfigured_empty_cache_stops_and_suggests_config(self):
        with mock.patch.object(checkvu_runner, "get_configured_version", return_value=None), \
                mock.patch.object(checkvu_runner, "get_cached_jar_path", return_value=None), \
                mock.patch.object(checkvu_runner, "fetch_version_catalog",
                                  return_value=("2026.3.1", ["2026.3.0", "2026.3.1"])), \
                mock.patch.object(checkvu_runner, "download_jar_with_identity") as dl:
            with pytest.raises(checkvu_runner.cli_exception.CliException) as err:
                checkvu_runner.select_jar()
        msg = str(err.value)
        assert "neoload config set checkvu.version=2026.3" in msg
        assert "checkvu.version=latest" in msg
        dl.assert_not_called()

    def test_select_jar_unconfigured_empty_cache_offline_suggests_2026_3_or_latest(self):
        with mock.patch.object(checkvu_runner, "get_configured_version", return_value=None), \
                mock.patch.object(checkvu_runner, "get_cached_jar_path", return_value=None), \
                mock.patch.object(checkvu_runner, "fetch_version_catalog",
                                  side_effect=checkvu_runner.cli_exception.CliException("offline")):
            with pytest.raises(checkvu_runner.cli_exception.CliException) as err:
                checkvu_runner.select_jar()
        msg = str(err.value)
        assert "2026.3" in msg
        assert "latest" in msg

    def test_select_jar_unconfigured_with_cached_jar_warns_and_reuses_offline(self, tmp_path, capsys):
        cached = _write_jar(tmp_path / LINUX_JAR_NAME)  # legacy JAR without version.json -> 2026.3.0
        with mock.patch.object(checkvu_runner, "get_configured_version", return_value=None), \
                mock.patch.object(checkvu_runner, "get_cached_jar_path", return_value=str(cached)), \
                mock.patch.object(checkvu_runner, "fetch_version_catalog") as fetch, \
                mock.patch.object(checkvu_runner, "download_jar_with_identity") as dl:
            path, identity = checkvu_runner.select_jar()
        assert path == str(cached)
        assert identity == DEFAULT_IDENTITY
        fetch.assert_not_called()
        dl.assert_not_called()
        stderr = capsys.readouterr().err
        assert "WARNING" in stderr
        assert "neoload config set checkvu.version=2026.3" in stderr

    def test_select_jar_exact_version_stays_offline_when_cached(self, tmp_path):
        cached = _write_jar(tmp_path / LINUX_JAR_NAME)  # no version.json -> 2026.3.0
        with mock.patch.object(checkvu_runner, "get_configured_version", return_value="2026.3.0"), \
                mock.patch.object(checkvu_runner, "get_cached_jar_path", return_value=str(cached)), \
                mock.patch.object(checkvu_runner, "fetch_version_catalog") as fetch, \
                mock.patch.object(checkvu_runner, "download_jar_with_identity") as dl:
            path, identity = checkvu_runner.select_jar()
        assert path == str(cached)
        assert identity.version == "2026.3.0"
        fetch.assert_not_called()
        dl.assert_not_called()

    def test_select_jar_release_line_downloads_newer_fix(self, tmp_path):
        cached = _write_jar(tmp_path / LINUX_JAR_NAME)  # 2026.3.0
        expected_url = checkvu_runner.build_redirect_url("linux", version="2026.3.1")
        new_identity = checkvu_runner.JarIdentity("2026.3.1", 21, "42")
        with mock.patch.object(checkvu_runner, "get_configured_version", return_value="2026.3"), \
                mock.patch.object(checkvu_runner, "get_cached_jar_path", return_value=str(cached)), \
                mock.patch.object(checkvu_runner, "detect_os", return_value="linux"), \
                mock.patch.object(checkvu_runner, "fetch_version_catalog",
                                  return_value=("2026.3.1", ["2026.3.0", "2026.3.1"])), \
                mock.patch.object(checkvu_runner, "download_jar_with_identity",
                                  return_value=(str(tmp_path / LINUX_31_JAR_NAME), new_identity)) as dl:
            path, identity = checkvu_runner.select_jar()
        assert path == str(tmp_path / LINUX_31_JAR_NAME)
        assert identity == new_identity
        dl.assert_called_once_with(expected_url, ssl_cert="", expected_version="2026.3.1")

    def test_select_jar_latest_follows_pointer_across_releases(self, tmp_path):
        cached = _write_jar(tmp_path / LINUX_31_JAR_NAME, version_json={"version": "2026.3.1", "java": 21})
        expected_url = checkvu_runner.build_redirect_url("linux", version="2026.4.0")
        new_identity = checkvu_runner.JarIdentity("2026.4.0", 25, "99")
        with mock.patch.object(checkvu_runner, "get_configured_version", return_value="latest"), \
                mock.patch.object(checkvu_runner, "get_cached_jar_path", return_value=str(cached)), \
                mock.patch.object(checkvu_runner, "detect_os", return_value="linux"), \
                mock.patch.object(checkvu_runner, "fetch_version_catalog",
                                  return_value=("2026.4.0", ["2026.3.0", "2026.3.1", "2026.4.0"])), \
                mock.patch.object(checkvu_runner, "download_jar_with_identity",
                                  return_value=(str(tmp_path / LINUX_40_JAR_NAME), new_identity)) as dl:
            path, identity = checkvu_runner.select_jar()
        assert path == str(tmp_path / LINUX_40_JAR_NAME)
        assert identity == new_identity
        dl.assert_called_once_with(expected_url, ssl_cert="", expected_version="2026.4.0")

    def test_select_jar_unknown_version_stops_without_running_cached_jar(self, tmp_path):
        cached = _write_jar(tmp_path / LINUX_JAR_NAME)
        with mock.patch.object(checkvu_runner, "get_configured_version", return_value="2025.1"), \
                mock.patch.object(checkvu_runner, "get_cached_jar_path", return_value=str(cached)), \
                mock.patch.object(checkvu_runner, "fetch_version_catalog",
                                  return_value=("2026.3.0", ["2026.3.0"])):
            with pytest.raises(checkvu_runner.cli_exception.CliException) as err:
                checkvu_runner.select_jar()
        msg = str(err.value)
        assert "2025.1" in msg
        assert "2026.3.0" in msg
        assert "neoload config set checkvu.version=2026.3" in msg

    def test_select_jar_offline_with_cached_jar_prints_error_and_continues(self, tmp_path, capsys):
        cached = _write_jar(tmp_path / LINUX_JAR_NAME)
        with mock.patch.object(checkvu_runner, "get_configured_version", return_value="2026.3"), \
                mock.patch.object(checkvu_runner, "get_cached_jar_path", return_value=str(cached)), \
                mock.patch.object(checkvu_runner, "fetch_version_catalog",
                                  side_effect=checkvu_runner.cli_exception.CliException("network down")):
            path, identity = checkvu_runner.select_jar()
        assert path == str(cached)
        assert identity.version == "2026.3.0"
        assert "ERROR" in capsys.readouterr().err

    def test_select_jar_download_failure_without_cache_mentions_jar_option(self):
        with mock.patch.object(checkvu_runner, "get_configured_version", return_value="2026.3"), \
                mock.patch.object(checkvu_runner, "get_cached_jar_path", return_value=None), \
                mock.patch.object(checkvu_runner, "detect_os", return_value="linux"), \
                mock.patch.object(checkvu_runner, "fetch_version_catalog",
                                  return_value=("2026.3.0", ["2026.3.0"])), \
                mock.patch.object(checkvu_runner, "download_jar_with_identity",
                                  side_effect=checkvu_runner.cli_exception.CliException(
                                      "Failed to download the CheckVU JAR from 'https://...': 403")):
            with pytest.raises(checkvu_runner.cli_exception.CliException) as err:
                checkvu_runner.select_jar()
        assert "--jar" in str(err.value)

    def test_cache_keeps_only_one_jar(self, tmp_path):
        old = _write_jar(tmp_path / OLD_LINUX_JAR_NAME)
        new_bytes = _make_jar_bytes(version_json={"version": "2026.3.1", "java": 21})
        response = FakeJarResponse(filename=LINUX_31_JAR_NAME, content=new_bytes)
        with mock.patch.object(checkvu_runner, "get_cache_dir", return_value=str(tmp_path)), \
                mock.patch.object(checkvu_runner.requests, "get", return_value=response):
            result, identity = checkvu_runner.download_jar_with_identity(
                "https://www.neotys.com/redirect/redirect.php?os=linux", expected_version="2026.3.1")
        assert result == str(tmp_path / LINUX_31_JAR_NAME)
        assert identity.version == "2026.3.1"
        assert not old.exists()
        assert [p.name for p in tmp_path.glob("*.jar")] == [LINUX_31_JAR_NAME]

    def test_download_version_mismatch_keeps_previous_cached_jar(self, tmp_path):
        old = _write_jar(tmp_path / LINUX_JAR_NAME)
        wrong_bytes = _make_jar_bytes(version_json={"version": "2026.3.0", "java": 21})
        response = FakeJarResponse(filename=LINUX_31_JAR_NAME, content=wrong_bytes)
        with mock.patch.object(checkvu_runner, "get_cache_dir", return_value=str(tmp_path)), \
                mock.patch.object(checkvu_runner.requests, "get", return_value=response):
            with pytest.raises(checkvu_runner.cli_exception.CliException) as err:
                checkvu_runner.download_jar_with_identity(
                    "https://www.neotys.com/redirect/redirect.php?os=linux", expected_version="2026.3.1")
        msg = str(err.value)
        assert "2026.3.0" in msg
        assert "2026.3.1" in msg
        assert old.exists()
        assert [p.name for p in tmp_path.glob("*.jar")] == [LINUX_JAR_NAME]

    def test_download_missing_version_json_matches_only_2026_3_0(self, tmp_path):
        legacy_bytes = _make_jar_bytes()  # no version.json
        response = FakeJarResponse(filename=LINUX_31_JAR_NAME, content=legacy_bytes)
        with mock.patch.object(checkvu_runner, "get_cache_dir", return_value=str(tmp_path)), \
                mock.patch.object(checkvu_runner.requests, "get", return_value=response):
            with pytest.raises(checkvu_runner.cli_exception.CliException) as err:
                checkvu_runner.download_jar_with_identity(
                    "https://www.neotys.com/redirect/redirect.php?os=linux", expected_version="2026.3.1")
        assert "2026.3.0" in str(err.value)
        assert "2026.3.1" in str(err.value)
        assert list(tmp_path.glob("*.jar")) == []

    def test_download_invalid_version_json_keeps_previous_cached_jar(self, tmp_path):
        old = _write_jar(tmp_path / LINUX_JAR_NAME)
        bad_bytes = _make_jar_bytes(raw_version_json="{broken")
        response = FakeJarResponse(filename=LINUX_31_JAR_NAME, content=bad_bytes)
        with mock.patch.object(checkvu_runner, "get_cache_dir", return_value=str(tmp_path)), \
                mock.patch.object(checkvu_runner.requests, "get", return_value=response):
            with pytest.raises(checkvu_runner.cli_exception.CliException) as err:
                checkvu_runner.download_jar_with_identity(
                    "https://www.neotys.com/redirect/redirect.php?os=linux", expected_version="2026.3.1")
        assert "version.json" in str(err.value)
        assert old.exists()
        assert [p.name for p in tmp_path.glob("*.jar")] == [LINUX_JAR_NAME]

    def test_download_rejects_non_jar_payload(self, tmp_path):
        response = FakeJarResponse(filename=LINUX_JAR_NAME, content=b"<html>nope</html>")
        with mock.patch.object(checkvu_runner, "get_cache_dir", return_value=str(tmp_path)), \
                mock.patch.object(checkvu_runner.requests, "get", return_value=response):
            with pytest.raises(checkvu_runner.cli_exception.CliException) as err:
                checkvu_runner.download_jar("https://www.neotys.com/redirect/redirect.php?os=linux")
        assert "did not return a JAR" in str(err.value)
        assert list(tmp_path.glob("*.jar")) == []

    def test_download_announces_the_url_before_fetching(self, tmp_path):
        url = "https://www.neotys.com/redirect/redirect.php?os=linux"
        response = FakeJarResponse()
        call_order = []

        def fake_get(*args, **kwargs):
            call_order.append("get")
            return response

        def fake_print(*args, **kwargs):
            call_order.append("print")
            assert "Downloading CheckVU JAR from " + url in args[0]
            assert kwargs.get("flush") is True

        with mock.patch.object(checkvu_runner, "get_cache_dir", return_value=str(tmp_path)), \
                mock.patch.object(checkvu_runner.requests, "get", side_effect=fake_get), \
                mock.patch("builtins.print", side_effect=fake_print):
            checkvu_runner.download_jar(url)
        assert call_order[:2] == ["print", "get"]

    def test_verify_jar_signature_checks_when_enabled(self, tmp_path, signature_checked):
        jar = _write_jar(tmp_path / "checkvu.jar")
        checkvu_runner.verify_jar_signature(str(jar), "java", verify_signature=True)
        signature_checked.assert_called_once_with(str(jar), "java")

    def test_verify_jar_signature_skips_when_disabled(self, tmp_path, signature_checked):
        jar = _write_jar(tmp_path / "checkvu.jar")
        checkvu_runner.verify_jar_signature(str(jar), "java", verify_signature=False)
        signature_checked.assert_not_called()


@pytest.mark.validation
class TestCheckvuCommand:
    @pytest.fixture(autouse=True)
    def no_saved_login(self):
        with mock.patch.object(checkvu_runner.user_data, "get_user_data",
                               return_value=None):
            yield

    def _yaml_file(self, tmp_path):
        p = tmp_path / "project.yaml"
        p.write_text("name: test")
        return str(p)

    def test_download_failure_is_reported(self, tmp_path):
        runner = CliRunner()
        project = self._yaml_file(tmp_path)
        with mock.patch.object(schema_validation, 'validate_path', return_value='Yaml file is valid.'), \
                mock.patch.object(checkvu_runner, 'get_configured_version', return_value="2026.3"), \
                mock.patch.object(checkvu_runner, 'get_cached_jar_path', return_value=None), \
                mock.patch.object(checkvu_runner, 'detect_os', return_value="linux"), \
                mock.patch.object(checkvu_runner, 'fetch_version_catalog',
                                  return_value=("2026.3.0", ["2026.3.0"])), \
                mock.patch.object(checkvu_runner, 'download_jar_with_identity',
                                  side_effect=checkvu_runner.cli_exception.CliException(
                                      "Failed to download the CheckVU JAR")):
            result = runner.invoke(checkvu, [project])
        assert result.exit_code == 1
        assert "Failed to download the CheckVU JAR" in result.output
        assert "--jar" in result.output

    def test_jar_is_selected_before_java_check_and_signature(self, tmp_path, signature_checked):
        runner = CliRunner()
        project = self._yaml_file(tmp_path)
        jar = _write_jar(tmp_path / "checkvu.jar", version_json={"version": "2026.4.0", "java": 25})
        completed = mock.Mock(stdout='openjdk version "21.0.2" 2024-01-16')
        with mock.patch.object(schema_validation, 'validate_path', return_value='Yaml file is valid.'), \
                mock.patch.object(checkvu_runner, 'select_jar',
                                  return_value=(str(jar), checkvu_runner.JarIdentity("2026.4.0", 25, None))) as sel, \
                mock.patch.object(checkvu_runner, 'resolve_java_with_source', return_value=("java", "path")), \
                mock.patch('subprocess.run', return_value=completed) as run_mock:
            result = runner.invoke(checkvu, [project, "--version", "2026.4"])
        assert result.exit_code == 1
        assert "requires Java 25" in result.output
        assert checkvu_runner.JAVA_CONFIG_HINT in result.output
        sel.assert_called_once_with(engine_jar=None, version="2026.4", ssl_cert="")
        assert run_mock.call_count == 1
        signature_checked.assert_not_called()

    def test_jar_option_skips_download(self, tmp_path, signature_checked):
        runner = CliRunner()
        project = self._yaml_file(tmp_path)
        jar = _write_jar(tmp_path / "patched.jar")
        recorded = {}

        def fake_run(command, *args, **kwargs):
            recorded['command'] = command
            return mock.Mock(returncode=0)

        with mock.patch.object(schema_validation, 'validate_path', return_value='Yaml file is valid.'), \
                mock.patch.object(checkvu_runner, 'resolve_java_with_source', return_value=("java", "path")), \
                mock.patch.object(checkvu_runner, 'check_java_version', return_value=21), \
                mock.patch.object(checkvu_runner, 'download_jar_with_identity') as dl, \
                mock.patch('subprocess.run', side_effect=fake_run):
            result = runner.invoke(checkvu, [project, "--jar", str(jar)])
        assert result.exit_code == 0
        dl.assert_not_called()
        signature_checked.assert_called_once_with(str(jar), "java")
        assert recorded['command'] == _java_jar(str(jar), project)

    def test_argv_assembly_and_exit_code(self, tmp_path, signature_checked):
        runner = CliRunner()
        project = self._yaml_file(tmp_path)
        recorded = {}

        def fake_run(command, *args, **kwargs):
            recorded['command'] = command
            return mock.Mock(returncode=0)

        with mock.patch.object(schema_validation, 'validate_path', return_value='Yaml file is valid.'), \
                mock.patch.object(checkvu_runner, 'select_jar', return_value=("checkvu.jar", DEFAULT_IDENTITY)), \
                mock.patch.object(checkvu_runner, 'resolve_java_with_source', return_value=("java", "path")), \
                mock.patch.object(checkvu_runner, 'check_java_version', return_value=21), \
                mock.patch('subprocess.run', side_effect=fake_run):
            result = runner.invoke(checkvu, [project])
        assert result.exit_code == 0
        assert recorded['command'] == _java_jar("checkvu.jar", project)

    def test_saved_saas_login_is_forwarded_in_temporary_controller_properties(self, tmp_path, signature_checked):
        runner = CliRunner()
        project = self._yaml_file(tmp_path)
        login_data = mock.Mock()
        login_data.get_url.return_value = checkvu_runner.SAAS_API_URL
        login_data.get_token.return_value = "secret-token"
        recorded = {}

        def fake_run(command, *args, **kwargs):
            recorded['command'] = command
            properties_index = command.index("--controller-properties") + 1
            recorded['properties_path'] = command[properties_index]
            with open(recorded['properties_path'], encoding="utf-8") as stream:
                recorded['properties'] = stream.read()
            return mock.Mock(returncode=0)

        with mock.patch.object(schema_validation, 'validate_path', return_value='Yaml file is valid.'), \
                mock.patch.object(checkvu_runner, 'select_jar', return_value=("checkvu.jar", DEFAULT_IDENTITY)), \
                mock.patch.object(checkvu_runner, 'resolve_java_with_source', return_value=("java", "path")), \
                mock.patch.object(checkvu_runner, 'check_java_version', return_value=21), \
                mock.patch.object(checkvu_runner.user_data, 'get_user_data',
                                  return_value=login_data), \
                mock.patch('subprocess.run', side_effect=fake_run):
            result = runner.invoke(checkvu, [project])

        assert result.exit_code == 0
        assert recorded['properties'] == (
            "[Web]\n"
            "neoload.web.deployment.type=SAAS\n"
            "neoload.web.saas.secretToken=secret-token\n"
        )
        assert "secret-token" not in " ".join(recorded['command'])
        assert not os.path.exists(recorded['properties_path'])

    def test_debug_logs_the_resolved_jar_path(self, tmp_path, caplog, signature_checked):
        runner = CliRunner()
        project = self._yaml_file(tmp_path)
        jar = os.path.abspath("checkvu.jar")
        with mock.patch.object(schema_validation, 'validate_path', return_value='Yaml file is valid.'), \
                mock.patch.object(checkvu_runner, 'select_jar', return_value=("checkvu.jar", DEFAULT_IDENTITY)), \
                mock.patch.object(checkvu_runner, 'resolve_java_with_source', return_value=("java", "path")), \
                mock.patch.object(checkvu_runner, 'check_java_version', return_value=21), \
                mock.patch('subprocess.run', return_value=mock.Mock(returncode=0)), \
                caplog.at_level(logging.DEBUG):
            result = runner.invoke(checkvu, [project])
        assert result.exit_code == 0
        assert any("Using CheckVU JAR at '{0}'".format(jar) in rec.getMessage()
                   for rec in caplog.records)

    def test_play_think_time_is_forwarded(self, tmp_path, signature_checked):
        runner = CliRunner()
        project = self._yaml_file(tmp_path)
        recorded = {}

        def fake_run(command, *args, **kwargs):
            recorded['command'] = command
            return mock.Mock(returncode=0)

        with mock.patch.object(schema_validation, 'validate_path', return_value='Yaml file is valid.'), \
                mock.patch.object(checkvu_runner, 'select_jar', return_value=("checkvu.jar", DEFAULT_IDENTITY)), \
                mock.patch.object(checkvu_runner, 'resolve_java_with_source', return_value=("java", "path")), \
                mock.patch.object(checkvu_runner, 'check_java_version', return_value=21), \
                mock.patch('subprocess.run', side_effect=fake_run):
            result = runner.invoke(checkvu, [project, "--play-think-time"])
        assert result.exit_code == 0
        assert recorded['command'] == _java_jar("checkvu.jar", "--play-think-time", project)

    def test_nonzero_exit_code(self, tmp_path, signature_checked):
        runner = CliRunner()
        project = self._yaml_file(tmp_path)
        with mock.patch.object(schema_validation, 'validate_path', return_value='Yaml file is valid.'), \
                mock.patch.object(checkvu_runner, 'select_jar', return_value=("checkvu.jar", DEFAULT_IDENTITY)), \
                mock.patch.object(checkvu_runner, 'resolve_java_with_source', return_value=("java", "path")), \
                mock.patch.object(checkvu_runner, 'check_java_version', return_value=21), \
                mock.patch('subprocess.run', return_value=mock.Mock(returncode=3)):
            result = runner.invoke(checkvu, [project])
        assert result.exit_code == 3

    @pytest.mark.datafiles('tests/neoload_projects/example_1/default.yaml')
    def test_validates_yaml_before_run(self, datafiles, signature_checked):
        runner = CliRunner()
        project = str(datafiles / 'default.yaml')
        with mock.patch.object(schema_validation, 'validate_path', return_value='Yaml file is valid.') as vp, \
                mock.patch.object(checkvu_runner, 'select_jar', return_value=("checkvu.jar", DEFAULT_IDENTITY)), \
                mock.patch.object(checkvu_runner, 'resolve_java_with_source', return_value=("java", "path")), \
                mock.patch.object(checkvu_runner, 'check_java_version', return_value=21), \
                mock.patch('subprocess.run', return_value=mock.Mock(returncode=0)):
            result = runner.invoke(checkvu, [project])
        assert result.exit_code == 0
        vp.assert_called_once()

    @pytest.mark.datafiles('tests/neoload_projects/example_1/default.yaml')
    def test_as_code_schema_overrides_default_schema(self, datafiles, signature_checked):
        runner = CliRunner()
        project = str(datafiles / 'default.yaml')
        with mock.patch.object(schema_validation, 'validate_path', return_value='Yaml file is valid.') as vp, \
                mock.patch.object(checkvu_runner, 'select_jar', return_value=("checkvu.jar", DEFAULT_IDENTITY)), \
                mock.patch.object(checkvu_runner, 'resolve_java_with_source', return_value=("java", "path")), \
                mock.patch.object(checkvu_runner, 'check_java_version', return_value=21), \
                mock.patch('subprocess.run', return_value=mock.Mock(returncode=0)):
            result = runner.invoke(checkvu, [project, "-s", "https://custom.example/schema.json"])
        assert result.exit_code == 0
        assert vp.call_args.args[1] == "https://custom.example/schema.json"
