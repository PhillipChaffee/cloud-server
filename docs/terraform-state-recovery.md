# Recover Terraform state

On interruption, conflicts or missing/changed state stop writers.
Never replay plans, start empty, disable protections or clear identities.

## Preserve evidence

Copy privately outside Git and CI. Leave originals intact.

- Immediately secure `errored.tfstate` from working directory or
  `obsidian/infra/`.
- Save Proton working state, backup, conflicts and matching release,
  local run and both [markers](layout.md#select-proton-drive-on-one-mac).
  `state-required` fingerprints the last accepted state.
  `apply-pending` blocks even `status`.
  `terraform-data/terraform.tfstate` holds backend metadata only.

## Reconcile with separate owner approval

1. Match Console project, server and firewall IDs to records and Proton
   versions. Compare serials only within one lineage.
2. Resolve partial changes and drift, including computed values. Check
   backups, attachments, deletion and rebuild protection.
3. Restore only verified state if needed. Confirm state and release on Proton Web.
   Never reapply to sync.
4. Then archive affected markers outside service directory. On approved
   path changes also move aside `terraform-data/`.

## Verify a fresh steady plan

On the [configured Mac](layout.md) run separately. Stop on failure,
unexpected backend or serial.

```bash
./server init obsidian
./server status obsidian
RUN="$(./server new-run obsidian)"
export RUN
```

[Fill RUN](../obsidian/docs/deploy.md#assemble-private-input-files)
with reviewed manifest and variables, fresh inventory and verified original
release. Plan and inventory expire after 15 minutes.

```bash
./server plan obsidian
```

Review drift. Require exit 0 and `Verified. No changes.` before enrollment.
