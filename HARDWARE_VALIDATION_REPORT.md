# Hardware Validation Report — Sia Research Lab (Phase III track)

Date: 2026-12-28. Source: `sia.hardware.discover_extended` as recorded
in `evaluation/phase3_track/PERFORMANCE_RESULTS.json`, cross-checked
with `nproc`/`free`/`df` and device-node inspection.

## This machine (measured)

| Item | Observed |
|---|---|
| CPU | AMD EPYC 9D25 (host), 4 logical CPUs visible, affinity 4 |
| RAM | 8,386,318,336 B total (~7.8 GiB); ~0.85 GiB available during measurement (shared VM, other agents active); 1 GiB swap |
| Disk | 150 GiB volume, 128 GiB free |
| OS / Python | Linux 7.0.0-58-generic x86_64, Python 3.12.3 |
| Optional backends present | numpy 1.26.4, scipy 1.11.4, sympy 1.12 (detected, not required) |
| GPU | **None detected**: no `/dev/nvidia*`, no `nvidia-smi`, no `/dev/dri`, no ROCm. `gpu_detected: false`, `validated_accelerators: []` |
| Container runtimes | docker/podman/kubectl/apptainer/singularity all absent |
| Schedulers | No Slurm commands |

## What is validated

- CPU-only execution of the full tool registry, sandbox subprocesses,
  thread-parallel graphs and checkpoint/resume at the scales in
  PERFORMANCE_REPORT.md.
- Hardware discovery reports the above correctly, including the
  negative GPU result, and `sia.hardware.fit_check` /
  `parallel_plan` / `budget_enforce` arithmetic against it
  (unit-tested, Phase II).
- Resource-limit enforcement (CPU/AS/NOFILE/FSIZE/CORE/NPROC rlimits,
  wall-clock timeout) on this Linux host, measured in
  PERFORMANCE_REPORT.md.

## What is NOT validated (blocked, labelled)

- **GPU/CUDA/ROCm/Metal: not validated, not claimed.** Detection code
  exists (`_gpu_detection`) and correctly reports absence here; no
  kernel has ever run on an accelerator through Sia. Any future GPU
  claim requires a machine with a device plus a backend that actually
  executes and is checked against a CPU reference.
- Container execution: a `Dockerfile` ships (non-root user, CPU-only)
  but no runtime exists here to build/run it. Untested.
- HPC schedulers (Slurm/PBS), multi-node, ARM64, macOS/Windows:
  rlimits are POSIX-only; on non-POSIX hosts only timeout + socket
  prelude apply. None tested in this track.
- Memory behaviour under pressure: available RAM was low during
  measurement; Sia has no admission control beyond caller budgets and
  sandbox caps. A graph of in-process tools can OOM the host process;
  only sandbox nodes are capped.
