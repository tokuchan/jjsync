Design Document: Distributed jj/Git Synchronization via Sender-Scoped Drop Branches

1. Purpose

This document specifies a synchronization tool for distributed repositories used by both:

1. Jujutsu (jj) clients, which commonly operate without a current Git branch and can represent conflicts as repository state.
2. Pure-Git clients, which need branch/ref-based synchronization and cannot safely consume jj-specific conflicted states.

The tool borrows the core idea from git-annex sync: use non-checked-out synced/... branches as drop points so distributed non-bare repositories can exchange changes without a central bare origin. git-annex documents this as synced/$currentbranch, used because Git does not allow pushing into the currently checked-out branch of a non-bare remote; later syncs merge those received branches into the real branch. (git-annex.branchable.com)

Our refinement is to use sender-scoped drop branches:

refs/heads/synced/<sender-id>/<target>

instead of one shared:

refs/heads/synced/<target>

This reduces push races, improves attribution, enables per-node policy, and makes fallback to pure Git cleaner.

⸻

2. Goals

Primary goals

* Synchronize named targets, usually jj bookmarks or Git branches, across a graph of repositories.
* Work in mixed networks containing both jj and pure-Git nodes.
* Avoid assuming that the local Git repository has a meaningful current branch.
* Use jj as the preferred integration engine when available.
* Use pure Git as a fallback backend.
* Preserve decentralized eventual convergence: every node need not reach every other node, provided the repository graph is connected and syncs are run periodically. The original git-annex sync design explicitly relies on this property. (git-annex.branchable.com)
* Keep unresolved jj conflicts away from pure-Git nodes by default.
* Provide machine-readable state for future TUI/GUI visualization.

Secondary goals

* Provide a clean Click/Rich command-line interface.
* Prefer subcommands over a large option surface.
* Make sync state inspectable before mutation.
* Support sender/node registries.
* Support conflict-capability-aware publishing.

⸻

3. Non-goals

* This tool is not an annex object/content synchronization system.
* This tool is not a replacement for Git LFS, git-annex, or artifact storage.
* This tool does not attempt to automatically resolve arbitrary semantic source-code conflicts.
* This tool does not require a central server.
* This tool does not assume every peer can talk to every other peer.
* This tool does not require every participant to use jj.

⸻

4. Important background assumptions

4.1 jj has no current branch

In Git, many workflows depend on the checked-out branch. In jj, detached-HEAD-like operation is normal, and there is no active branch/bookmark that automatically moves with new commits. The jj documentation describes this as “normal state in Jujutsu” and notes that there is no active branch/bookmark concept in the Git sense. (docs.jj-vcs.dev)

Therefore, the sync tool must not ask:

What Git branch is currently checked out?

It must ask:

Which sync target should be synchronized?

Example:

jjsync sync main
jjsync sync docs
jjsync sync project/foo

4.2 jj can record conflicted states

jj can record conflicts inside commits, allowing operations such as rebase or merge to succeed while leaving conflict resolution for later. (docs.jj-vcs.dev) Technically, conflicted commits are represented with multiple trees linked from the commit instead of the usual single tree. (docs.jj-vcs.dev)

This is a major advantage for synchronization: the tool can produce a local integration commit even when the content is conflicted.

4.3 Pure Git cannot safely consume all jj conflict states

jj’s Git compatibility documentation warns that conflicted jj branches can disagree with Git branch positions, and that Jujutsu does not understand Git’s staging area, Git merge-conflict states, unfinished Git rebases, and similar Git-specific states. (docs.jj-vcs.dev)

Therefore, the default policy must be:

Do not publish unresolved jj-conflicted commits to pure-Git nodes.

Conflicted states may be published only to nodes declared capable of understanding them.

⸻

5. Core vocabulary

5.1 Node

A node is one clone/repository participating in sync.

Each node has a stable ID:

asgard
laptop
nas
shop-pc
alice-workstation

