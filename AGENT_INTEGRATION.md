# Agent Integration Guide

1. Read `AGENTS.md`. You are the scientist; Sia is the laboratory.
2. Install locally (README.md). Inspect resources
   (`sia.resources.inspect`) before planning compute-heavy work.
3. Discover, don't assume: `sia.capabilities.list`, `sia.engines.list`,
   `sia.tools.list`, `sia.skills.list`, `sia.prompts.list`. Load only the
   skills/prompts the task needs (progressive disclosure).
4. Create/open a workspace; record objectives, questions, assumptions.
5. Gather evidence through discovery tools/adapters (network only with
   explicit permission); store claims with provenance and epistemic labels.
6. Design experiments; build your own execution graph; run, inspect
   intermediates, revise. Predefined workflows are optional templates.
7. Validate: exact evaluators, reference values, invariants, holdouts,
   contradiction checks. Preserve negative results.
8. Export artifacts with provenance (PROV/RO-Crate); report limitations,
   failures, and what remains unverified.

Integration examples for SDK/CLI/MCP/REST hosts live in `examples/`
and `docs/`. A host without MCP can use CLI/SDK/REST with
identical SRP semantics.

## Phase II instruments (0.2.0)

Discover the 202 tools dynamically; do not hard-code lists. Typical
Phase II composition (optional, agent-directed): register a research
task + rubric (`sia.task.*`), register an evaluator (`sia.evaluator.*`),
seal the final split (`sia.sealed.*`), explore candidates
(`sia.discovery.candidate_tree`, `sia.discovery.ucb_rank`), run
ablations/replications (`sia.ablation.*`), manage the campaign
(`sia.campaign.*`), inspect the run (`sia.inspector.*`), then publish
with claim-evidence audit (`sia.publishing.*`) and deterministic review
checklists (`sia.review.*` — not expert peer review). Network adapters
need explicit permission; for OpenAlex pass a polite-pool contact email
(`mailto` parameter or `SIA_OPENALEX_MAILTO`) — Sia ships no default
identity. Behavioural evaluation of skills with a host agent is blocked (no paid
model authorized; scripted-solver proxy only); do not claim it.
