# Ablation Study Report (Phase III)

> Root copy (Phase III consolidation, 2026-12-28): adapted from `studies/phase3/ABLATION_STUDY_REPORT.md` with relative links rewritten for the repository root. The original at `studies/phase3/ABLATION_STUDY_REPORT.md` is kept unchanged and remains the study-local version.

Date: 2026-12-28. Tool-level ablations below were **executed** by
`studies/phase3/skills_evaluation/run_ablations.py` (raw numbers in
`studies/phase3/skills_evaluation/ablation_results.json`). Agent-level ablations are
**Not Yet Tested** placeholders for the behavioural track — no
agent-level numbers are claimed or invented.

## Design

Removal ablations per component, replicated where stochastic (A1:
10 seeds), analysed with Sia's own `sia.ablation.plan/analyze/
factorial_analyze`. Score definitions are stated per experiment;
structural scores (A2/A4/A6) are by-construction and labelled as such.

## A1 — Tools (causal task, score = -|bias| vs true ATE 1.76)

- Full (AIPW + adjustment): mean -0.049
- no_adjustment_tools_naive: mean -1.331, effect vs full -1.282 (CI [-1.368, -1.197])
- no_dag_tool_mediator_adjustment: mean -0.383, effect vs full -0.334 (CI [-0.384, -0.283])

Removing adjustment tools (naive) is catastrophic; removing the DAG
tool (mediator adjustment) is a smaller but real bias. Tools matter
measurably at tool level.

## A2 — Provenance

Reconstructable invocations: 5/5 with execution-
graph recording, 0/5 without (structural).

## A3 — Evidence audit

Planted defect classes detected: 3/3 with
`sia.evidence.graph_audit` (unsupported, contradictory, orphan),
0/3 without audit. Audit detail in ablation_results.json.

## A4 — Sealed evaluation

Tamper detected with seal: True;
intact copy passes: True;
without seal detection is impossible by construction.

## A5 — Skills/prompts document structure (tool level only)

- Skills (37): completeness 1.00 full,
  0.86 without "When not to use",
  0.71 without
  Verification+Evidence sections.
- Prompts (29): completeness 1.00 full,
  0.80 without Output contract.

Whether these sections change host-agent behaviour: **Not Yet Tested**.

## A6 — Execution graphs

Dependency edges recoverable: 4/5 nodes with graph,
0 from a flat list (structural).

## A7 — Factorial (tools x evidence audit)

{
  "factors": [
    "tools",
    "evidence_audit"
  ],
  "levels": {
    "tools": [
      0,
      1
    ],
    "evidence_audit": [
      0,
      1
    ]
  },
  "cell_means": {
    "(0, 0)": -1.3314984954171256,
    "(0, 1)": -0.8314984954171256,
    "(1, 0)": -0.04904400217506497,
    "(1, 1)": 0.450955997824935
  },
  "main_effects": {
    "tools": 1.2824544932420605,
    "evidence_audit": 0.49999999999999994
  },
  "interactions": {
    "toolsxevidence_audit": {
      "difference_of_differences": 0.0,
      "coded_regression_coefficient": 0.0,
      "cell_means": {
        "tools=0,evidence_audit=0": -1.3314984954171256,
        "tools=0,evidence_audit=1": -0.8314984954171256,
        "tools=1,evidence_audit=0": -0.04904400217506497,
        "tools=1,evidence_audit=1": 0.450955997824935
      }
    }
  },
  "method": "main effect = mean(high)-mean(low) over cells; interaction = difference of differences (coded coefficient = DiD/4 for +-1 coding)"
}

## Agent-level ablation placeholders (behavioural track)

| component | status | design |
|---|---|---|
| skills | **Not Yet Tested** | host agent with vs without component on matched research tasks, blinded scoring rubric, replicated seeds; no numbers until executed |
| prompts | **Not Yet Tested** | host agent with vs without component on matched research tasks, blinded scoring rubric, replicated seeds; no numbers until executed |
| tools | **Not Yet Tested** | host agent with vs without component on matched research tasks, blinded scoring rubric, replicated seeds; no numbers until executed |
| provenance | **Not Yet Tested** | host agent with vs without component on matched research tasks, blinded scoring rubric, replicated seeds; no numbers until executed |
| graphs | **Not Yet Tested** | host agent with vs without component on matched research tasks, blinded scoring rubric, replicated seeds; no numbers until executed |
| evidence_audit | **Not Yet Tested** | host agent with vs without component on matched research tasks, blinded scoring rubric, replicated seeds; no numbers until executed |
| sealed | **Not Yet Tested** | host agent with vs without component on matched research tasks, blinded scoring rubric, replicated seeds; no numbers until executed |

## Limitations

- A1 uses one favourable synthetic DGP; effect sizes will differ on
  real tasks.
- Structural ablations (A2/A4/A6) quantify information loss by
  construction, not behavioural impact.
- No interaction claims beyond the single 2x2 factorial (A7), whose
  audit bonus (+0.5) is a stated scoring convention, not a measured
  behavioural effect.
