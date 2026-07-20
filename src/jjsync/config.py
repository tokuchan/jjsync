"""Node registry parsing from .jjsync.toml (design.md §8, §8.1).

`NodeInfo` is a pydantic model, not a plain dataclass, because it's parsed
from untrusted external input (the config file) — see ADR 0004 for the
pydantic/dataclass boundary rule this follows.
"""

import re
import tomllib
from pathlib import Path
from typing import Literal

import tomlkit
from pydantic import BaseModel, ConfigDict

#: A valid node id (design.md §5.1): no slashes, matches this in full.
NODE_ID_PATTERN = re.compile(r"^[A-Za-z0-9._-]+$")


class NodeInfo(BaseModel):
    """One node's registry entry, parsed from a ``[nodes.<id>]`` table.

    Strict field types: a config author writing ``conflict_capable = "yes"``
    (a string, not TOML's native unquoted boolean) gets a validation error,
    not a silently-accepted wrong-typed value — pydantic's default "lax"
    coercion would accept `"yes"`/`"false"` as boolean-ish strings, which
    would still leave a quoted `"false"` silently coerced away from
    surfacing the config author's mistake. Since TOML already has real
    booleans, there's no legitimate reason to accept a string here.

    Attributes:
        node_id: The node's id (the TOML table key), matching
            ``[A-Za-z0-9._-]+`` (design.md §5.1).
        kind: The node's backend kind.
        conflict_capable: Whether this node may receive unresolved jj
            conflict commits (design.md §5.5).
        trusted: Whether this node may influence direct target movement
            (design.md §8.1).
    """

    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)

    node_id: str
    kind: Literal["jj", "git", "unknown"]
    conflict_capable: bool
    trusted: bool


class ProjectConfig(BaseModel):
    """The top level of a ``.jjsync.toml`` document (design.md §8).

    Only models `node_id` so far — `schema_version`, `default_backend`, and
    the `[targets.*]` tables from design.md §8's full example aren't parsed
    yet; add them here as a caller actually needs them, per the project's
    tracer-bullet convention, not speculatively.

    Attributes:
        node_id: This node's own id — the config author's answer to "who am
            I," distinct from the `[nodes.*]` registry, which describes
            *other* nodes.
    """

    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)

    node_id: str


class TargetConfig(BaseModel):
    """One target's sync configuration, parsed from a ``[targets.<name>]`` table (design.md §8.2).

    Only models `remotes` so far — `publish_drop`, `publish_direct`, and
    `conflict_policy` from design.md §8.2's full example aren't parsed yet;
    add them here as a caller actually needs them, per the project's
    tracer-bullet convention, not speculatively.

    Attributes:
        remotes: The remotes this target syncs against (design.md §12.2
            step 4: "Fetch target remotes" — this is that list).
    """

    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)

    remotes: list[str]


def parse_project_config(toml_text: str) -> ProjectConfig:
    """Parse the top-level fields of a ``.jjsync.toml`` document.

    Args:
        toml_text: The config file contents.

    Returns:
        A `ProjectConfig` with this node's own `node_id`.

    Raises:
        ValueError: If `toml_text` isn't valid TOML, `node_id` is missing,
            or `node_id` isn't a string (pydantic's `ValidationError` is a
            `ValueError` subclass).

    Example:
        >>> parse_project_config('node_id = "asgard"').node_id
        'asgard'
    """
    try:
        data = tomllib.loads(toml_text)
    except tomllib.TOMLDecodeError as e:
        raise ValueError(f"invalid .jjsync.toml: {e}") from e
    if "node_id" not in data:
        raise ValueError("invalid .jjsync.toml: missing required field node_id")
    return ProjectConfig(node_id=data["node_id"])


