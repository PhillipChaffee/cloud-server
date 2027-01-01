# Service layout and Terraform state

Plan, change and recover one service together. Give each a directory,
provider configuration, lock file, state and credentials. Obsidian owns
its server and firewall. A brain server would have its own root.

## Find or add a service

| Directory | Contents |
| --- | --- |
| [infra](../obsidian/infra/) | Terraform root, lock, first boot, plan tests |
| [image](../obsidian/image/) | Packer build and pins |
| [ops](../obsidian/ops/) | Guest files and policy example |
| [tools](../obsidian/tools/) | Mac build and release checks |
| [tests](../obsidian/tests/) | Offline and live checks |
| [docs](../obsidian/docs/) | Service runbooks |
| [shared](../shared/) | Management commands, tests, CI |
| [Root docs](./) | Shared conventions |

1. Use a stable public name like `brain/` or `dns/`. Create only needed
   directories. Assign each resource one owner. Modules use caller state.
   Keep them in `<service>/modules/` until two roots need them, then use
   `shared/modules/`.
2. Update the [index](../README.md) and [offline CI](../.github/workflows/validate.yml).
   The [runner](../shared/server.py) checks Obsidian releases. Extend it
   before registering another workflow's inputs and review procedure.

Branches, clones and worktrees sharing a service name and Drive folder
on this Mac share a deployment. Give persistent labs separate roots and
state. Review state migration before renaming or moving a backend.

## Select Proton Drive on one Mac

Use a private FileVault Mac, Python 3.11+ and Terraform 1.16.2. In Finder,
copy the exact absolute path of the signed-in
[Proton Drive](https://proton.me/support/drive-macos-guide)
under `~/Library/CloudStorage/` into this example. Never substitute a
new folder or a signed-out copy.

```bash
umask 077
export PROTON_DRIVE_ROOT="$HOME/Library/CloudStorage/ProtonDrive-<account>"
./server status obsidian
```

Check other accounts, old folders and unsynced changes. Confirm a new
project or verify existing state. Never initialize an empty replacement.

```bash
./server init obsidian
./server status obsidian
```

`init` installs the locked provider, creates private directories under
the existing Drive and sets absolute [local backend](https://developer.hashicorp.com/terraform/language/backend/local)
paths without creating servers. In Finder,
[keep the folder offline](https://proton.me/support/proton-drive-macos-on-demand-sync).
Check sync health before each operation.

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

Proton holds resource state. The `terraform.tfstate` in `TF_DATA_DIR`
holds backend metadata. The runner sets and checks `path` and
`workspace_dir`. Use only the `default` workspace, 0700 directories and
0600 data files.
[State and plans can contain secrets](https://developer.hashicorp.com/terraform/language/manage-sensitive-data).
Proton encrypts synced copies. Local apps with your permissions can read
them. Keep account paths, state and evidence out of Git and CI.

## Run and verify changes

- Use [deployment](../obsidian/docs/deploy.md) from a reviewed checkout.
  Use a new `RUN` per build or plan. Plans, credentials and providers stay
  outside sync. Only plan and apply pass the runtime token to Terraform.
- Use one writer. Never run Terraform directly on live roots. The runner
  and Terraform locks protect only this Mac. Block edits elsewhere.
  Unexpected copies, locks, missing state or changed fingerprints stop
  the runner. Local `status` cannot verify sync, account or provider health.
- After each write verify state and release on Proton Web. If unsynced,
  preserve files and fix sync before proceeding. Never reapply to upload.
  Check [version retention](https://proton.me/support/version-history)
  and practice restoring a disposable file. No separate job encrypts or
  backs up state. Sync or account loss and expiry limit recovery.

## Recovery

Stop writers. [Recover Terraform state](terraform-state-recovery.md)
from Proton versions. [Hetzner backups](../obsidian/docs/recovery.md)
restore the disk. Store device decryption material separately.
