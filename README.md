# cloud-server

Recover [Terraform state](docs/terraform-state-recovery.md),
[a lost device](obsidian/docs/replace-device.md) or
[a server](obsidian/docs/recovery.md).

## Operating a service

[Configure Proton Drive](docs/layout.md) per service. From the root run
[`./server --help`](server). Use registered services only.
`status` checks local state offline. Plans contact Hetzner.

[Run a disposable trial or operate the private Goose brain](brain/README.md).

To add a service, use [`$add-cloud-service`](.agents/skills/add-cloud-service/SKILL.md).

## Testing

Use Python 3.11+ and Terraform 1.16.2 from the root.

```bash
python3 -B -m unittest discover -s shared/tests
python3 -B -m unittest discover -s brain/tests
python3 -B -m unittest discover -s obsidian/tests
bash obsidian/tests/image
bash obsidian/tests/transport
python3 -IB obsidian/tests/database
```

[CI](.github/workflows/validate.yml) scans history, lints workflows, shell
and Markdown, checks links, mocks Terraform and validates Packer without
operator files, cloud credentials or deployment.

## Obsidian commissioning

Pass [tests](obsidian/tests/) and
[migration rehearsal](obsidian/tests/migration.md).
Approve each stage separately.

1. [Build and deploy](obsidian/docs/deploy.md)
2. [Restrict access](obsidian/docs/access.md)
3. [Enroll with synthetic data](obsidian/docs/enrollment.md)
4. [Prove automatic backup recovery](obsidian/docs/recovery.md)
5. [Migrate a verified copy](obsidian/docs/migration.md)
