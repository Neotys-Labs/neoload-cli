import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from collections import namedtuple
from contextlib import contextmanager
from urllib.parse import unquote, urlencode, urlparse

import requests

from neoload_cli_lib import cli_exception, config_global, jar_signature, paths, user_data

REQUIRED_JAVA_VERSION = 21
LEGACY_FALLBACK_VERSION = "2026.3.0"
LEGACY_FALLBACK_JAVA = 21
VERSION_JSON_ENTRY = "version.json"

CONFIG_KEY_VERSION = "checkvu.version"
CONFIG_KEY_JAVA_PATH = "checkvu.java.path"
JAVA_CONFIG_HINT = "neoload config set {0}=/absolute/path/to/java".format(CONFIG_KEY_JAVA_PATH)

SAAS_API_URL = "https://neoload-api.saas.neotys.com/"

# Public download goes through www.neotys.com/redirect.php (same contract as
# NeoLoad installer direct-download). CheckVU is not a CDN URL.
REDIRECT_BASE_URL = "https://www.neotys.com/redirect/redirect.php"
REDIRECT_PRODUCT = "checkvu"
REDIRECT_TARGET = "direct-download"
REDIRECT_LIST_VERSIONS_TARGET = "list-versions"
REDIRECT_FORMAT = "jar"
REDIRECT_VERSION = "latest"

# `os` query values match the CheckVU JAR filename suffixes.
OS_LINUX = "linux"
OS_LINUX_ARM64 = "linux-arm64"
OS_MAC = "mac"
OS_MAC_ARM64 = "mac_arm64"
OS_WIN32_X64 = "win32_x64"
SUPPORTED_OS = (OS_LINUX, OS_LINUX_ARM64, OS_MAC, OS_MAC_ARM64, OS_WIN32_X64)

CACHE_DIR_NAME = "checkvu"
FALLBACK_JAR_NAME = "checkvu.jar"

JarIdentity = namedtuple("JarIdentity", ["version", "java", "build"])

__java_version_pattern = re.compile(r'version "(\d+)(?:\.(\d+))?')
__content_disposition_filename = re.compile(
    r"filename\*?=(?:UTF-8\'\')?\"?([^\";]+)\"?", re.IGNORECASE)
__shipped_jar_version_pattern = re.compile(
    r"neoload-checkvu-cli-(\d+)\.(\d+)\.(\d+)-", re.IGNORECASE)
__legacy_jar_version_pattern = re.compile(r"checkvu_(\d+)_(\d+)_(\d+)_", re.IGNORECASE)
__exact_version_pattern = re.compile(r"^\d+\.\d+\.\d+$")
__release_line_pattern = re.compile(r"^\d+\.\d+$")
__arm_machines = ("arm64", "aarch64")
__x64_machines = ("x86_64", "amd64", "x64")


def get_cache_dir():
    return os.path.join(paths.get_config_dir(), CACHE_DIR_NAME)


def list_cached_jars(cache_dir=None):
    cache_dir = cache_dir or get_cache_dir()
    if not os.path.isdir(cache_dir):
        return []
    return [os.path.join(cache_dir, name) for name in sorted(os.listdir(cache_dir))
            if name.lower().endswith(".jar") and os.path.isfile(os.path.join(cache_dir, name))]


def get_cached_jar_path():
    jars = list_cached_jars()
    if len(jars) == 1:
        return jars[0]
    return None


def get_configured_version():
    value = config_global.get_attr(CONFIG_KEY_VERSION)
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def get_configured_java_path():
    value = config_global.get_attr(CONFIG_KEY_JAVA_PATH)
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def is_exact_version(spec):
    return bool(spec and __exact_version_pattern.match(spec))


def is_release_line(spec):
    return bool(spec and __release_line_pattern.match(spec))


def release_line_of(version):
    parts = str(version).split(".")
    if len(parts) >= 2:
        return "{0}.{1}".format(parts[0], parts[1])
    return str(version)


def _version_sort_key(version):
    parts = []
    for chunk in str(version).split("."):
        parts.append((0, int(chunk)) if chunk.isdigit() else (1, chunk))
    return tuple(parts)