def parse_target_config(toml_text: str, target: str) -> TargetConfig:
    """Parse the ``[targets.<target>]`` table of a ``.jjsync.toml`` document.

    Args:
        toml_text: The config file contents.
        target: The target name whose table to extract.

    Returns:
        A `TargetConfig` with `target`'s `remotes` list.

    Raises:
        ValueError: If `toml_text` isn't valid TOML, if there's no
            ``[targets.<target>]`` table, or if its fields don't match
            `TargetConfig`'s types (pydantic's `ValidationError` is a
            `ValueError` subclass).

    Example:
        >>> parse_target_config(
        ...     '[targets.main]\\nremotes = ["origin", "nas"]\\n', "main"
        ... ).remotes
        ['origin', 'nas']
    """
    try:
        data = tomllib.loads(toml_text)
    except tomllib.TOMLDecodeError as e:
        raise ValueError(f"invalid .jjsync.toml: {e}") from e
    targets = data.get("targets", {})
    if target not in targets:
        raise ValueError(f"invalid .jjsync.toml: no [targets.{target}] table")
    return TargetConfig(remotes=targets[target]["remotes"])


def resolve_node_id(repo_path: Path, node_id: str | None) -> str:
    """Resolve this node's id: an explicit flag wins, else fall back to config.

    Args:
        repo_path: The directory to look for ``.jjsync.toml`` in.
        node_id: An explicitly-provided node id (e.g. from a `--node-id`
            CLI flag), or `None` if the caller didn't provide one.

    Returns:
        `node_id` if given; otherwise the `node_id` parsed from
        ``repo_path / ".jjsync.toml"``.

    Raises:
        ValueError: If `node_id` is `None` and there's no ``.jjsync.toml``
            in `repo_path` (or it exists but doesn't resolve to a node id).
    """
    if node_id is not None:
        return node_id
    config_path = repo_path / ".jjsync.toml"
    if not config_path.exists():
        raise ValueError("no node id: pass --node-id, or add node_id to .jjsync.toml in the repo root")
    return parse_project_config(config_path.read_text()).node_id


def resolve_remotes(repo_path: Path, target: str, remote: str | None) -> list[str]:
    """Resolve the remotes to sync `target` against: an explicit flag wins, else config.

    Args:
        repo_path: The directory to look for ``.jjsync.toml`` in.
        target: The sync target name.
        remote: An explicitly-provided single remote (e.g. from a
            `--remote` CLI flag), or `None` if the caller didn't provide
            one.

    Returns:
        `[remote]` if `remote` is given — an explicit flag names exactly
        one remote, overriding config entirely (mirrors `resolve_node_id`'s
        flag-wins behavior). Otherwise, the `remotes` list parsed from
        ``repo_path / ".jjsync.toml"``'s ``[targets.<target>]`` table
        (design.md §12.2 step 4).

    Raises:
        ValueError: If `remote` is `None` and there's no ``.jjsync.toml``
            in `repo_path` (or it exists but has no ``[targets.<target>]``
            table with a `remotes` list).
    """
    if remote is not None:
        return [remote]
    config_path = repo_path / ".jjsync.toml"
    if not config_path.exists():
        raise ValueError(
            f"no remotes: pass --remote, or add [targets.{target}] with a remotes "
            "list to .jjsync.toml in the repo root"
        )
    return parse_target_config(config_path.read_text(), target).remotes


def parse_node_registry(toml_text: str) -> dict[str, NodeInfo]:
    """Parse the ``[nodes.*]`` tables of a ``.jjsync.toml`` document.

    Args:
        toml_text: The config file contents (or any TOML document
            containing ``[nodes.<id>]`` tables in the same shape).

    Returns:
        A dict mapping each node id to its `NodeInfo`.

    Raises:
        ValueError: If `toml_text` isn't valid TOML, if a node id contains
            a character outside ``[A-Za-z0-9._-]`` (design.md §5.1 — node
            ids must not contain slashes), or if a node's fields don't
            match `NodeInfo`'s types (pydantic's `ValidationError` is a
            `ValueError` subclass).

    Example:
        >>> registry = parse_node_registry('''
        ... [nodes.asgard]
        ... kind = "jj"
        ... conflict_capable = true
        ... trusted = true
        ... ''')
        >>> registry["asgard"].kind
        'jj'
    """
    try:
        data = tomllib.loads(toml_text)
    except tomllib.TOMLDecodeError as e:
        raise ValueError(f"invalid .jjsync.toml: {e}") from e
    nodes = data.get("nodes", {})
    for node_id in nodes:
        if not NODE_ID_PATTERN.match(node_id):
            raise ValueError(f"invalid node id {node_id!r}: must match [A-Za-z0-9._-]+ (no slashes)")
    return {
        node_id: NodeInfo(
            node_id=node_id,
            kind=fields["kind"],
            conflict_capable=fields["conflict_capable"],
            trusted=fields["trusted"],
        )
        for node_id, fields in nodes.items()
    }


