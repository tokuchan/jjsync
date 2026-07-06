# jjsync

A synchronization tool for distributed jj/Git repositories that exchanges changes
via sender-scoped drop branches instead of a central bare origin.

## Language

**Node**:
One clone/repository participating in sync, identified by a stable node ID
matching `[A-Za-z0-9._-]+` (no slashes) — e.g. `asgard`, `laptop`, `nas`.
_Avoid_: peer, client, machine, host

**Target**:
A named sync line, usually corresponding to a jj bookmark or a Git branch —
e.g. `main`, `notes`, `project/foo`. May contain slashes, so it must be
percent-encoded before embedding in a drop branch name.
_Avoid_: branch, bookmark (use Target for the sync-line concept; use Direct
branch/bookmark only for the literal `refs/heads/<target>` ref)

**Drop branch**:
The sender-scoped rendezvous ref `refs/heads/synced/<sender-id>/<encoded-target>`.
Means "node `<sender-id>` believes this commit should be considered during
synchronization of `<target>`." Always sender-scoped — never a single shared
`refs/heads/synced/<target>` — to avoid push races and preserve attribution.
_Avoid_: sync branch, staging branch

**Direct branch/bookmark**:
The literal publication target: `refs/heads/<target>` in Git, or the `<target>`
bookmark in jj terms. Optional — the Drop branch is the reliable transport;
Direct publication is a convenience layered on top.
_Avoid_: main branch, real branch

**Conflict-capable node**:
A jj node explicitly allowed to receive unresolved jj conflict commits. A
pure-Git node is never conflict-capable.
_Avoid_: jj node (a jj node need not be conflict-capable; the two are configured independently)

**Conflict policy**:
The per-target rule governing whether and how a conflicted integration result
may be published: `no-publish` (default), `record-only`, `resolve-tool`,
`jj-capable-only`, or `unsafe-publish-all` (testing only, requires an explicit
unsafe flag).
_Avoid_: conflict mode, conflict setting

**Integration (result)**:
The local merge/rebase outcome produced by combining a target's candidate tips
(local, remote, drop, conflict-drop) into one revision. May be clean or
conflicted; only a clean integration result is eligible for default publication.
_Avoid_: merge result, sync result

**Publish plan**:
The computed set of destination refs (clean drop refs, conflict drop refs,
direct refs) an integration result may be pushed to, given node capabilities
and the target's conflict policy.
_Avoid_: push plan
