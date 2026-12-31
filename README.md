# cloud-server

Keep each independently managed deployment in its own Terraform root.
Use the [repository and state layout](docs/layout.md) to find its build
files, private state and recovery copies, or to add another deployment.

| Deployment | Terraform | Image | Operations |
| --- | --- | --- | --- |
| Obsidian | [Configuration](infra/obsidian/) | [Packer](image/obsidian/) | [Guide](docs/obsidian/deploy.md) |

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
