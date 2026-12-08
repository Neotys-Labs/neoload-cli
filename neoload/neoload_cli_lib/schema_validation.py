import json
from json import JSONDecodeError

import jsonschema
import regex as _regex
import requests
import yaml
from yaml.scanner import ScannerError

from neoload_cli_lib import cli_exception, bad_as_code_exception, schema_error_report
from neoload_cli_lib.user_data import update_schema, get_yaml_schema, get_yaml_schema_etag, tools, __yaml_schema_file

import logging
import hashlib
import os
import  gitignorefile
from neoload_cli_lib.neoLoad_project import is_not_to_be_included

YAML_NOT_CONFIRM_MESSAGE = "YAML does not confirm to NeoLoad DSL schema"
__models_raw_root = "https://raw.githubusercontent.com/Neotys-Labs/neoload-models/v3"
__compatibility_url = __models_raw_root + "/schemas/compatibility.json"
__default_schema_version = "3.0"
__models_url_outdated_warning = "Is this CLI up to date? Make sure it is with: pip install -U neoload"

_MERGED_ARRAY_FIELDS = ['sla_profiles', 'variables', 'servers', 'user_paths', 'populations', 'scenarios', 'frameworks']
_MERGED_SPECIAL_FIELDS = set(_MERGED_ARRAY_FIELDS) | {'project_settings', 'name', 'includes', 'schemaVersion'}


def parse_yaml_file(file_path):
    try:
        yaml_content = open(file_path, encoding='utf-8')
    except Exception as err:
        raise cli_exception.CliException('Unable to open file %s:\n%s' % (file_path, str(err)))

    try:
        yaml_as_object = yaml.load(yaml_content, yaml.FullLoader)
        if yaml_as_object is None:
            raise cli_exception.CliException('Empty file: ' + str(file_path))
    except ScannerError as err:
        raise cli_exception.CliException('This is not a valid yaml file [{}] :\n{}'.format(file_path, err))

    return yaml_as_object


def merge_projects(projects):
    merged = {}
    for field in _MERGED_ARRAY_FIELDS:
        items = [item for project in projects for item in project.get(field, [])]
        if items:
            merged[field] = items

    project_settings = {}
    for project in projects:
        project_settings.update(project.get('project_settings', {}))
    if project_settings:
        merged['project_settings'] = project_settings

    for project in projects:
        if project.get('name'):
            merged['name'] = project['name']

    for project in projects:
        if 'schemaVersion' in project and project.get('schemaVersion') is not None:
            merged['schemaVersion'] = project['schemaVersion']

    # Carry over any other/unrecognized top-level key too, so genuinely
    # invalid content isn't silently dropped by the merge instead of being
    # caught by the schema (e.g. root "additionalProperties: false").
    for project in projects:
        for key, value in project.items():
            if key not in _MERGED_SPECIAL_FIELDS:
                merged[key] = value

    return merged


def resolve_includes_recursively(entry_file_path, project_root=None, _ancestors=None, _paths=None, _resolved_once=None):
    entry_file_path = os.path.abspath(entry_file_path)
    if project_root is None:
        project_root = os.path.dirname(entry_file_path)
    # Files already pulled into this resolution, shared across the whole
    # include tree: a file reachable through several different branches
    # (a -> b -> d and a -> c -> d) must contribute its content exactly once.
    if _resolved_once is None:
        _resolved_once = set()
    # Chain of files currently being resolved, i.e. only this branch's
    # ancestors - so a file being reachable twice is fine, while a file
    # including one of its own ancestors is a real cycle.
    if _ancestors is None:
        _ancestors = frozenset()

    if entry_file_path in _ancestors:
        raise cli_exception.CliException('Infinite loop detected in includes for as code file: %s' % entry_file_path)
    if entry_file_path in _resolved_once:
        return []
    _resolved_once.add(entry_file_path)

    doc = parse_yaml_file(entry_file_path)
    resolved = []
    for include in doc.get('includes', []):
        include_path = include if os.path.isabs(include) else os.path.join(project_root, include)
        if not include_path.lower().endswith(('.yaml', '.yml')):
            raise cli_exception.CliException(
                "The 'includes' field accepts only the following file extensions: 'yaml' or 'yml': %s" % include_path)
        if not os.path.exists(include_path):
            raise cli_exception.CliException('As code file not found: %s' % include_path)
        resolved.extend(resolve_includes_recursively(include_path, project_root, _ancestors | {entry_file_path}, _paths,
                                        _resolved_once))
    resolved.append(doc)
    if _paths is not None:
        _paths.append(entry_file_path)
    return resolved


