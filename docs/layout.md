# Organize a server deployment

Use the name under `infra/` to identify one deployment everywhere. A
deployment is a set of resources you plan, change and recover together.
For example, `obsidian` owns its server and firewall. Changing the brain
server should never need the Obsidian state file.

## In Git

Start in `infra/<name>/`. Follow the same name across the other directories.
Only add the parts a deployment needs.

| Path | Contents |
| --- | --- |
| [infra/obsidian/](../infra/obsidian/) | Terraform root, provider lock file, first-boot template and plan tests |
| [image/obsidian/](../image/obsidian/) | Packer build and package pins |
| [ops/obsidian/](../ops/obsidian/) | Files installed on the server and example access policy |
| [tools/obsidian/](../tools/obsidian/) | Mac-side build and release checks |
| [tests/obsidian/](../tests/obsidian/) | Offline tests and instructions for live checks |
| [docs/obsidian/](obsidian/) | Deployment, access, recovery and migration guides |

Choose a stable name you are comfortable publishing. Use lowercase
letters, digits and hyphens. Add one row to the [index](../README.md).
Keep account IDs, regions, hostnames and branch names out of the directory
convention so replacing a machine leaves its state location unchanged.

- A future `infra/brain/` would have its own provider configuration, lock
  file, credentials supplied at runtime and independent plan.
- A persistent test installation would get its own root such as
  `infra/obsidian-lab/` and its own state. The disposable Packer trial
  does not need a permanent Terraform root.
- When two roots need the same Terraform code, extract it into
  `modules/<name>/`. A module uses the state of the root that calls it.
  A resource shared by multiple deployments must have one owner. For
  example, a shared DNS zone could live in its own `infra/dns/` root.

Use the default Terraform workspace per root. Run Terraform for a single
root at a time. A branch, worktree or second clone of this repo points to
the same infrastructure when given the same state and credentials.
Treat a deployment rename as a state migration, never a fresh install.

## On the Mac

Keep one private working directory per deployment on a FileVault-protected
disk. The paths below are a convention. This repository does not create
them or configure a backup job.

```text
~/.local/state/cloud-server/
├── obsidian/
│   ├── terraform.tfstate
│   ├── terraform.tfstate.backup
│   ├── terraform-data/
│   ├── outbox/
│   ├── releases/<release-id>/
│   └── runs/<run-id>/
└── brain/                         # example of an independent deployment
    └── terraform.tfstate
```

For the Obsidian [deployment procedure](obsidian/deploy.md), set the
following paths from one directory. Use a fresh run ID for each build
or plan cycle. Keep the follow-up plan with the plan it verifies. Use
absolute paths after expanding `$HOME`.

| Setting | Path under `$HOME/.local/state/cloud-server/obsidian/` | Purpose |
| --- | --- | --- |
| `STATE_FILE` | `terraform.tfstate` | Same file for every change |
| `TF_DATA_DIR` | `terraform-data/` | Backend settings and provider cache |
| `RUN` | `runs/<run-id>/` | Private inputs, inventory and saved plans |
| Release | `releases/<release-id>/` | Manifest, receipt and recovery record |
| Pending backups | `outbox/` | Encrypted files awaiting upload confirmation |

Keep this directory outside Git, iCloud, Proton Drive and other synced
directories. Use owner-only directories (0700), private data files (0600)
and `umask 077`. FileVault protects the disk at rest. Terraform still
writes readable local state. [Saved plans can include sensitive values](https://developer.hashicorp.com/terraform/language/manage-sensitive-data)
too.

The [local backend](https://developer.hashicorp.com/terraform/language/backend/local)
uses an operating system lock. Only one Mac should manage a deployment.
Always supply the absolute `path` during backend initialization. Setting
`TF_DATA_DIR` alone does not relocate the state file. Without a configured
path Terraform can write state next to the code. Git ignore rules only
reduce accidental commits.

These shell variables define the private Obsidian paths for the runbook.

```bash
base="$HOME/.local/state/cloud-server/obsidian"
STATE_FILE="$base/terraform.tfstate"
export TF_DATA_DIR="$base/terraform-data"
```

The [initialization step](obsidian/deploy.md#review-and-apply) passes
`-backend-config="path=$STATE_FILE"`. The shell assignments alone do
not select a state file. Keep the Packer build directory under `runs/`
on this same private disk.

## In Proton Drive

Use the active, private Proton Drive folder in Finder. The example starts
at that folder. Never create a directory that merely has the same name.

```text
Proton Drive/
└── Backups/cloud-server/
    ├── obsidian/
    │   ├── <UTC-time>-<unique-id>.tar.age
    │   └── <later-UTC-time>-<unique-id>.tar.age
    └── brain/
        └── <UTC-time>-<unique-id>.tar.age
```

The proposed backup procedure keeps the live state available even when
[Proton Drive files are online only](https://proton.me/support/proton-drive-macos-on-demand-sync).
Test recovery with synthetic data before relying on it.

1. Select the signed-in [Proton Drive location](https://proton.me/support/drive-macos-guide)
   on this Mac. Store the path in private operator settings. Recheck it
   after signing in again. Old folders can remain after sign-out.
2. Keep the existing state safe before a change. After a state-writing
   operation exits, preserve the resulting state even on partial failure.
   Keep other writers stopped during the copy. Record any incomplete
   operation so the copy cannot be confused with a verified release.
3. Include the state, deployment name, account or project identifier,
   state lineage and serial, source revision and matching release record
   when available. Leave out provider caches, locks, saved plans and raw
   logs. Never add separate credentials or vault data. Keep the state
   intact even if a provider stores sensitive values in it. Treat the
   whole bundle as confidential.
4. Stream the archive through [age](https://github.com/FiloSottile/age)
   using a dedicated public recipient. Keep the recovery key separately
   so losing this Mac or access to a synced device does not lose the key.
   Finish encryption in `outbox/` before copying ciphertext into Proton Drive.
   Give every backup a new name. Never replace a known-good copy.
5. A successful local copy only means the file is queued for sync. Check
   it arrived in Proton Drive using a separate view of the account. If sync
   fails, retain the local state and encrypted archive. Retry the transfer,
   never the Terraform apply. Synced deletion can remove cloud copies too.

## Recovery

Stop changes. Download a known-good archive and decrypt it into a new
private directory outside every sync folder. Check the deployment,
project, state lineage, serial and resource IDs against the provider and
private records. A higher serial only indicates a newer state within
the same lineage. Investigate any incomplete operation or mismatch.

Preserve any current state before restoring. Reinitialize with the
verified path, rebuild the provider cache and use a fresh plan to check
the result. Stop on unexpected changes. Never apply an old saved plan or
start from empty state to recover an existing deployment.

The [server backup](obsidian/recovery.md) restores the machine's disk.
The Proton copy restores Terraform's record of the machine. Keep the
device encryption recovery material separately.