def detect_os(system=None, machine=None):
    """Map the host OS/arch to one of the five CheckVU JAR platforms."""
    system = (system if system is not None else platform.system()).lower()
    machine = (machine if machine is not None else platform.machine()).lower()
    is_arm = machine in __arm_machines
    is_x64 = machine in __x64_machines

    if system == "linux":
        if is_arm:
            return OS_LINUX_ARM64
        if is_x64:
            return OS_LINUX
    elif system == "darwin":
        if is_arm:
            return OS_MAC_ARM64
        return OS_MAC
    elif system.startswith("win"):
        if is_arm:
            raise cli_exception.CliException(
                "CheckVU has no Windows ARM JAR. Supported platform: {0}.".format(OS_WIN32_X64))
        return OS_WIN32_X64

    raise cli_exception.CliException(
        "Unsupported platform for CheckVU: {0} ({1}). Supported os values: {2}.".format(
            system, machine, ", ".join(SUPPORTED_OS)))


def build_redirect_url(os_name=None, version=REDIRECT_VERSION):
    """Build the redirect.php URL for a CheckVU JAR of this platform."""
    if os_name is None:
        os_name = detect_os()
    query = urlencode([
        ("product", REDIRECT_PRODUCT),
        ("target", REDIRECT_TARGET),
        ("os", os_name),
        ("version", version),
        ("format", REDIRECT_FORMAT),
    ])
    return REDIRECT_BASE_URL + "?" + query


def build_list_versions_url():
    """Build the redirect.php URL returning the published CheckVU versions JSON."""
    query = urlencode([
        ("product", REDIRECT_PRODUCT),
        ("target", REDIRECT_LIST_VERSIONS_TARGET),
    ])
    return REDIRECT_BASE_URL + "?" + query


def fetch_version_catalog(ssl_cert=""):
    """Fetch {latest, versions} from redirect.php list-versions."""
    from neoload_cli_lib import tools

    url = build_list_versions_url()
    verify = tools.ssl_cert_to_verify(ssl_cert)
    try:
        response = requests.get(url, verify=verify, timeout=30)
        response.raise_for_status()
        payload = response.json()
    except Exception as err:
        raise cli_exception.CliException(
            "Failed to fetch CheckVU versions from '{0}':\n{1}".format(url, str(err)))

    if not isinstance(payload, dict):
        raise cli_exception.CliException(
            "Invalid CheckVU version list from '{0}': expected a JSON object.".format(url))

    latest = payload.get("latest")
    versions = payload.get("versions")
    if not isinstance(latest, str) or not latest.strip():
        raise cli_exception.CliException(
            "Invalid CheckVU version list from '{0}': missing 'latest'.".format(url))
    if not isinstance(versions, list) or not all(isinstance(v, str) and v.strip() for v in versions):
        raise cli_exception.CliException(
            "Invalid CheckVU version list from '{0}': invalid 'versions'.".format(url))

    return latest.strip(), [v.strip() for v in versions]


def resolve_catalog_version(requested, latest, versions):
    """Resolve 'latest', a release line ('2026.3'), or an exact key ('2026.3.0') against the catalog."""
    spec = requested.strip()
    if spec.lower() == "latest":
        return latest if latest in versions else None
    if spec in versions:
        return spec
    if is_release_line(spec):
        prefix = spec + "."
        matches = [v for v in versions if v.startswith(prefix)]
        if matches:
            return max(matches, key=_version_sort_key)
    return None


