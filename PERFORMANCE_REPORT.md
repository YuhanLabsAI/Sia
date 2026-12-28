# Performance Report — Sia Research Lab (Phase III track)

Date: 2026-12-28. Runner: `evaluation/phase3_track/run_performance.py`;
raw data: `evaluation/phase3_track/PERFORMANCE_RESULTS.json`.
Conditions: shared VM (4 vCPU AMD EPYC 9D25, 8 GiB RAM, load average
~2.3 during the run, ~0.85 GiB memory available — other agents were
working concurrently). Medians of repeats; treat as order-of-magnitude,
not benchmark-grade isolation. Python 3.12.3, stdlib core.

## Measured

| Measurement | Result |
|---|---|
| Cold import + registry build (202 tools), fresh interpreter | 0.86 s median |
| RSS after import | 112 MB |
| Invoke overhead (trivial tool, 200 calls) | 0.09 ms/call |
| Numeric integrate n=1k / 10k / 100k | 7.4 ms / 72 ms / 719 ms (linear) |
| TF-IDF search 1k / 10k docs | 21 ms / 217 ms |
| Hybrid LSA ranking, 1k docs, 16 dims | 5.17 s (see defect note) |
| Dedup 1k / 10k records (fuzzy on) | 64 ms / 466 ms |
| Citation-graph explore, 50k edges | 0.52 s |
| CSV profile, 200k rows | 0.88 s |
| Checkpoint 20-node graph | 0.92 ms, 23.7 KB |
| Resume (load checkpoint) | 0.24 ms |
| Literature cache hit | 0.05 ms (vs 0.4–7.5 s live calls) |
| Peak RSS during suite | 259 MB |

## Parallelism (honest)

- In-process graph nodes (numeric integrate ×4): serial 0.88 s,
  thread-parallel 0.95 s, **speedup 0.94×** — the GIL means thread
  parallelism does not accelerate CPU-bound in-process tools. It is
  still correct, just not faster.
- Sandbox graph nodes (sleep 0.5 s ×4, subprocesses): serial 2.32 s,
  parallel 0.63 s, **speedup 3.70×** on 4 vCPUs.
- Consequence: CPU-heavy parallelism in Sia today means sandbox
  subprocesses (or the host agent running several Sia processes).
  A multiprocessing executor for in-process tools is backlog, not a
  current capability.

## Long-running, cancellation, failure recovery, budgets

- Cancellation is cooperative and was measured: cancel requested at
  0.50 s during a 3 s sandbox node; `execute()` returned at 3.09 s
  with status `cancelled`; the dependent node never ran. A running
  node is **not** interrupted.
- Failure recovery: node `a` completed, node `b` failed (invalid
  expression); results kept `a` (plus `_error`); after fixing `b` and
  re-executing, only `b` ran and status became `completed` (stale
  `_error` clearing was fixed in this track).
- Checkpoint/resume: atomic write (tmp + `os.replace`); resume does
  not re-run completed nodes; malformed checkpoints are rejected.
- Resource budgets enforced in the sandbox, measured: 600 MB alloc
  under a 256 MB cap → `MemoryError` in 0.08 s; busy loop under a 2 s
  timeout → killed at 2.01 s; 200 MB stdout flood → process killed by
  `RLIMIT_FSIZE` (stdout now goes to a temp file, not a pipe, so the
  parent cannot be memory-flooded), 4000 chars returned, 0.94 s.
- Graph bounds added: `max_workers` ∈ [1, 32], ≤10,000 nodes.

## Defects found by measuring (kept, fixed)

1. First LSA implementation deflated the sparse matrix, densifying it:
   1000 docs took minutes (run killed at ~4 min). Replaced with
   Gram–Schmidt orthogonalisation over the untouched sparse matrix:
   5.17 s. Still ~250× slower than TF-IDF on the same corpus — LSA is
   opt-in (`local_semantic="lsa"`), bounded to 5000 docs/2000
   terms/64 dims, and pure-Python. That cost is the price of zero
   mandatory dependencies; it is documented, not hidden.
2. Fuzzy dedup at 10k records: 2.39 s → 0.47 s after rare-token
   blocking + overlap pruning. Tradeoff: titles made only of very
   common tokens fall back to exact-title matching.
3. Cold import 0.86 s and 112 MB RSS are heavy for a stdlib toolkit
   (registry construction for 202 tools + optional-backend probing).
   Not fixed in this track; lazy registry construction is the obvious
   follow-up. CLI/MCP subprocess latency inherits this (see
   INTERFACE_EQUIVALENCE_REPORT.md).

## Not measured / not claimed

- No GPU anything (none present; see HARDWARE_VALIDATION_REPORT.md).
- No multi-machine, HPC-scheduler, or >200k-row dataset behaviour.
- No sustained-load or soak test; long-running means single graphs
  with sandbox timeouts up to the 300 s cap.
- Numbers will differ on an uncontended machine; rerun the script.

## SRP 1.0 measurements (2026-12-28)

Runner: `evaluation/srp1/run_performance.py`; raw data:
`evaluation/srp1/PERFORMANCE_RESULTS.json`. Shared VM, load ~0.7,
Python 3.12.3, medians of repeats.

| Measurement | 0.3.0 (Phase III) | 1.0.0 |
|---|---|---|
| Cold import + registry (202 tools) | 0.86 s | 0.186 s |
| RSS after import | 112 MB | 28.8 MB |
| CLI capabilities (cold subprocess) | ~1.19 s (invoke) | 0.199 s |
| Invoke overhead (trivial tool) | 0.09 ms | 0.068 ms |
| Integrate n=1k / 10k / 100k | 7.4 / 72 / 719 ms | 1.5 / 13 / 126 ms |
| list_tools (202) | 4.6 ms | ~0 ms cached (1.27 ms as JSON, 184 KB) |
| Dispatch capabilities | — | 0.034 ms |
| Workspace checkpoint 50×4 KB artifacts | — | 7.9 ms |
| Workspace restore | — | 10.0 ms |
| Graph checkpoint/resume (20 nodes) | 0.92 / 0.24 ms | 1.00 / 0.52 ms (hash-verified) |
| Sandbox trivial run, confined vs process-only | — | 68.0 ms vs 67.7 ms |
| REST /srp capabilities keep-alive | — | 2,989 req/s |

Fixes behind the numbers: numpy/scipy/sympy are imported lazily on
first use (versions reported from distribution metadata, cached);
numeric expressions are whitelist-validated then compiled instead of
tree-walked per point; the tool catalogue is cached (shared
read-only snapshot, invalidated on plugin registration); REST
sockets use TCP_NODELAY (keep-alive throughput was 24 req/s before,
a Nagle/delayed-ACK stall). Sandbox confinement overhead is within
noise because interpreter startup dominates.

Not claimed: multi-machine/HPC behaviour, GPU anything, sustained
soak/load, or numbers on an uncontended machine. Rerun the script.