def resolve_and_merge_project(entry_file_path):
    paths = []
    includes = resolve_includes_recursively(entry_file_path, _paths=paths)
    logging.debug("Resolved includes for %s:\n%s" % (
        entry_file_path, "\n".join("  - %s" % p for p in paths)))
    _warn_if_several_schema_versions_in_projects(paths, includes)
    return merge_projects(includes)


def normalize_schema_version(value):
    """Return the schemaVersion contract as a string. Absent values default to 3.0."""
    if value is None or value == '':
        return __default_schema_version
    if isinstance(value, bool):
        raise cli_exception.CliException('Invalid schemaVersion: %s' % value)
    if isinstance(value, int):
        return '%s.0' % value
    if isinstance(value, float):
        if value == int(value):
            return '%s.0' % int(value)
        return str(value)
    return str(value).strip()


def schema_url_for_version(version):
    return '%s/schemas/v%s/as-code.schema.json' % (__models_raw_root, version)


# Fixed on purpose: compatibility.json lists schemas that are not released yet.
# When 3.2 is released, add a 3.1 message here instead of reading that file.
_SCHEMA_3_0_UPGRADE_NOTICE = (
    "WARNING: You are using NeoLoad DSL schema version 3.0; however, version 3.1 is available.\n"
    "You should consider upgrading by setting `schemaVersion: 3.1` at the top of your YAML file "
    "to use the latest version."
)


def validation_message(versions, is_valid, is_directory=False, detail=None):
    """Result text for one validation, including the schema version and the 3.0 upgrade hint."""
    if isinstance(versions, str):
        versions = [versions]
    if len(versions) == 1:
        version_label = 'NeoLoad DSL schema version %s' % versions[0]
    else:
        version_label = 'NeoLoad DSL schema versions %s' % ', '.join(versions)

    if not is_valid:
        message = '%s version %s.' % (YAML_NOT_CONFIRM_MESSAGE, versions[0])
    elif is_directory:
        message = 'All yaml files underneath the path provided are valid against %s.' % version_label
    else:
        message = 'Yaml file is valid against %s.' % version_label
    if detail:
        message += '\n' + detail
    # Only 3.0 has a released successor to point at.
    if '3.0' in versions:
        message += '\n\n' + _SCHEMA_3_0_UPGRADE_NOTICE
    return message


def _warn_if_several_schema_versions_in_projects(paths, projects):
    """Log one warning per yaml file whose explicit schemaVersion disagrees with an earlier file.

    Files that omit schemaVersion are ignored. The root file is included, not only its includes.
    """
    chosen_version = None
    for path, project in zip(paths, projects):
        raw = project.get('schemaVersion') if isinstance(project, dict) else None
        if raw is None or raw == '':
            continue
        try:
            version = normalize_schema_version(raw)
        except cli_exception.CliException:
            continue
        if chosen_version is not None and version != chosen_version:
            logging.warning(
                '%s declares schemaVersion %s, different from %s. '
                'This is not recommended, please set the same schemaVersion in all yaml files.'
                % (path, version, chosen_version))
        chosen_version = version


def _warn_if_several_schema_versions(versions):
    if len(versions) > 1:
        logging.warning(
            'Multiple as-code schema versions were found (%s). '
            'This is not recommended, please set the same schemaVersion in all yaml files.'
            % ', '.join(versions))


