# Stage 8 — Intermediate zoom out

- I1 Major. The N+1 experiment uses one database per invocation. Give SQLite migration, seed and measurement instructions or omit its results.
- I2 Nit. Data and relationships should state that the receiver must deduplicate by check UUID. The service cannot guarantee this.
- I3 Nit. Transactions and N+1 need no alternative locking design or SQL pagination under this assignment. Keep the serialization tradeoff and mention that one SELECT can load all visible courses.