Node IDs must be:

[A-Za-z0-9._-]+

They must not contain slashes.

5.2 Target

A target is a named sync line, usually corresponding to:

* a jj bookmark, or
* a Git branch.

Examples:

main
notes
project/foo
release/2026-q3

Targets may contain slashes, so they must be encoded when embedded into a drop ref.

5.3 Drop branch

A drop branch is the sender-scoped rendezvous ref:

refs/heads/synced/<sender-id>/<encoded-target>

Example:

refs/heads/synced/asgard/main
refs/heads/synced/laptop/project%2Ffoo

The drop branch means:

“Node <sender-id> believes this commit should be considered during synchronization of <target>.”

5.4 Direct branch/bookmark

The direct publication target is:

refs/heads/<target>

or, in jj terms:

<target> bookmark

Direct publication is optional. Drop publication is the reliable transport.

5.5 Conflict-capable node

A conflict-capable node is a jj node allowed to receive unresolved jj conflict commits.

A pure-Git node is never conflict-capable.

⸻

6. High-level architecture

┌─────────────────────────────┐
│ CLI / future TUI / GUI      │
│ Click + Rich now            │
└──────────────┬──────────────┘
               │
┌──────────────▼──────────────┐
│ Application service layer   │
│ scan/fetch/integrate/publish│
└──────────────┬──────────────┘
               │
┌──────────────▼──────────────┐
│ Repository model            │
│ SyncGraph, NodeRegistry     │
└──────────────┬──────────────┘
               │
     ┌─────────▼─────────┐
     │ Backend interface │
     └───────┬─────┬─────┘
             │     │
┌────────────▼┐  ┌─▼──────────┐
│ JjBackend   │  │ GitBackend │
│ preferred   │  │ fallback   │
└─────────────┘  └────────────┘

The UI must not directly shell out to jj or git. It should consume structured model objects.

⸻

7. Backend policy

7.1 JjBackend

Use when:

jj root

succeeds.

The JjBackend is responsible for:

* snapshotting the working copy,
* fetching Git remotes via jj git fetch,
* discovering bookmarks and remote bookmarks,
* creating integration commits,
* detecting conflicted revisions,
* moving local bookmarks,
* pushing bookmarks via jj git push.

In colocated workspaces, jj and Git share a working copy, and jj automatically imports/exports Git state on commands. The documentation permits mixing Git and jj, but recommends mostly using read-only Git commands and using jj for mutations because jj normally leaves Git in detached HEAD state. (docs.jj-vcs.dev)

Therefore:

In JjBackend, all repository mutation must go through jj.

7.2 GitBackend

Use when:

jj root

fails, or when explicitly selected.

The GitBackend is responsible for:

* detecting current branch,
* committing or refusing dirty worktree state according to policy,
* fetching remotes,
* merging direct branches and drop branches,
* pushing direct branches and drop branches.

The GitBackend cannot represent unresolved conflicts as completed commits. If a merge conflict occurs, it must stop and report the failed merge.

⸻

8. Configuration

Use a project-local file:

# .jjsync.toml
schema_version = 1
node_id = "asgard"
default_backend = "auto"
[targets.main]
remotes = ["origin", "nas", "laptop"]
publish_drop = true
publish_direct = true
conflict_policy = "no-publish"
[targets.notes]
remotes = ["origin", "nas"]
publish_drop = true
publish_direct = false
conflict_policy = "jj-capable-only"
[nodes.asgard]
kind = "jj"
conflict_capable = true
trusted = true
[nodes.laptop]
kind = "jj"
conflict_capable = true
trusted = true
[nodes.nas]
kind = "git"
conflict_capable = false
trusted = true
[nodes.shop-pc]
kind = "git"
conflict_capable = false
trusted = false

8.1 Node fields

