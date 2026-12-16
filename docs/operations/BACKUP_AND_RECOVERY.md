# Backup and Recovery Operations

## 1. SRS requirements

The SRS requires encrypted off-device/cloud backups, monitoring, restore capability, recovery procedures and permanent preservation of important business and audit records. It describes backup frequencies of hourly, every six hours and daily in the project requirements context. Exact retention periods and recovery point/time objectives remain open decisions.

## 2. Backup policy to configure

The implementation team must confirm:
- What is backed up locally and remotely.
- Whether backups are full, incremental or transaction-log based.
- Encryption method and key custody.
- Hourly, six-hourly and daily job schedules.
- Retention duration for each backup class.
- Off-device/cloud destination and access controls.
- Backup failure alerts.
- Recovery point objective (RPO) and recovery time objective (RTO).

Do not invent final retention periods or RPO/RTO values. Record approved values in `DECISION_LOG.md`.

## 3. Recovery principles

- A backup is not proven until a restore has been tested.
- Preserve the original backup and record its checksum/identity where supported.
- Restore into an isolated environment first when practical.
- Identify the last known good backup and the business transactions that occurred after it.
- Do not overwrite newer local or cloud transactions without a reviewed reconciliation plan.
- Preserve audit history and transaction identifiers.
- Obtain management authorisation for production recovery.
- Record who performed the recovery, when, why and what was restored.

## 4. Restore test checklist

- [ ] Select a known backup and document its identity/date.
- [ ] Verify backup integrity and decryption access.
- [ ] Restore to an isolated test environment.
- [ ] Verify employee/account records.
- [ ] Verify bills, order items and payment components.
- [ ] Verify unique M-Pesa references.
- [ ] Verify stock balances and stock movement history.
- [ ] Verify shifts, attendance and cash reconciliation.
- [ ] Verify audit history.
- [ ] Verify application startup and report generation.
- [ ] Record elapsed restore time and missing-data window.
- [ ] Document defects and corrective actions.

## 5. Incident record template

- Incident date/time:
- Reported by:
- Affected device/service:
- Suspected cause:
- Last known successful backup:
- Recovery point selected:
- Management approval:
- Recovery operator:
- Data reconciliation performed:
- Outcome:
- Follow-up actions:
