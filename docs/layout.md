# Service layout and Terraform state

One service owns the resources you plan, change and recover together. For
example, Obsidian owns a server and its firewall. Give a future brain server
its own directory, provider configuration, lock file, state and credentials.

## Find or add a service

| Path | Purpose |
| --- | --- |
| [obsidian/infra/](../obsidian/infra/) | Terraform root, provider lock, first-boot template and plan tests |
| [obsidian/image/](../obsidian/image/) | Packer build and package pins |
| [obsidian/ops/](../obsidian/ops/) | Guest files and example policy |
| [obsidian/tools/](../obsidian/tools/) | Mac-side build and release checks |
| [obsidian/tests/](../obsidian/tests/) | Offline tests and live acceptance procedures |
| [obsidian/docs/](../obsidian/docs/) | Deployment, access, recovery and migration |
| [shared/](../shared/) | Management commands, their tests and CI tooling |
| [docs/](./) | Conventions across services |

Use a stable public name like `brain/` or `dns/`. Create only the directories
the service needs. Keep service-specific modules in `<service>/modules/`.
Move reused code to `shared/modules/` once two roots need it. Each resource
must have one owner. A module uses its caller's state.

Add the service to the [index](../README.md), register its input file and
review procedure in [the command runner](../shared/server.py) and extend
[CI](../.github/workflows/validate.yml) with offline tests. The current
runner supports the Obsidian release checks. Extend its checks before
registering a different workflow.

A persistent lab gets its own root and state. A branch, clone or worktree
on this Mac uses the same deployment when given the same service name and
Drive folder. Renaming a service or moving its backend requires a reviewed
state migration.

## Select Proton Drive on one Mac

Install Python 3.11+ and Terraform 1.16.2. Use a private, FileVault-protected
Mac. In Finder, select the active, signed-in [Proton Drive location](https://proton.me/support/drive-macos-guide).
Use its absolute path under `~/Library/CloudStorage/`. Replace the example
path below with the exact folder you selected. Never create a substitute
folder or select an old copy left after sign-out.

```bash
umask 077
export PROTON_DRIVE_ROOT="$HOME/Library/CloudStorage/ProtonDrive-<account>"
./server status obsidian
```

On first setup, confirm the project is new or locate and verify the existing
state. Check for other accounts, old Drive folders and unsynced changes.
Never initialize an empty replacement for an existing deployment.

```bash
./server init obsidian
./server status obsidian
```

Initialization installs the locked provider. It creates the private service
directories under an existing Drive location and sets the [local backend](https://developer.hashicorp.com/terraform/language/backend/local)
to use the following absolute state path. It does not create servers.
Use Finder to [keep the directory available offline](https://proton.me/support/proton-drive-macos-on-demand-sync).
Confirm Drive is healthy before each operation.

```text
$PROTON_DRIVE_ROOT/cloud-server/obsidian/
├── terraform.tfstate          # working state once deployed
├── terraform.tfstate.backup   # previous state when Terraform writes one
└── releases/                  # operator's private recovery records

~/.local/state/cloud-server/obsidian/
├── terraform-data/            # backend settings, workspace data and providers
├── runs/<run-id>/             # inputs, evidence and saved plans
├── state-required             # fingerprint of the last accepted state
└── apply-pending              # present while an apply is unresolved
```

`TF_DATA_DIR` holds Terraform's backend metadata, including a file also named
`terraform.tfstate`. The authoritative resource state is the file in Proton
Drive. The runner sets both `path` and `workspace_dir` at initialization,
checks them on subsequent runs and only allows the `default` workspace.
Use owner-only directories (0700) and private data files (0600).
[State and saved plans can contain secrets](https://developer.hashicorp.com/terraform/language/manage-sensitive-data).
Proton encrypts the synced copy. Local applications with your permissions
can still read the files. Keep the account path, state and evidence out of
Git and CI.

## Run and verify changes

Use [the deployment procedure](../obsidian/docs/deploy.md) from a reviewed
checkout. Keep a separate `RUN` for each build or plan. The runner keeps
saved plans, credentials and provider caches out of the synced folder.
It passes the runtime token to Terraform only for planning and applying.

The command lock and Terraform's state lock protect operations on this Mac.
They cannot coordinate a second computer. The runner stops on unexpected
state copies or locks, missing expected state or a changed fingerprint.
Use one writer, keep other devices
from editing these files, and never run Terraform directly against a live
root. `status` checks the local filesystem only. It cannot confirm sync,
provider health or which account is signed in.

After every write, verify the new state and private release record appear in
Proton Drive on the web. Check [version history](https://proton.me/support/version-history)
and retention for the account. Practice recovery with a disposable file
before relying on it. There is no separate backup or encryption job.
Sync failures, account loss and expired versions can limit recovery.
If changes have not synced, preserve the local files and resolve sync before
another operation. Never repeat an apply to force an upload.

## Recovery

1. Stop all writers. Preserve the current state, any conflicting versions,
   the matching release record and the private run. If Terraform reports a
   persistence failure, secure any `errored.tfstate` in the working directory
   or `obsidian/infra/` outside Git immediately. Never commit it.
2. Inspect the actual project. Compare project ID, resource IDs, state
   lineage and serial with private records and Proton versions. Within a
   lineage a higher serial means a newer write. Verify any partial change,
   including protection, attachments and backups. Investigate mismatches
   before restoring anything.
3. With recovery approval, restore only a verified version to the selected
   working path. Confirm sync. If the runner reports a changed state or
   interrupted apply, preserve the local `state-required` and `apply-pending`
   files with the incident record. Move them out of the service directory
   only after reconciliation. If the path changed, also preserve and move
   aside `terraform-data/` to rebuild the cached backend configuration.
4. Run `./server init obsidian` and `./server status obsidian`. Collect
   fresh inventory and run a new steady plan. Review any changes manually.
   Never replay an old saved plan or start from empty state to recover.

[Hetzner backups](../obsidian/docs/recovery.md) restore the server disk.
Proton versions recover Terraform's record of it. Keep device encryption
recovery material separately.