Field	Type	Meaning
kind	enum	jj, git, unknown
conflict_capable	bool	May receive unresolved jj conflict states
trusted	bool	May influence direct target movement
remotes	optional list	Remotes associated with this node
notes	optional string	Human description

8.2 Target fields

Field	Type	Meaning
remotes	list	Remotes used for this target
publish_drop	bool	Push sender-scoped drop branch
publish_direct	bool	Try to update direct branch/bookmark
conflict_policy	enum	Conflict publication behavior
allow_unrelated	bool	Permit unrelated histories
cleanup_policy	enum	How to handle consumed drop branches

8.3 Conflict policies

no-publish

Create conflicted integration locally, but publish nothing until resolved.

jj-capable-only

Publish conflicted drop refs only to known jj conflict-capable nodes.

record-only

Record local conflicted integration and leave bookmarks unmoved.

resolve-tool

Run configured merge tool, then publish only if conflict-free.

unsafe-publish-all

Publish conflicted state to all nodes. This should exist only for testing and should require an explicit unsafe flag.

Recommended default:

no-publish

⸻

9. Ref naming

9.1 Target encoding

Targets must be percent-encoded before inclusion in drop branch names.

main             -> main
project/foo      -> project%2Ffoo
release/2026-q3  -> release%2F2026-q3

9.2 Drop branch format

refs/heads/synced/<sender-id>/<encoded-target>

Examples:

refs/heads/synced/asgard/main
refs/heads/synced/laptop/main
refs/heads/synced/asgard/project%2Ffoo

9.3 Optional conflict drop branch format

If conflicted states are allowed to be published to jj nodes, use a distinct namespace:

refs/heads/jj-conflicts/<sender-id>/<encoded-target>

Example:

refs/heads/jj-conflicts/asgard/main

Rationale:

* synced/... should mean “safe to integrate by both Git and jj backends.”
* jj-conflicts/... should mean “only conflict-capable jj nodes may import this.”

This separation makes pure-Git fallback safer and simplifies UI warnings.

⸻

10. Sync graph model

The system should build a SyncGraph before mutation.

@dataclass(frozen=True)
class SyncGraph:
    target: SyncTarget
    node_id: str
    backend: Literal["jj", "git"]
    local_target: RefTip | None
    working_copy: RefTip | None
    remote_targets: list[RefTip]
    remote_drops: list[RefTip]
    remote_conflict_drops: list[RefTip]
    known_nodes: dict[str, NodeInfo]
    unknown_senders: list[str]

A RefTip should include:

@dataclass(frozen=True)
class RefTip:
    name: str
    commit_id: str
    change_id: str | None
    source: Literal["local", "remote-target", "drop", "conflict-drop"]
    remote: str | None
    sender_id: str | None
    target: str
    conflicted: bool | None
    already_integrated: bool

The future TUI/GUI should render this model directly.

⸻

11. Primary command surface

Use Click subcommands.

jjsync scan [target]
jjsync fetch <target>
jjsync integrate <target>
jjsync resolve <target>
jjsync publish <target>
jjsync sync <target>
jjsync graph <target>
jjsync nodes list
jjsync nodes add <node-id>
jjsync nodes classify <node-id> jj|git|unknown
jjsync doctor
jjsync cleanup <target>

11.1 scan

Read-only. Produces a structured status report.

Responsibilities:

* detect backend,
* load config,
* list target tip,
* list remote target tips,
* list sender-scoped drop tips,
* list conflict-drop tips,
* classify senders as known/unknown,
* determine whether integration is needed,
* determine whether conflict-capable publication is possible.

11.2 fetch

Fetches configured remotes for a target.

With JjBackend:

jj git fetch --remote <remote>

With GitBackend:

git fetch --prune <remote>

11.3 integrate

Creates a local integration result but does not necessarily publish.

With JjBackend:

* snapshot working copy,
* compute candidate tips,
* reduce candidates to a minimal non-ancestor set,
* create a merge/integration commit,
* detect conflict state,
* store integration metadata.

