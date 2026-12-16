Keep unit, integration and acceptance tests aligned with the SRS requirements and phase
gates.

Run the current unit tests from the repository root:

```powershell
python backend\manage.py test tests.unit --settings=config.settings.test
```

The test settings use an in-memory SQLite database. This supports isolated tests and
does not replace the required PostgreSQL connectivity check.