def add_node(
    repo_path: Path,
    node_id: str,
    *,
    kind: Literal["jj", "git", "unknown"],
    conflict_capable: bool,
    trusted: bool,
) -> None:
    """Add a new ``[nodes.<node_id>]`` table to ``.jjsync.toml`` (design.md §11 `jjsync nodes add`).

    Args:
        repo_path: The directory containing (or to create) ``.jjsync.toml``.
        node_id: The new node's id.
        kind: The new node's backend kind.
        conflict_capable: Whether the new node may receive unresolved jj
            conflict commits.
        trusted: Whether the new node may influence direct target movement.

    Preconditions:
        `node_id` must match ``[A-Za-z0-9._-]+`` (design.md §5.1) and must
        not already have a ``[nodes.<node_id>]`` table.

    Postconditions:
        ``.jjsync.toml`` (created if it didn't exist) gains a
        ``[nodes.<node_id>]`` table with these fields; any existing
        content — including comments and formatting — is preserved via
        `tomlkit`'s round-trip parsing (unlike `tomllib`, which discards
        both on read).

    Raises:
        ValueError: If `node_id` is invalid, or a ``[nodes.<node_id>]``
            table already exists.
    """
    if not NODE_ID_PATTERN.match(node_id):
        raise ValueError(f"invalid node id {node_id!r}: must match [A-Za-z0-9._-]+ (no slashes)")
    config_path = repo_path / ".jjsync.toml"
    doc = tomlkit.parse(config_path.read_text()) if config_path.exists() else tomlkit.document()
    nodes = doc.setdefault("nodes", tomlkit.table(is_super_table=True))
    if node_id in nodes:
        raise ValueError(f"node {node_id!r} already exists in .jjsync.toml")
    table = tomlkit.table()
    table["kind"] = kind
    table["conflict_capable"] = conflict_capable
    table["trusted"] = trusted
    nodes[node_id] = table
    config_path.write_text(tomlkit.dumps(doc))


def classify_node(repo_path: Path, node_id: str, kind: Literal["jj", "git", "unknown"]) -> None:
    """Update an existing node's ``kind`` field (design.md §11 `jjsync nodes classify`).

    Args:
        repo_path: The directory containing ``.jjsync.toml``.
        node_id: The node to update.
        kind: The new backend kind.

    Preconditions:
        ``.jjsync.toml`` must exist and already have a
        ``[nodes.<node_id>]`` table.

    Postconditions:
        Only `node_id`'s ``kind`` field changes; every other field,
        comment, and formatting in ``.jjsync.toml`` is preserved
        (`tomlkit` round-trip, same as `add_node`).

    Raises:
        ValueError: If ``.jjsync.toml`` doesn't exist, or has no
            ``[nodes.<node_id>]`` table.
    """
    config_path = repo_path / ".jjsync.toml"
    if not config_path.exists():
        raise ValueError(f"no .jjsync.toml found at {config_path}")
    doc = tomlkit.parse(config_path.read_text())
    if "nodes" not in doc or node_id not in doc["nodes"]:
        raise ValueError(f"node {node_id!r} not found in .jjsync.toml")
    doc["nodes"][node_id]["kind"] = kind
    config_path.write_text(tomlkit.dumps(doc))
