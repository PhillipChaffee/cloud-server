# Recover Terraform state

On interruption, missing or changed state or a Proton conflict, stop
all writers. Never replay a plan, start empty, disable protection or
clear guest identities. Hetzner backups restore the disk only.

## Preserve evidence

Immediately secure any `errored.tfstate` from the working directory or
`obsidian/infra/`. Keep private copies outside Git and CI.

- `$PROTON_DRIVE_ROOT/cloud-server/obsidian/` holds the working
  `terraform.tfstate`. Save it, its backup, conflicting versions and
  matching `releases/<release-id>/`.
- In `~/.local/state/cloud-server/obsidian/`, save `runs/<run-id>/` and
  both markers. Leave them in place. `state-required` fingerprints state.
  `apply-pending` blocks even `status`. The other `terraform.tfstate`
  under `terraform-data/` holds backend metadata only.

## Reconcile with separate owner approval

1. Match Console project, server and firewall IDs to private records
   and Proton states. Compare lineage and serial. Only within one
   lineage does a higher serial mean a newer write.
2. Check partial changes, deletion and rebuild protection, backups
   and attachments, even computed drift. Resolve discrepancies first.
3. Restore only verified state if needed. Confirm state and release
   sync on Proton Web. Never reapply to force sync.
4. After reconciliation, archive affected markers outside the service
   directory. If the approved path changed, also preserve and move aside
   `terraform-data/` to rebuild the cache.

## Verify a fresh steady plan

On the [configured Mac](layout.md#select-proton-drive-on-one-mac), use
only the runner at the clean, reviewed checkout root. Run separately.
Stop on failure or unexpected local serial or backend.

```bash
./server init obsidian
./server status obsidian
RUN="$(./server new-run obsidian)"
export RUN
```

[Fill RUN](../obsidian/docs/deploy.md#assemble-private-input-files) with
the reviewed manifest, variables and fresh inventory. Use Terraform's
project token to fetch all pages unfiltered. Require the verified original
release. Put only `manifest.json`, `vault.tfvars.json` and
`inventory.json` in `RUN`. Keep plan and inventory at most 15 minutes old.

```bash
./server plan obsidian
```

Review drift manually. Require exit 0 and `Verified. No changes.`
before enrollment.