def load_supported_schema_versions(ssl_cert=''):
    """Supported versions are the keys of neoload-models schemas/compatibility.json (v3)."""
    compatibility_json, _etag, _not_modified = get_network_schema_by_spec(__compatibility_url, ssl_cert)
    if compatibility_json is None:
        raise cli_exception.CliException(
            'Could not load schema compatibility matrix from %s' % __compatibility_url)
    try:
        compatibility = json.loads(compatibility_json)
    except JSONDecodeError as err:
        raise cli_exception.CliException(
            'Invalid schema compatibility matrix at %s:\n%s' % (__compatibility_url, err))
    if not isinstance(compatibility, dict) or not compatibility:
        raise cli_exception.CliException(
            'Schema compatibility matrix at %s does not list any versions.' % __compatibility_url)
    return compatibility


def resolve_schema_spec(project_object, schema_spec=None, ssl_cert=''):
    """Pick the GitHub schema URL from schemaVersion, unless the caller overrode it.

    The returned version is always the normalized schemaVersion (3.0 when absent).
    """
    version = normalize_schema_version((project_object or {}).get('schemaVersion'))
    if schema_spec is not None:
        return schema_spec, version
    compatibility = load_supported_schema_versions(ssl_cert)
    if version not in compatibility:
        supported = ', '.join(sorted(compatibility.keys()))
        raise cli_exception.CliException(
            'Unsupported schemaVersion "%s". Supported versions: %s' % (version, supported))
    return schema_url_for_version(version), version


def validate_project_object(project_object, schema_spec, ssl_cert='', check_schema=True, label=None):
    """Validate project_object. Returns the schema version it was validated against."""
    # A caller-supplied schema must not be stored under the versioned cache key.
    explicit_schema = schema_spec is not None
    schema_spec, used_version = resolve_schema_spec(project_object, schema_spec, ssl_cert)
    schema_key = None if explicit_schema else used_version
    json_schema = init_yaml_schema_with_checks(schema_spec, ssl_cert, check_schema, schema_key=schema_key)
    try:
        schema_as_object = json.loads(json_schema)
    except JSONDecodeError as err:
        raise bad_as_code_exception.BadAsCodeSchemaException(
            'This is not a valid json schema [{}] :\n{}'.format(schema_spec, err))

    validator_cls = jsonschema.validators.validator_for(schema_as_object, jsonschema.validators.Draft7Validator)
    logging.debug("Using JSON-Schema validator: %s" % validator_cls.__name__)

    def _unicode_pattern(validator, pattern, instance, schema):
        if not isinstance(instance, str):
            return
        if not _regex.search(pattern, instance):
            yield jsonschema.ValidationError(f"{instance!r} does not match {pattern!r}")

    validator_cls = jsonschema.validators.extend(validator_cls, validators={"pattern": _unicode_pattern})
    v = validator_cls(schema_as_object)
    try:
        v.validate(project_object)
    except jsonschema.SchemaError as err:
        raise cli_exception.CliException('This is not a valid json schema:\n%s' % str(err))
    except jsonschema.ValidationError:
        errors = list(v.iter_errors(project_object))
        logging.debug("Raw validation errors:\n%s" % "\n".join(map(str, errors)))
        report = schema_error_report.format_errors(errors, project_object)
        detail = ("in %s\n" % label if label else "") + report
        raise cli_exception.CliException(validation_message(used_version, is_valid=False, detail=detail) + "\n")
    return used_version


def validate_yaml(yaml_file_path, schema_spec, ssl_cert='', check_schema=True):
    # Resolve and merge "includes:" into one complete in-memory project before
    # validating, instead of validating this file in isolation.
    merged_project = resolve_and_merge_project(yaml_file_path)
    return validate_project_object(merged_project, schema_spec, ssl_cert, check_schema, label="file %s" % yaml_file_path)