def read_jar_identity(jar_path):
    """Read version.json at the root of a CheckVU JAR.

    A missing version.json falls back to (2026.3.0, Java 21).
    A present but invalid or incomplete version.json raises CliException.
    """
    try:
        archive = zipfile.ZipFile(jar_path, "r")
    except (OSError, zipfile.BadZipFile) as err:
        raise cli_exception.CliException("'{0}' is not a readable CheckVU JAR: {1}".format(jar_path, err))

    with archive as jar:
        try:
            raw = jar.read(VERSION_JSON_ENTRY)
        except KeyError:
            return JarIdentity(version=LEGACY_FALLBACK_VERSION, java=LEGACY_FALLBACK_JAVA, build=None)

    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as err:
        raise cli_exception.CliException(
            "Invalid {0} in CheckVU JAR '{1}': {2}".format(VERSION_JSON_ENTRY, jar_path, err))

    if not isinstance(data, dict):
        raise cli_exception.CliException(
            "Invalid {0} in CheckVU JAR '{1}': expected a JSON object.".format(VERSION_JSON_ENTRY, jar_path))

    version = data.get("version")
    java_major = data.get("java")
    build = data.get("build")

    if not isinstance(version, str) or not version.strip():
        raise cli_exception.CliException(
            "Invalid {0} in CheckVU JAR '{1}': missing or invalid 'version'.".format(
                VERSION_JSON_ENTRY, jar_path))
    if isinstance(java_major, bool) or not isinstance(java_major, int) or java_major <= 0:
        raise cli_exception.CliException(
            "Invalid {0} in CheckVU JAR '{1}': missing or invalid 'java' major version.".format(
                VERSION_JSON_ENTRY, jar_path))

    return JarIdentity(version=version.strip(), java=java_major, build=str(build) if build is not None else None)


def version_from_filename(filename):
    """Read CheckVU version from a delivered JAR filename, if present."""
    base = os.path.basename(filename)
    for pattern in (__shipped_jar_version_pattern, __legacy_jar_version_pattern):
        match = pattern.search(base)
        if match:
            return "{0}.{1}.{2}".format(match.group(1), match.group(2), match.group(3))
    return None


def filename_from_response(response, fallback=FALLBACK_JAR_NAME):
    cd = response.headers.get("Content-Disposition") or ""
    match = __content_disposition_filename.search(cd)
    if match:
        name = os.path.basename(unquote(match.group(1).strip()))
        if name:
            return name
    path = urlparse(response.url).path
    name = os.path.basename(unquote(path))
    if name.lower().endswith(".jar"):
        return name
    return fallback


def resolve_java_with_source(java_option=None, required_major=REQUIRED_JAVA_VERSION):
    """Return (path, source) for a java executable.

    Order: --java > checkvu.java.path > JAVA_HOME/bin/java > java on PATH.
    """
    if java_option:
        return java_option, "option"

    configured = get_configured_java_path()
    if configured:
        return configured, "config"

    java_home = os.environ.get("JAVA_HOME")
    if java_home:
        candidate = os.path.join(java_home, "bin", "java.exe" if os.name == "nt" else "java")
        resolved = shutil.which(candidate) or (candidate if os.path.isfile(candidate) else None)
        if resolved:
            return resolved, "java_home"

    found = shutil.which("java")
    if found:
        return found, "path"

    raise cli_exception.CliException(
        "No Java runtime found. CheckVU requires Java {0}.\n"
        "Install a JDK {0} and configure it with:\n"
        "  {1}\n"
        "Or add it to your PATH, set JAVA_HOME, or pass --java <path-to-java>.".format(
            required_major, JAVA_CONFIG_HINT))


def resolve_java(java_option=None, required_major=REQUIRED_JAVA_VERSION):
    """Return the path to a usable java executable, raising if none is found."""
    executable, _ = resolve_java_with_source(java_option=java_option, required_major=required_major)
    return executable


def parse_java_major_version(version_output):
    """Extract the major Java version from `java -version` output, or None."""
    match = __java_version_pattern.search(version_output)
    if match is None:
        return None
    major = int(match.group(1))
    # Legacy versions 1.x -> x
    if major == 1 and match.group(2) is not None:
        return int(match.group(2))
    return major