With GitBackend:

* optionally auto-commit tracked changes,
* merge local and remote candidate refs,
* stop on conflict.

11.4 resolve

For jj, guide the user through resolving the conflicted integration revision.

Potential behavior:

jjsync resolve main

May run:

jj resolve

or a configured tool.

11.5 publish

Publishes an existing integration result according to target and node policy.

11.6 sync

Composed command:

scan -> fetch -> scan -> integrate -> publish-if-allowed -> report

⸻

12. JjBackend sync algorithm

12.1 Inputs

target = "main"
node_id = "asgard"
encoded_target = "main"

12.2 Algorithm

1. Load config.
2. Verify jj repository.
3. Snapshot working copy.
4. Fetch target remotes.
5. Build SyncGraph.
6. Collect candidate tips:
   - local target bookmark
   - working-copy revision, if policy includes it
   - remote target bookmarks
   - remote synced/<sender>/<target> tips
   - jj-conflicts/<sender>/<target> tips only from conflict-capable senders
7. Remove candidates already reachable from other candidates.
8. Create an integration revision from remaining heads.
9. Detect whether integration revision is conflicted.
10. If not conflicted:
    - move local target bookmark to integration revision
    - move local drop bookmark synced/<node>/<target> to integration revision
    - publish drop bookmark to all configured remotes
    - optionally publish direct target bookmark
11. If conflicted:
    - apply conflict_policy:
      - no-publish: report, do not publish
      - record-only: keep local revision, do not move public bookmarks
      - resolve-tool: run resolver, then retry publish if clean
      - jj-capable-only: publish only under jj-conflicts/<node>/<target> to compatible nodes
12. Render Rich report.

12.3 Integration candidate reduction

Before creating a merge commit, reduce candidates to heads.

Pseudo-code:

def reduce_to_heads(candidates: list[Revision]) -> list[Revision]:
    result = []
    for rev in candidates:
        if any(is_ancestor(rev, other) for other in candidates if other != rev):
            continue
        result.append(rev)
    return result

The result should be a minimal antichain of tips.

12.4 Publication

Clean integration result:

synced/<node>/<target>  -> integration
target                  -> integration, if publish_direct=true

Conflicted integration result:

jj-conflicts/<node>/<target> -> integration

only when:

conflict_policy = "jj-capable-only"

and the destination node is marked:

kind = "jj"
conflict_capable = true

⸻

13. GitBackend sync algorithm

13.1 Algorithm

1. Verify Git repository.
2. Determine current branch or require explicit target.
3. Optionally auto-commit tracked changes.
4. Fetch configured remotes.
5. Merge local drop refs:
   refs/heads/synced/*/<encoded-target>
6. Merge remote direct refs:
   refs/remotes/<remote>/<target>
7. Merge remote drop refs:
   refs/remotes/<remote>/synced/*/<encoded-target>
8. Stop immediately on conflict.
9. Push:
   refs/heads/synced/<node>/<encoded-target>
10. Try direct push:
   refs/heads/<target>
11. If direct push is rejected because remote is non-bare or checked out, continue if drop push succeeded.
12. Report.

13.2 Pure-Git conflict behavior

Pure Git cannot complete a conflicted merge without resolution. Therefore:

GitBackend never publishes conflicted state.

On conflict:

- stop
- leave repository in Git merge-conflict state
- show failed ref
- show next command suggestions

⸻

14. Conflict-aware propagation

14.1 Clean commits

Clean commits may be pushed to:

* known jj nodes,
* known Git nodes,
* unknown nodes, if trusted by config.

14.2 Conflicted jj commits

Conflicted jj commits may be pushed only to:

kind = "jj"
conflict_capable = true

and only through:

refs/heads/jj-conflicts/<sender>/<target>

They must not be pushed to:

refs/heads/synced/<sender>/<target>
refs/heads/<target>

unless an explicit unsafe policy is active.