def validate_yaml_dir(path, schema_spec, ssl_cert='',continue_on_error=True):
    ignore_file = os.path.join(path, '.nlignore')
    nl_ignore_matcher =  gitignorefile.parse(ignore_file) if os.path.exists(ignore_file) else None
    extensions = ['yml','yaml']

    all_files = []
    for root, dirs, files in os.walk(path):
        # Never descend into hidden directories (.git, .github, .idea, ...) -
        # they're tooling/CI config, never as-code project content.
        dirs[:] = [d for d in dirs if not d.startswith('.')]
        for file in files:
            file_path = os.path.abspath(os.path.join(root, file))
            if any(file_path.endswith("." + ext) for ext in extensions) and not is_not_to_be_included(file_path, nl_ignore_matcher):
                all_files.append(file_path)

    for file_path in all_files:
        logging.debug("file_path: {}".format(file_path))

    # A file is a fragment (not a standalone root project) if it gets pulled
    # in by another file's "includes:" tree. The only correct way to tell is
    # to actually resolve includes from every candidate as if it were a root -
    # "includes:" paths are always relative to the resolving entry file's own
    # directory (matching resolve_includes()/neoload-legacy semantics), not
    # necessarily the fragment's own directory, so a nested fragment's own
    # "includes:" can only be followed correctly from its true root. Whatever
    # a candidate's resolution successfully sweeps in is marked as referenced;
    # candidates that fail to resolve on their own (e.g. because they're a
    # fragment whose includes only make sense from an ancestor's directory)
    # simply contribute nothing here - any genuine parse/include errors still
    # surface later when the real root is validated.
    referenced = set()
    any_errs = False
    for file_path in all_files:
        try:
            resolved_paths = []
            resolve_includes_recursively(file_path, _paths=resolved_paths)
        except cli_exception.CliException:
            continue
        referenced.update(p for p in resolved_paths if p != file_path)

    root_files = sorted(f for f in all_files if f not in referenced)

    if not root_files:
        raise cli_exception.CliException(
            'No root as-code project file found underneath %s (every yaml/yml/json file found is referenced as an include).' % path)

    versions = []
    for file_path in root_files:
        logging.debug("Validating root project file: %s" % file_path)
        try:
            version = validate_yaml(file_path, schema_spec, ssl_cert, check_schema=True)
            if version not in versions:
                versions.append(version)
        except Exception as err:
            any_errs = True
            # A schema-related failure always aborts immediately with its own
            # message, instead of being logged-and-continued like a regular
            # per-project validation failure.
            if continue_on_error and not isinstance(err, bad_as_code_exception.BadAsCodeSchemaException):
                logging.error(str(err) + "\n")
            else:
                raise err

    if any_errs:
        raise ValueError('One or more errors in files underneath this directory.')
    return versions


def init_yaml_schema_with_checks(schema_spec, ssl_cert='', check_schema=True, schema_key=None):
    json_schema = get_yaml_schema(False, schema_key=schema_key)
    if json_schema is not None:
        cached_etag = get_yaml_schema_etag(schema_key=schema_key)
        if cached_etag:
            logging.info('Loaded schema and ETag from disk cache.')
        else:
            logging.info('Loaded schema from disk cache (no ETag).')
        logging.debug("Cached schema %s chars, etag=%s" % (len(json_schema), cached_etag or "none"))
    else:
        logging.warning('No prior cached schema on disk.')

    if not check_schema:
        return json_schema

    logging.debug("Checking schema source for changes %s" %schema_spec)

    try:
        if is_network_spec(schema_spec):
            cached_etag = get_yaml_schema_etag(schema_key=schema_key) if json_schema is not None else None
            json_schema_spec, response_etag, not_modified = get_network_schema_by_spec(schema_spec, ssl_cert, cached_etag)
            if not_modified:
                logging.debug(
                    'Remote schema unchanged since last download (ETag match) - using cached schema at %s',
                    __yaml_schema_file)
            elif json_schema_spec is not None:
                logging.debug("Retrieved remote schema %s chars, etag=%s" % (len(json_schema_spec), response_etag or "none"))
                if response_etag:
                    logging.info('Cached schema and ETag updated from remote source.')
                else:
                    logging.info('Cached schema updated from remote source (no ETag).')
                json_schema = json_schema_spec
                update_schema(json_schema_spec, response_etag, schema_key=schema_key)
            else:
                json_schema = None
        else:
            json_schema_spec = get_json_schema_by_spec(schema_spec, ssl_cert)
            if json_schema_spec is not None:
                logging.debug("Retrieved remote schema %s" %len(json_schema_spec))

            logging.info('Comparing cached schema to remote schema')
            hash_disk = "" if json_schema is None else hashlib.sha256(json_schema.encode()).hexdigest()
            hash_spec = "" if json_schema_spec is None else hashlib.sha256(json_schema_spec.encode()).hexdigest()
            if hash_disk != hash_spec:
                logging.info('Cached schema differs from source!')
                json_schema = json_schema_spec
                update_schema(json_schema_spec, schema_key=schema_key)
            else:
                logging.info('No differences between cached and remote schema.')
    except Exception as err:
        logging.warning('Could not update schema cache {}\n{}'.format(schema_spec,err))

    if json_schema is None:
        raise bad_as_code_exception.BadAsCodeSchemaException('Could not obtain schema definition therefore could not validate this schema.')

    return json_schema


