# Service layout and Terraform state

## Find or add a service

Per service isolate root, provider configuration, lock, credentials and
state. Choose a stable name and one owner per resource.
[Obsidian](../obsidian/) owns one server and firewall.
[Brain](../brain/README.md) adds a project SSH key and a setup record.

Use only needed folders. `infra/` holds Terraform and first boot,
`image/` Packer and pins, `ops/` guest and policy, `tools/` Mac checks,
`tests/` offline/live checks, `docs/` runbooks. Modules use caller state.
Share via `shared/modules/` at two consumers. Update
[index](../README.md), [CI](../.github/workflows/validate.yml) and
[runner inputs and review](../shared/server.py) before registration.

Clones and worktrees share deployments by Mac, Drive and service.
Separate lab roots and state. Review backend migrations.

## Select Proton Drive on one Mac

At a clean reviewed root use FileVault and [required tools](../README.md#testing).
Privately disable tracing, debug logs and extra CLI arguments.
Unset `TF_WORKSPACE`, `HCLOUD_ENDPOINT` and `HETZNER_ENDPOINT`.
Plans hide overrides.

Use Finder's signed-in [Drive](https://proton.me/support/drive-macos-guide)
path. Reject new or signed-out folders.

```bash
umask 077
export PROTON_DRIVE_ROOT="$HOME/Library/CloudStorage/ProtonDrive-<account>"
./server status obsidian
```

Check accounts, stale copies and sync. Verify state or new project.
Never initialize an empty replacement.

```bash
./server init obsidian
./server status obsidian
```

`init` creates private directories and installs the locked provider.
Use `default` only. Verify absolute
[backend](https://developer.hashicorp.com/terraform/language/backend/local)
`path` and `workspace_dir`.
[Keep downloaded](https://proton.me/support/proton-drive-macos-on-demand-sync).

```text
$PROTON_DRIVE_ROOT/cloud-server/obsidian/
  terraform.tfstate          working state
  terraform.tfstate.backup   previous if available
  releases/                  private recovery records
~/.local/state/cloud-server/obsidian/
  terraform-data/            backend metadata and providers
  runs/<run-id>/             inputs, evidence and plans
  state-required             state fingerprint
  apply-pending              unresolved apply
```

[State and plans may contain secrets](https://developer.hashicorp.com/terraform/language/manage-sensitive-data).
Proton encrypts synced copies. Local apps may read files.
Use 0700 directories, 0600 files. Keep account paths, state and evidence
outside Git and CI.

## Brain state

Use the same roots with `brain` in place of `obsidian`. The Mac keeps
`active.json`, the installer and one `runs/<run-id>/tf-data/`.
Drive holds the state and Terraform backup. Trials use
`brain-trials/<trial-id>` under both roots. Keep `BRAIN_TRIAL` unset for
a lasting brain. Use [brain recovery](../brain/README.md#resume-safely).

## Run and verify Obsidian changes

Use the [runner](../obsidian/docs/deploy.md) exclusively. Only plan/apply
pass Terraform the token. Keep credentials, providers and plans local.
Block other writers. Locks cover one Mac. Stop on unexpected copies,
locks or missing/changed state.

`status` cannot verify sync, account or provider health. Check Finder
before operations and state and release on Proton Web after writes.
Preserve unsynced files. Fix sync first. Never reapply to upload.

## Recovery

Stop writers. Use Proton versions for [state](terraform-state-recovery.md),
Hetzner backups for [disks](../obsidian/docs/recovery.md).
Keep device keys separate. No extra state encryption or backup job.
Check account access and [retention](https://proton.me/support/version-history).
Practice disposable restores.
