# Deployment and Installation Runbook

## 1. Status

This is a planning/runbook template. The SRS requires a hybrid local/cloud deployment, but the exact hosting provider, local runtime, packaging method and final hardware have not yet been selected. Do not treat example commands or technologies in this file as approved deployment choices.

## 2. Pre-deployment checklist

- [ ] Confirm approved technology stack and architecture.
- [ ] Inspect the existing touchscreen and determine whether it includes a computer.
- [ ] Confirm Windows version and hardware compatibility.
- [ ] Confirm local network, Wi-Fi and Ethernet availability.
- [ ] Select and test compatible 80 mm thermal printer.
- [ ] Confirm UPS and safe shutdown arrangements.
- [ ] Select cloud hosting and secure remote access approach.
- [ ] Define local and cloud database responsibilities.
- [ ] Configure encrypted backups and test restoration.
- [ ] Validate Kenyan tax configuration with an appropriate adviser/source.
- [ ] Review privacy, security and records-retention obligations.
- [ ] Create individual staff accounts and least-privilege permissions.
- [ ] Complete offline and sync acceptance tests.
- [ ] Train staff and document shift-opening/closing procedures.

## 3. Environment configuration

- Keep secrets in protected environment variables or a secrets manager.
- Never commit production passwords, API keys, database credentials or signing keys.
- Use separate development, test and production configurations.
- Disable debug mode in production.
- Enforce HTTPS for remote/cloud access.
- Restrict database network exposure.
- Configure logs, health checks, disk-space alerts and sync monitoring.
- Document software version and device identity for each installation.

## 4. Release procedure

1. Back up the current environment and verify the backup.
2. Review the release notes and migration plan.
3. Test the release in a staging/test environment.
4. Confirm a rollback or recovery plan.
5. Deploy during an approved maintenance window.
6. Apply reviewed migrations.
7. Verify login, permissions, order entry, payment recording and receipt output.
8. Verify offline operation.
9. Verify cloud sync and remote management access.
10. Record release version, deployment time, operator and test outcome.

## 5. Rollback and incident response

Do not blindly reverse database migrations or restore an old backup over newer business transactions. Stop affected writes if data integrity is at risk, preserve logs and current data, assess the issue, and use the documented recovery procedure with management approval.

Record incident timeline, affected devices, transaction range, recovery actions and reconciliation required.