def check_java_version(java, required_major=REQUIRED_JAVA_VERSION, from_config=False):
    """Runs `java -version` and enforces the required major version.
    `java -version` writes to stderr, so we merge stderr into stdout to capture it.
    """
    config_note = (
        "The saved {0} ('{1}') is not usable.\n".format(CONFIG_KEY_JAVA_PATH, java)
        if from_config else ""
    )
    try:
        completed = subprocess.run(
            [java, "-version"],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            universal_newlines=True)
    except OSError as err:
        raise cli_exception.CliException(
            "{0}Unable to run '{1}': {2}\n"
            "CheckVU requires Java {3}. Configure a JDK {3} with:\n"
            "  {4}\n"
            "Or pass --java <path-to-java>.".format(
                config_note, java, str(err), required_major, JAVA_CONFIG_HINT))

    output = completed.stdout or ""
    major = parse_java_major_version(output)
    if major is None:
        raise cli_exception.CliException(
            "{0}Could not determine the Java version from '{1} -version':\n{2}\n"
            "CheckVU requires Java {3}. Configure a JDK {3} with:\n"
            "  {4}".format(config_note, java, output.strip(), required_major, JAVA_CONFIG_HINT))
    if major != required_major:
        raise cli_exception.CliException(
            "{0}CheckVU requires Java {1}, but '{2}' reports major version {3}.\n"
            "Configure a JDK {1} with:\n"
            "  {4}\n"
            "Or pass --java <path-to-java>.".format(
                config_note, required_major, java, major, JAVA_CONFIG_HINT))
    return major


def is_url(spec):
    return spec is not None and "://" in spec


def verify_jar_signature(jar, java_executable, verify_signature=True):
    """Verify the Tricentis signature of a resolved JAR, or warn when skipped."""
    if verify_signature:
        jar_signature.verify_signed_by_tricentis(jar, java_executable)
    else:
        print("WARNING: running '{0}' without verifying its Tricentis signature.".format(jar),
              file=sys.stderr, flush=True)


def select_jar(engine_jar=None, version=None, ssl_cert=""):
    """Select or download the CheckVU JAR and return (jar_path, JarIdentity).

    Does not require a Java executable.
    """
    if engine_jar:
        if is_url(engine_jar):
            return download_jar_with_identity(engine_jar, ssl_cert=ssl_cert)
        if not os.path.isfile(engine_jar):
            raise cli_exception.CliException("CheckVU JAR not found at '{0}'.".format(engine_jar))
        return engine_jar, read_jar_identity(engine_jar)

    requested = version.strip() if isinstance(version, str) and version.strip() else get_configured_version()
    cached = get_cached_jar_path()
    cached_identity = read_jar_identity(cached) if cached else None

    if not requested:
        if cached:
            line = release_line_of(cached_identity.version)
            print(
                "WARNING: {0} is not configured; reusing cached CheckVU JAR {1} offline.\n"
                "Pin this release line with:\n"
                "  neoload config set {0}={2}".format(
                    CONFIG_KEY_VERSION, cached_identity.version, line),
                file=sys.stderr, flush=True)
            return cached, cached_identity

        try:
            latest, _ = fetch_version_catalog(ssl_cert=ssl_cert)
        except cli_exception.CliException as err:
            raise cli_exception.CliException(
                "No CheckVU version is configured and the list of published versions could not be reached:\n"
                "{0}\n"
                "Configure a release line (for example 2026.3) or latest:\n"
                "  neoload config set {1}=2026.3\n"
                "  neoload config set {1}=latest".format(err, CONFIG_KEY_VERSION))

        line = release_line_of(latest)
        raise cli_exception.CliException(
            "No CheckVU version is configured. Pin the NeoLoad release line matching your Load Generators:\n"
            "  neoload config set {0}={1}\n"
            "Cloud load generators track the current release and can use:\n"
            "  neoload config set {0}=latest".format(CONFIG_KEY_VERSION, line))

    if is_exact_version(requested) and cached and cached_identity.version == requested:
        return cached, cached_identity

    try:
        latest, versions = fetch_version_catalog(ssl_cert=ssl_cert)
    except cli_exception.CliException as err:
        if cached:
            print(
                "ERROR: could not check configured CheckVU release '{0}' ({1}).\n"
                "Continuing with cached CheckVU JAR {2}.".format(
                    requested, err, cached_identity.version),
                file=sys.stderr, flush=True)
            return cached, cached_identity
        raise cli_exception.CliException(
            "{0}\nNo cached JAR to fall back on. Provide one with --jar <path|url> "
            "for an air-gapped or hotfix run.".format(err))

    target_version = resolve_catalog_version(requested, latest, versions)
    if target_version is None:
        line = release_line_of(latest)
        raise cli_exception.CliException(
            "CheckVU version '{0}' is not published.\n"
            "Published versions: {1}\n"
            "Configure an available release line or exact version:\n"
            "  neoload config set {2}={3}".format(
                requested, ", ".join(versions), CONFIG_KEY_VERSION, line))

    if cached and cached_identity.version == target_version:
        return cached, cached_identity

    download_url = build_redirect_url(version=target_version)
    try:
        return download_jar_with_identity(download_url, ssl_cert=ssl_cert, expected_version=target_version)
    except cli_exception.CliException as err:
        if cached:
            raise
        raise cli_exception.CliException(
            "{0}\nNo cached JAR to fall back on. Provide one with --jar <path|url> "
            "for an air-gapped or hotfix run.".format(err))