14.3 Unknown sender handling

When a drop branch appears from an unknown sender:

refs/heads/synced/unknown-laptop/main

the tool should:

1. include it as an integration candidate if the target allows unknown senders,
2. mark it visually as unknown,
3. recommend adding it to the node registry,
4. never send conflicted state back to it until classified.

⸻

15. Safety rules

15.1 Never infer target from Git HEAD in jj mode

Require:

jjsync sync main

or a configured default target.

15.2 Do not mix mutation backends

In JjBackend, do not run:

git merge
git commit
git push

for mutation.

Use:

jj new
jj bookmark set
jj git push

15.3 Conflict publication is opt-in

Default:

no-publish

15.4 Sender-scoped drop branches are mandatory

Do not use a single shared:

refs/heads/synced/main

Use:

refs/heads/synced/<sender>/main

15.5 Direct branch push is optional

The drop branch is the reliable transport. Direct push is a convenience.

15.6 Use locks

Prevent concurrent local sync processes.

Suggested lock file:

.git/jjsync.lock

or, for jj-native repositories:

.jj/jjsync.lock

⸻

16. State machine

Idle
  |
  v
Scanned
  |
  v
Fetched
  |
  v
IntegratedClean -----------> Published
  |
  v
IntegratedConflicted -----> NeedsResolution
  |
  v
Resolved
  |
  v
Published

Failure states:

FetchFailed
PushDropFailed
PushDirectRejected
GitMergeConflict
UnknownBackend
UnsafeConflictDestination

A direct push rejection is not fatal if drop push succeeded.

⸻

17. Rich terminal output

17.1 jjsync scan main

Example:

Target: main
Node:   asgard
Backend: jj
Local:
  @                       zzzzzzz   working copy
  main                    aaaaaaa   local bookmark
Remote targets:
  main@origin             aaaaaaa   same as local
  main@nas                bbbbbbb   ahead
  main@laptop             ccccccc   diverged
Drop branches:
  synced/laptop/main@nas  ccccccc   pending
  synced/shop/main@nas    ddddddd   sender: unknown
Conflict drops:
  jj-conflicts/laptop/main@origin eeeeeee sender supports jj conflicts
Status:
  integration needed
  publish policy: no unresolved conflicts to git nodes

17.2 jjsync sync main

Example:

✓ Snapshot working copy
✓ Fetched origin
✓ Fetched nas
✓ Integrated 3 heads
! Integration has conflicts
Not published:
  target main
  synced/asgard/main
Reason:
  conflict_policy=no-publish
Next:
  jjsync resolve main

⸻

18. Data structures

18.1 Node registry

@dataclass(frozen=True)
class NodeInfo:
    node_id: str
    kind: Literal["jj", "git", "unknown"]
    conflict_capable: bool
    trusted: bool
    remotes: tuple[str, ...] = ()

18.2 Sync target

@dataclass(frozen=True)
class SyncTarget:
    name: str
    encoded: str
    remotes: tuple[str, ...]
    publish_drop: bool
    publish_direct: bool
    conflict_policy: str

18.3 Integration result

@dataclass(frozen=True)
class IntegrationResult:
    target: SyncTarget
    revision: str
    parents: tuple[str, ...]
    conflicted: bool
    publishable: bool
    publish_block_reason: str | None

18.4 Publish plan

@dataclass(frozen=True)
class PublishDestination:
    remote: str
    node_id: str | None
    node_kind: Literal["jj", "git", "unknown"]
    allow_clean: bool
    allow_conflicted: bool
@dataclass(frozen=True)
class PublishPlan:
    clean_drop_refs: tuple[str, ...]
    conflict_drop_refs: tuple[str, ...]
    direct_refs: tuple[str, ...]
    blocked: tuple[str, ...]

⸻

19. Testing plan

19.1 Unit tests

