# cloud-server-

my cloud server setup

## Personal Obsidian sync

Start with the [offline tests](tests/obsidian/) and
[synthetic migration rehearsal](tests/obsidian/migration.md).
Run the Python unit tests from the repository root.

```bash
python3 -B -m unittest discover -s tests/obsidian
```

Follow the approval gates in order. Live trials and deployment require
separate authorization.

1. [Build and deploy](docs/obsidian/deploy.md)
2. [Restrict access](docs/obsidian/access.md)
3. [Enroll devices with synthetic data](docs/obsidian/enrollment.md)
4. [Prove recovery](docs/obsidian/recovery.md)
5. [Migrate one verified Mac copy](docs/obsidian/migration.md)
