# Use `approvaltests` for approval testing, not syrupy or a hand-rolled solution

jjsync's Rich console reports (design.md §17) and JSON `SyncGraph`/`SyncReport`
schemas (§18) are exactly the kind of freeform structured output approval testing
exists for. We chose `approvaltests` (PyPI, the Python port of the cross-language
ApprovalTests library) over `syrupy` and over a hand-rolled compare-to-file helper.

`syrupy` is pytest-native and lighter, but it's a snapshot tool, not an approval
tool: no built-in scrubbers for normalizing non-deterministic values, no
diff-launching reporters for reviewing a mismatch by eye, and snapshots are shaped
around pytest assertions rather than freeform text/JSON a human reviews directly.
A hand-rolled solution would rebuild that scrubbing/diffing/reporting machinery
from scratch for no benefit.

This is hard to reverse once `.approved` files accumulate across the test suite,
and a reasonable Python/pytest-native reader would likely expect `syrupy` by
default — hence recording the trade-off here.
