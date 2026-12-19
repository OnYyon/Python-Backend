**What this proposes**

The lab walks readers through starting PostgreSQL, loading a demo dataset, and checking access with four tokens. It demonstrates migration reversibility and compares query counts across two databases.

**How the existing system works, per this document**

An injected repository takes priority. Otherwise, `DATABASE_URL` selects SQL storage, and the service defaults to memory. The SQL repository serializes writes and filters courses by access rights.

**R1 · Major · Lines 72–86**

The experiment reports SQLite and PostgreSQL results, but setup configures only PostgreSQL. Explain whether `measure` runs both backends or show how to configure and seed SQLite. The test instructions describe temporary databases only for pytest.

**R2 · Nit · Lines 21–30, 86**

The table shows that `student2` sees no published courses. State which student is enrolled and how enrollment controls visibility so readers can interpret the results.

**R3 · Nit · Lines 39, 49**

The document advises running one Outbox sender without identifying how to start it or whether the application starts it automatically. Link the sender configuration and clarify whether the local demo needs it.