def is_network_spec(schema_spec):
    return type(schema_spec).__name__ != 'LocalPath' and '://' in str(schema_spec)


def _is_builtin_models_url(url):
    return str(url).startswith(__models_raw_root)


def get_network_schema_by_spec(schema_spec, ssl_cert, cached_etag=None):
    headers = {'If-None-Match': cached_etag} if cached_etag else {}
    if cached_etag:
        logging.info('Checking for schema updates (ETag) from network source %s' % schema_spec)
    else:
        logging.info('Downloading schema from network source %s' % schema_spec)
    try:
        response = requests.get(schema_spec, headers=headers, verify=tools.ssl_cert_to_verify(ssl_cert))
    except Exception as err:
        logging.warning('Could not obtain source schema %s: %s' % (schema_spec, err))
        if _is_builtin_models_url(schema_spec):
            logging.warning(__models_url_outdated_warning)
        return None, cached_etag, False

    if response.status_code == 304:
        return None, cached_etag, True

    http_status = response.status_code
    if _is_builtin_models_url(schema_spec) and isinstance(http_status, int) and http_status >= 400:
        logging.warning('Could not obtain source schema %s: HTTP %s' % (schema_spec, http_status))
        logging.warning(__models_url_outdated_warning)
        return None, cached_etag, False

    etag = response.headers.get('ETag')
    return response.text, etag if isinstance(etag, str) else None, False


def get_json_schema_by_spec(schema_spec, ssl_cert):
    json_schema_spec = None

    if type(schema_spec).__name__ == 'LocalPath':
        schema_spec = schema_spec.strpath

    if '://' in schema_spec:
        json_schema_spec, _etag, _not_modified = get_network_schema_by_spec(schema_spec, ssl_cert)
    else:
        # if user passed in a local file as the --schema-url (for local version testing purposes too)
        schema_spec = os.path.abspath(schema_spec)
        if os.path.exists(schema_spec):
            with open(schema_spec, "r") as stream:
                logging.info('Reading remote schema from storage source %s' % schema_spec)
                json_schema_spec = stream.read()
        else:
            raise bad_as_code_exception.BadAsCodeSchemaException('Could not load schema from provided file spec: %s' % schema_spec)

    return json_schema_spec


def validate_path(file, schema_url, ssl_cert=''):
    """Validates an as-code yaml file against the schema from NLCLI_FORCE_SCHEMA
    or downloaded from given URL or from the schema matching schemaVersion."""
    force_schema = os.environ.get('NLCLI_FORCE_SCHEMA')
    if force_schema is not None and len(force_schema) > 0:
        schema_url = force_schema

    path = os.path.abspath(file)
    try:
        if os.path.isdir(path):
            versions = validate_yaml_dir(path, schema_url, ssl_cert)
            _warn_if_several_schema_versions(versions)
            return validation_message(versions, is_valid=True, is_directory=True)
        version = validate_yaml(file, schema_url, ssl_cert)
        return validation_message(version, is_valid=True)
    except Exception as err:
        raise cli_exception.CliException(str(err))
