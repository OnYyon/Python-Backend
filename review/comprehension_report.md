**What this proposes**

The README walks students through running Course Service locally and demonstrating role-based access and duplicate request handling in Swagger. ADR-004 explains why the service separates HTTP handling, business rules, and storage.

**How the existing system works, per this document**

The application injects an in-memory repository and a local student directory into its services. A transaction lock protects the attempt limit, and a snapshot allows rollback. Starting a check records the queued run, outgoing message, and repeat response together. Checks remain queued during the demo because the background sender and checker are disconnected.

**Findings**

- **Major — Lines 37–39.** Step 3 ends with the student viewing the course. Step 4 asks the reader to enroll the student without saying which role can do so. Specify the required role before the enrollment request.
- **Nit — Lines 38–39.** The walkthrough omits the assignment creation and check listing endpoints. Naming both would let readers follow the sequence and verify the single queued run without searching Swagger.
- **Nit — Lines 11 and 85.** The launch command enables automatic reload, but the warning that reload erases demo data appears only near the end. Repeat it beside the launch command.
