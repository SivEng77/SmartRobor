# Secure Participant Session Recovery Guide (V7.7.2)

## Three Distinct Identifiers (Never Conflated)
1. **Participant ID (`P-XXXXXXXXXX`):** Pseudonymous research identifier shown in exports and admin tables. **Cannot authenticate or unlock a session by itself.**
2. **Private Resume Credential (`RSM-...`):** High-entropy recovery secret stored server-side only as a salted SHA-256 hash. Required together with `Participant ID` (or `Session ID`) to recover an evaluation after closing a browser or switching devices.
3. **Private Withdrawal Code (`WDR-XXXX-XXXX-XXXX`):** High-entropy deletion secret stored server-side only as a salted SHA-256 hash. Required together with `Participant ID` to permanently withdraw and delete responses.

## Security & Browser Handling
- Tab-scoped `sessionStorage` enables seamless reload (`F5`) recovery and is automatically cleared when the tab closes or the participant clicks **Exit / Clear Screen**.
- Zero credentials are written to `localStorage`, URLs, analytics, server logs, or exported research files.
- **Session Expiry:** Unsubmitted sessions automatically expire after `session_ttl_hours` (default `72` hours), returning HTTP `410 Gone`.
- **Optimistic Locking:** Concurrent multi-tab edits check `expected_draft_version` and return HTTP `409 Conflict` to prevent silent overwrites.
- **Immutability After Submission:** Submitted evaluations are read-only and cannot be modified.
