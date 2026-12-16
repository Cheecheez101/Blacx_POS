# Offline Operation and Synchronisation

## 1. Requirement

The SRS requires the POS to remain usable during internet outages. Local operation must support order entry, cash payments, manual M-Pesa recording, shifts, stock movements and printing. Transactions must be stored locally and synchronisation must resume when connectivity returns without creating duplicate records.

The exact local/cloud deployment topology is not fully specified in the SRS and requires an explicit architecture decision.

## 2. Required safety properties

- A completed local transaction must not depend on an active internet connection.
- A committed transaction must survive application restart and ordinary network loss.
- Retrying a synchronisation request must not create a second business transaction.
- Payment references and other unique business identifiers must remain unique across devices.
- Financial and stock records must not be silently overwritten.
- Sync failures must be visible and recoverable.
- Every synchronised operation must retain its original actor and event time, plus sync metadata.
- Conflicts must be detected and handled by documented rules, not arbitrary last-write-wins behaviour.

## 3. Recommended design patterns (proposal)

Consider a transactional outbox/change journal:
1. Commit the business transaction and its outbox event atomically in the local database.
2. A sync worker reads pending outbox events.
3. Send events with stable unique IDs and retry safely.
4. Cloud receiver records processed event IDs and applies each event idempotently.
5. Acknowledge successful events and advance a durable cursor.
6. Record failures and conflicts for monitoring and controlled resolution.

This is a design recommendation, not an already-approved implementation detail. Do not implement uncontrolled two-way database copying or naive multi-master replication.

## 4. Conflict policy must be defined

Before production, define conflict handling for at least:
- Product price or catalogue edits made remotely while the POS is offline.
- Employee permission changes during an outage.
- Two devices attempting the same unique payment reference.
- Corrections to a transaction already synchronised.
- Stock adjustments made locally and remotely.
- Clock differences and event ordering.
- A device restored from an old backup and reconnecting.

Financial, payment, audit and stock conflicts should generally be escalated or resolved using explicit business rules; never silently discard one side.

## 5. Identifiers and idempotency

- Generate stable unique IDs locally without requiring a cloud round trip.
- Give every sync event a unique ID.
- Store the event ID and processing result at the receiver.
- Enforce unique constraints for business identifiers such as M-Pesa transaction references.
- Use idempotency keys for retried commands.
- Do not use timestamps alone as unique identifiers or as the only ordering mechanism.

## 6. Operations and observability

Provide:
- Online/offline status.
- Last successful sync time.
- Pending event count and oldest pending event age.
- Failed event list with safe retry controls.
- Conflict queue with authorised resolution.
- Device identity and software version.
- Alerting for prolonged sync failure or local storage problems.

## 7. Required tests

- Create orders and bills with internet disconnected.
- Record cash and manual M-Pesa payments offline.
- Open/close shifts offline.
- Record supported stock movements offline.
- Restart the application while offline and verify committed records remain.
- Restore connectivity and verify sync completes.
- Retry the same event and verify no duplicate.
- Simulate duplicate payment references.
- Simulate sync interruption mid-batch.
- Simulate a conflict and verify it is surfaced rather than silently overwritten.
- Verify audit history and original actor/time are preserved.

## 8. Decisions required

The project owner and technical lead must approve the local/cloud topology, data authority rules, sync transport, conflict policy, local database strategy, device provisioning, monitoring and recovery approach before production deployment.
