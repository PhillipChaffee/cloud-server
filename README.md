# cloud-server

Manage each service from one directory. Each Terraform root has independent
state in the operator's Proton Drive. [Set up the Mac and locate the state](docs/layout.md)
before using [`./server`](server).

| Service | Terraform | Image | Operations | Runbook |
| --- | --- | --- | --- | --- |
| [Obsidian](obsidian/) | [Configuration](obsidian/infra/) | [Packer](obsidian/image/) | [Guest files](obsidian/ops/) | [Deploy](obsidian/docs/deploy.md) |

## Operating a service

Run `./server --help` at the repository root. Only registered services can
run. The commands take the service name as their second argument.

| Command | Effect |
| --- | --- |
| `./server status obsidian` | Inspect local paths and state without contacting Hetzner. |
| `./server init obsidian` | Initialize the private directories and locked Terraform provider. |
| `./server new-run obsidian` | Print a new private directory for a build or plan. |
| `./server plan obsidian` | Check for zero changes using the inputs in `RUN`. |
| `./server plan obsidian --mode create` | Prepare the first deployment for review. |
| `./server plan obsidian --mode refresh` | Prepare a change to firewall destinations only. |
| `./server apply obsidian` | Recheck the saved plan and require interactive confirmation before changing resources. |

Plans query the configured project. Follow the [release gates](obsidian/docs/deploy.md)
before planning a change. Building the image, deploying, enrolling devices
and migrating real notes each require separate approval.

## Testing

Run from the repository root with Python 3.11+ and Terraform 1.16.2.

```bash
python3 -B -m unittest discover -s shared/tests
python3 -B -m unittest discover -s obsidian/tests
bash obsidian/tests/image
bash obsidian/tests/transport
python3 -IB obsidian/tests/database
```

The [pull request checks](.github/workflows/validate.yml) also scan Git
history, lint workflows, shell and Markdown, check local links, run Terraform
tests with a mock provider and validate Packer with synthetic inputs.
They require no project token, access to operator files or deployment.

## Obsidian commissioning

Start with the [offline tests](obsidian/tests/) and
[synthetic migration rehearsal](obsidian/tests/migration.md).

1. [Build and deploy](obsidian/docs/deploy.md)
2. [Restrict access](obsidian/docs/access.md)
3. [Enroll devices with synthetic data](obsidian/docs/enrollment.md)
4. [Prove recovery](obsidian/docs/recovery.md)
5. [Migrate one verified Mac copy](obsidian/docs/migration.md)
