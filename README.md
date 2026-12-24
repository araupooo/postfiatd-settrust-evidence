# Postfiatd SetTrust (TrustSet) evidence pack

SetTrust transactor rules at a pinned commit: transaction
format with no feature gate of its own, TrustSet flag mask,
ltRIPPLE_STATE trust-line object, preflight limit-amount
checks (native, bad-currency, negative, missing issuer)
and deep-freeze flag gating, delegate granular
permissions, preclaim auth, self-line, missing-destination,
disallow-incoming, pseudo-account, and freeze/deep-freeze
invariants, apply line creation and deletion,
reserve/owner-count transitions, balance sign, quality
in/out handling, and result codes.
Evidence: `evidence/2026-12-25-settrust/` (REPORT.md,
INDEX.md, harness/model.py, scripts/verify-upstream-pin.sh,
unedited logs, MANIFEST.sha256, clean-clone transcript
archived in repo; the clean-clone check also runs in
CI). CI: harness, upstream pin, manifest, tamper
detection, clean clone; separate tamper-abort
expected-failure workflow. `ci-evidence.md` at the
repository root archives the verification evidence for
this pack: harness result and digest, manifest and
tamper checks, and clean-clone evidence.
