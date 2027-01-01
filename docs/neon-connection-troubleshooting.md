# Connection troubleshooting

Use [the execution guide](SKYDIVE_NEON_EXECUTION_GUIDE.md). Never print connection URLs/tokens.

| Symptom | Check and recovery |
|---|---|
| Database not configured | Load root .env.local in the backend process with scripts/load-local-env.ps1; restart. |
| Database unavailable | Verify app username, branch, pooled host, database, password URL encoding, TLS and network access. Never substitute owner. |
| Migration FK/type error | Recheck actual neon_auth.user.id is UUID and primary key; do not modify managed schema. |
| Existing tables but no revision | Stop for schema reconciliation; do not stamp or drop tables. |
| Permission denied | Compare exact grants and role flags with scripts 03/04. Runtime has no managed auth table grants. |
| 401 | Check issuer/audience origin, JWKS URL, token expiry and SDK session. Never disable JWT validation. |
| No OTP | Check required OTP configuration, spam inbox, delivery limits and trusted origin. Do not mark verified manually. |
| Login succeeds but pages fail | Confirm SDK token request, backend /me status, DB grants, and environment reload. |
| Prediction 503 | Check saved bundle checksums and active registry; register/activate via authorized administrator. |
| 409 visit | Duplicate number or constraint conflict; choose a unique chronological number. |
| Readiness green but prediction fails | Readiness currently checks connectivity only; inspect active registry and complete Stage J. |
| Keras warning | Preserve model; record warning and verify existing inference tests. |

Keep sanitized errors, stage, timestamp and HTTP/SQLSTATE codes. No passwords, tokens, medical data, or private keys in screenshots or handoff reports.