def resolve_jar(engine_jar=None, ssl_cert="", java_executable=None, verify_signature=True, version=None):
    """Selects/downloads the CheckVU fat JAR and verifies its signature."""
    jar, _ = select_jar(engine_jar=engine_jar, version=version, ssl_cert=ssl_cert)
    verify_jar_signature(jar, java_executable, verify_signature=verify_signature)
    return jar


def _keep_only_jar(cache_dir, keep_path):
    keep_path = os.path.abspath(keep_path)
    for path in list_cached_jars(cache_dir):
        if os.path.abspath(path) != keep_path:
            os.remove(path)


def _is_jar_file(path):
    try:
        with open(path, "rb") as stream:
            return stream.read(2) == b"PK"
    except OSError:
        return False


def download_jar_with_identity(url, ssl_cert="", expected_version=None):
    """Download a CheckVU JAR, validate its version.json before replacing the cache, and keep one JAR."""
    from tqdm import tqdm
    from neoload_cli_lib import tools

    verify = tools.ssl_cert_to_verify(ssl_cert)
    cache_dir = get_cache_dir()
    os.makedirs(cache_dir, exist_ok=True)
    partial_destination = None
    print("Downloading CheckVU JAR from " + url + "\n", flush=True)
    try:
        with requests.get(url, stream=True, verify=verify, allow_redirects=True) as response:
            response.raise_for_status()
            filename = filename_from_response(response)
            destination = os.path.join(cache_dir, filename)

            total_bytes = int(response.headers.get("content-length", 0))
            progress_bar = None
            if tools.is_user_interactive():
                progress_bar = tqdm(desc=filename, total=total_bytes, unit="B",
                                    unit_scale=True, leave=False, dynamic_ncols=True)
            partial_destination = destination + ".part"
            with open(partial_destination, "wb") as stream:
                for chunk in response.iter_content(chunk_size=1024 * 64):
                    if chunk:
                        stream.write(chunk)
                        if progress_bar is not None:
                            progress_bar.update(len(chunk))
            if progress_bar is not None:
                progress_bar.close()

        if not _is_jar_file(partial_destination):
            raise cli_exception.CliException(
                "The CheckVU download from '{0}' did not return a JAR.".format(url))

        identity = read_jar_identity(partial_destination)
        if expected_version is not None and identity.version != expected_version:
            raise cli_exception.CliException(
                "Downloaded CheckVU JAR reports version '{0}', expected '{1}'. "
                "Keeping any previously cached JAR.".format(identity.version, expected_version))

        os.replace(partial_destination, destination)
        partial_destination = None
        _keep_only_jar(cache_dir, destination)
        return destination, identity
    except cli_exception.CliException:
        raise
    except Exception as err:
        raise cli_exception.CliException(
            "Failed to download the CheckVU JAR from '{0}':\n{1}".format(url, str(err)))
    finally:
        if partial_destination and os.path.isfile(partial_destination):
            os.remove(partial_destination)


def download_jar(url, ssl_cert="", expected_version=None):
    """Download a CheckVU JAR, follow redirects, and cache a single file."""
    destination, _ = download_jar_with_identity(url, ssl_cert=ssl_cert, expected_version=expected_version)
    return destination


