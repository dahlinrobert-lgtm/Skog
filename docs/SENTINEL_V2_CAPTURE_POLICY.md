# Prospective V2 capture policy (proposed, not enabled)

Only manual main workflow dispatch with explicit metadata-only confirmation. Expected repository, workflow path, checked-out commit and run attempt must match runner context. Environment validation is not independent authentication; a future consumer must independently retrieve the run and artifact metadata from GitHub and pin the artifact digest. No OIDC or cloud permissions required for this pilot.

Reuse frozen_report and checked_cohort from extended pilot to verify the exact historical artifact and all five event identities. Never substitute current footprints for V1. Capture only known acquisition-day GET/POST controls first; reject incomplete pages, cycles, off-endpoint links, mismatched IDs or invalid geometry. Reuse bounded transport with synthetic tests before enabling capture.

Raw scene footprints and IDs must not be published to public artifacts or logs. Before live capture verify repository visibility and authorized artifact access, or choose a restricted store. Public summaries may contain counts and digests only. No raw event geometry, assets, tokens or response bodies persisted. Use run/attempt-specific create-only output, independently pinned digest, and explicit retention decision before any upload. Local create-only is not durable storage or authentication.

No capture workflow exists yet. No raster, Azure write, production or V1 bypass. Historical mismatch remains unresolved.
