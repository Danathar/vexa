- **CRM readiness now checks Postgres.** The CRM serves `GET /ready`, which answers 503 with
  `"reason": "database_unavailable"` while the database does not answer, and Helm points the readiness
  probe there. `GET /health` stays liveness only, so a database outage takes the replica out of
  service without restarting it.