def build_nlw_controller_properties(login_data):
    """Build the controller properties used by CheckVU to reach NeoLoad Web."""
    url = login_data.get_url()
    token = login_data.get_token()
    if url.rstrip("/") == SAAS_API_URL.rstrip("/"):
        # CheckVU treats only the US SaaS url as SaaS. The EU SaaS is still treated as on-premise by NeoLoad GUI.
        return {
            "neoload.web.deployment.type": "SAAS",
            "neoload.web.saas.secretToken": token,
        }
    return {
        "neoload.web.deployment.type": "ONPREMISE",
        "neoload.web.onpremise.url": url,
        "neoload.web.onpremise.secretToken": token,
    }


def _escape_property_value(value):
    return str(value).replace("\\", "\\\\").replace("\r", "\\r").replace("\n", "\\n")


@contextmanager
def prepare_controller_properties(controller_properties=None):
    """Merge saved NeoLoad Web login details into a temporary controller overlay.

    An explicit user overlay is copied first, then the current login values are
    appended so they take precedence. Without saved login data, the original
    overlay path is returned unchanged.
    """
    login_data = user_data.get_user_data(throw=False)
    if login_data is None:
        yield controller_properties
        return

    with tempfile.TemporaryDirectory(prefix="neoload-checkvu-") as temp_dir:
        generated_path = os.path.join(temp_dir, "controller.properties")
        if controller_properties:
            if not os.path.isfile(controller_properties):
                raise cli_exception.CliException(
                    "Controller properties file not found: " + controller_properties)
            shutil.copyfile(controller_properties, generated_path)

        has_existing_content = (
            os.path.isfile(generated_path) and os.path.getsize(generated_path) > 0
        )
        properties = build_nlw_controller_properties(login_data)
        with open(generated_path, "a", encoding="utf-8") as stream:
            if has_existing_content:
                stream.write("\n")
            stream.write("[Web]\n")
            for key, value in properties.items():
                stream.write("{0}={1}\n".format(key, _escape_property_value(value)))

        yield generated_path


# LOAD-39125: CheckVU CLI JVM flags. Passed on the java command line only — not JAVA_TOOL_OPTIONS
# (the Load Generator child process would inherit them).
CHECKVU_VM_OPTIONS = [
    "-XX:TieredStopAtLevel=1",
    "-Xms256m",
    "-Xmx512m",
    "-XX:+UseSerialGC",
    "-XX:+ExitOnOutOfMemoryError",
    # LOAD-41825 / CVE-2026-114938 (Java4Shell): disable HotSpot Base64 decode intrinsic
    "-XX:-UseBASE64Intrinsics",
]


def build_command(java, jar, project_file, user_path=None, play_think_time=False,
                  controller_properties=None, load_generator_properties=None,
                  app_proxy=None, app_proxy_username=None, app_proxy_bypass=None,
                  output=None, work_dir=None, keep_temp_work_dir=False):
    command = [java] + CHECKVU_VM_OPTIONS + ["-jar", jar]
    if user_path:
        command.extend(["--user-path", user_path])
    if play_think_time:
        command.append("--play-think-time")
    if controller_properties:
        command.extend(["--controller-properties", controller_properties])
    if load_generator_properties:
        command.extend(["--load-generator-properties", load_generator_properties])
    if app_proxy:
        command.extend(["--app-proxy", app_proxy])
    if app_proxy_username:
        command.extend(["--app-proxy-username", app_proxy_username])
    if app_proxy_bypass:
        command.extend(["--app-proxy-bypass", app_proxy_bypass])
    if output:
        command.extend(["--output", output])
    if work_dir:
        command.extend(["--work-dir", work_dir])
    if keep_temp_work_dir:
        command.append("--keep-temp-work-dir")
    command.append(project_file)
    return command


def run_checkvu(command):
    """Run the JAR, inheriting stdio so the CLI output is the JAR output, and return its exit code."""
    sys.stdout.flush()
    sys.stderr.flush()
    # Emptied so it cannot override CHECKVU_VM_OPTIONS nor reach the Load Generator child.
    env = dict(os.environ, JAVA_TOOL_OPTIONS="")
    try:
        completed = subprocess.run(command, stdout=sys.stdout, stderr=sys.stderr, stdin=sys.stdin, env=env)
    except OSError as err:
        raise cli_exception.CliException("Failed to run CheckVU: {0}".format(str(err)))
    return completed.returncode