* target encoding/decoding,
* node registry parsing,
* unknown sender classification,
* candidate reduction,
* publish-plan generation,
* conflict policy decisions,
* direct-vs-drop ref naming.

19.2 Integration tests with temporary repositories

Create matrix:

Local backend	Remote backend	Scenario
jj	jj	clean merge
jj	jj	conflicted merge, conflict-capable
jj	git	clean merge
jj	git	conflicted merge, blocked
git	git	clean merge
git	git	conflict, stop
git	jj	clean drop integration

19.3 Failure tests

* remote offline,
* non-bare direct push rejection,
* drop push non-fast-forward,
* unknown sender,
* invalid node ID,
* invalid target name,
* concurrent local sync lock,
* corrupted config,
* incompatible conflict policy.

⸻

20. Initial implementation plan

Milestone 1: Read-only model

Commands:

jjsync scan main
jjsync graph main
jjsync doctor
jjsync nodes list

Deliverables:

* config loader,
* node registry,
* backend detection,
* ref discovery,
* Rich tables.

Milestone 2: Pure-Git backend

Commands:

jjsync sync main --backend git

Deliverables:

* sender-scoped drop branch push,
* merge direct/drop refs,
* conflict stop behavior,
* direct push fallback handling.

Milestone 3: jj backend clean sync

Commands:

jjsync sync main --backend jj

Deliverables:

* jj util snapshot,
* jj git fetch,
* candidate discovery,
* clean integration,
* bookmark movement,
* clean drop publication.

Milestone 4: Conflict-aware jj sync

Deliverables:

* detect conflicted integration revisions,
* block pure-Git publication,
* publish conflict drops only to jj-capable nodes,
* jjsync resolve.

Milestone 5: TUI-ready state

Deliverables:

* JSON output,
* stable SyncGraph schema,
* stable SyncReport schema,
* graph visualization prototype.

⸻

21. Recommended default behavior

For v1:

Backend:
  auto
Targets:
  explicit target required
Drop branches:
  always sender-scoped
Direct push:
  try, but do not require
Conflict policy:
  no-publish
Unknown nodes:
  can contribute clean drops
  cannot receive conflicted state
Pure-Git fallback:
  fully supported for clean sync
  stops on conflict

The core command should be:

jjsync sync main

Meaning:

1. Detect backend.
2. Snapshot local state if using jj.
3. Fetch configured remotes.
4. Build sync graph.
5. Integrate known target/drop tips.
6. If clean:
     publish synced/<node>/<target>
     optionally publish <target>
7. If conflicted:
     keep local integration
     publish only if policy and node capabilities allow it
8. Render a clear Rich report.

⸻

22. Key design decision summary

Decision	Choice
Sync unit	Explicit target/bookmark, not Git HEAD
Drop branch shape	synced/<sender>/<target>
Conflict branch shape	jj-conflicts/<sender>/<target>
Preferred backend	jj
Fallback backend	pure Git
Conflict default	local only, no publish
Pure-Git conflict behavior	stop
Direct branch push	optional optimization
Future UI	based on SyncGraph, not CLI scraping

⸻

23. Open questions for implementation

1. Should clean drop branches be deleted after integration, or advanced to the integrated revision?
2. Should unknown senders be accepted by default or require explicit trust?
3. Should the tool maintain a local operation log independent of jj op log?
4. Should conflict-capable publication use ordinary Git remotes or a separate remote group?
5. Should the first version support multiple targets per command?
6. Should the config live in .jjsync.toml, .config/jjsync.toml, or Git config?
7. Should node IDs be manually assigned only, or can they be bootstrapped from hostname plus a generated UUID?

Recommended v1 answers:

1. Advance consumed drop branches; do not delete.
2. Accept clean unknown drops but warn.
3. Yes, keep a small JSON operation log.
4. Use ordinary remotes with node policy.
5. No; one target per command.
6. Use .jjsync.toml.
7. Generate once, store in config, allow manual override.