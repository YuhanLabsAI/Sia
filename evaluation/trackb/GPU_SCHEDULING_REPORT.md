# GPU Scheduling Verification — Detection/Negotiation Only (Track B)

Free host agent, Sia 0.2.0, **cost USD 0**, 2026-12-28.
Script: `gpu_check.py`; results: `gpu_check.json`.
**No GPU is present on this host and no GPU backend was validated.**
Nothing in this report or in any Track B output claims CUDA, ROCm, or
Metal compatibility — every mention of those names in Sia's outputs is an
explicit disclaimer ("compatibility is NOT claimed" / "support is not
claimed until a backend actually runs a kernel on the device"), verified
by the claim audit in `gpu_check.json`
(`affirmative_compatibility_claim_found: false` over `evaluation/trackb/*`
plus the hardware tool results).

## Host ground truth

Linux x86_64, 4 CPUs (AMD EPYC 9D25, affinity 4), 8,386,322,432 bytes RAM,
Python 3.12.3. `nvidia-smi` not on PATH; `/dev/nvidia0` absent.

## Detection behaviour (measured)

- `sia.hardware.discover`: `gpu_detected: false`, note "No GPU detected on
  this machine; CPU execution only. CUDA/ROCm/Metal compatibility is NOT
  claimed."
- `sia.hardware.discover_extended`: `gpu: {detected: [], any_detected:
  false, validated_accelerators: []}` with the detection-is-not-validation
  disclaimer. CPU topology/memory/storage reported from the actual host.
- CLI `sia hardware`: same discovery result, return code 0.

## Negotiation behaviour (measured)

- `sia.hardware.fit_check {gpu_required: true}`: verdict
  **`does_not_fit`**; gpu check `{requested: true, available: false,
  fits: false}`; negotiation option offered (wording is awkward —
  "reduce gpu to <= False or use an authorized larger environment" — a
  cosmetic defect worth fixing; the semantics are correct: it refuses
  rather than silently downgrading or claiming a backend).
- `sia.hardware.fit_check {gpu_required: false, cpu_cores: 1,
  memory_mb: 512}`: verdict `fits` against detected resources
  (4 CPUs, 723 MB available at check time).
- `sia.hardware.parallel_plan {tasks: 8, seconds_per_task: 2}`: 2 workers
  (limited_by: memory), 4 batches, estimated wall 8.0 s vs serial 16.0 s,
  assumptions stated in the result.
- `sia.hardware.workload_estimate {workload: monte_carlo, samples: 16384}`:
  819,200 estimated FLOPs, 64 MB, formula and assumptions stated.
  (An unknown workload name, "sobol", is rejected with a ValidationError
  rather than guessed — observed during this check.)
- `sia.hardware.budget_enforce` (budget 1024 MB, used 256, planned 2048):
  `allowed: false`, decision `blocked_over_budget`, projected total
  2304 MB, remaining −1280 MB. Note in result: Sia does not spend money
  or buy resources.
- `paid_services_required: false` in fit/budget results.

## Conclusion

Detection is honest (no GPU reported, none present), GPU-required work is
refused with a negotiation path instead of a compatibility claim, and CPU
planning/budget arithmetic behaves as documented. GPU execution,
scheduling on a real device, and any accelerator backend remain
**unvalidated** — a GPU host is required before any such claim, and none
is made here or in the other Track B reports.
