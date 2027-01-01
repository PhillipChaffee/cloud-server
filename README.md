# cloud-server

Each service has its own Terraform state in Proton Drive.
[Set up the Mac](docs/layout.md) before using [`./server`](server).

[Obsidian](obsidian/) owns its [Terraform](obsidian/infra/),
[Packer image](obsidian/image/) and [guest files](obsidian/ops/).

For incidents, start with [Terraform state](docs/terraform-state-recovery.md),
[a lost device](obsidian/docs/replace-device.md) or
[server restore](obsidian/docs/recovery.md).

## Operating a service

From the root, run `./server --help`. Use registered service names only.

| Command from the root | Effect |
| --- | --- |
| `./server status obsidian` | Check paths and state locally, without Hetzner |
| `./server init obsidian` | Set up private directories and the locked provider |
| `./server new-run obsidian` | Print a fresh private build or plan directory |
| `./server plan obsidian` | Expect zero changes with inputs from `RUN` |
| `./server plan obsidian --mode create` | Review first deployment |
| `./server plan obsidian --mode refresh` | Plan firewall destination changes only |
| `./server apply obsidian` | Recheck saved plan and require interactive confirmation |

Plans contact the project. Follow the [release gates](obsidian/docs/deploy.md)
first. Get separate approval to build, deploy, enroll and migrate.

## Testing

Run at the root with Python 3.11+ and Terraform 1.16.2.

```bash
python3 -B -m unittest discover -s shared/tests
python3 -B -m unittest discover -s obsidian/tests
bash obsidian/tests/image
bash obsidian/tests/transport
python3 -IB obsidian/tests/database
```

[CI](.github/workflows/validate.yml) also scans history, lints workflows,
shell and Markdown, checks links, mocks Terraform and validates Packer
with synthetic inputs. It needs no project token, operator files or deployment.

## Obsidian commissioning

Start with [offline checks](obsidian/tests/) and the
[migration rehearsal](obsidian/tests/migration.md).

1. [Build and deploy](obsidian/docs/deploy.md)
2. [Restrict access](obsidian/docs/access.md)
3. [Enroll with synthetic data](obsidian/docs/enrollment.md)
4. [Prove automatic backup recovery](obsidian/docs/recovery.md)
5. [Migrate a verified Mac copy](obsidian/docs/migration.md)
