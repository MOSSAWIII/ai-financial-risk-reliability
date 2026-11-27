# Phase 4 — shared temporal validation

This directory separates **prospective protocol validation** from a **retrospective audit** of frozen historical evidence. Neither mechanism reruns an empirical experiment or changes a historical protocol or conclusion.

## Prospective contract

For each new protocol, add `governance/protocols/<id>.json` under the existing frozen `governance/protocol.schema.json` and a matching `governance/protocols/<id>.temporal.json` under `validation/temporal_sidecar.schema.json`. The `protocol_id` values must agree. `ci/pr_fast.py` invokes `validation.protocol_gate.scan_new_protocols()` for this directory only. No existing protocol is silently migrated. There are currently **zero** new protocol records in that directory; the gate has been exercised with synthetic fixtures.

Each sidecar supplies decision and information cutoff instants, the future outcome interval, feature observation/publication/acquisition/availability times, training-label maturity and availability, optional seal/execution/settlement times, and distribution entitlement/credit/amount availability. All prospective instants require an explicit UTC offset. These are **evidence assertions supplied by the protocol author**; the validator checks their internal order, not the truth of an external vendor timestamp. Source archives and fingerprints remain necessary to establish point-in-time provenance.

The shared functions in `temporal.py` enforce: information and included features available by the cutoff; cutoff no later than decision; outcome strictly after decision; mature and available training labels before use; sealed order before decision, then execution, then settlement; and chronological decisions. A distribution has one of three explicit state treatments: `EXCLUDED`, `KNOWN_RECEIVABLE`, or `SETTLED_CASH`. A known receivable requires entitlement and amount knowledge by the cutoff but may be credited later. Settled cash additionally requires a credit by the cutoff. An unknown amount must remain excluded. Protocol-specific scientific questions, market calendars, data-source provenance, split design, and statistical validity are outside this generic temporal validator.

`compare_points` returns an **indeterminate** result for same-day comparisons between a date and a timestamp. It does not invent an intraday ordering from a date-only record. An offset-aware timestamp identifies an instant; a local market-session convention must still be specified by the protocol.

## Retrospective audit

`python validation/legacy_audit.py` performs a read-only check against the dated report in `audits/legacy_temporal_2026-11-27.json`. The `--write` option only creates a report when none exists; it refuses overwrite. The audit reads frozen CSV, JSON, and protocol text and applies the same temporal comparison where the artifact precision permits. It is deliberately separate from `pr-fast`, so routine CI does not reinterpret old scientific claims.

The report distinguishes chronology proven by frozen output, protocol declarations only, and questions that remain undecidable from archived artifacts. C2 grids establish previous-close/decision/open-date/settlement-date order but do not carry an intraday open timestamp or archived point-in-time market availability. G3A output chronology passes, but source-level sample reconstruction is outside this audit. The forecast protocol is declaration-only here. G4.2 has a frozen protocol and build report, while its 959-row transition JSONL is absent from this checkout, so per-transition audit is unavailable. The C2 2025–2026 documentary block remains a block; no audit status turns it into an evaluable result.

## Offline checks

`python ci/pr_fast.py` validates the prospective sidecar schema, scans new protocol pairs, runs synthetic temporal tests alongside the existing allowlist, and protects the prior frozen research/governance/pilot blobs. The retrospective audit is a separate, explicit command. Neither command executes historical research scripts.
