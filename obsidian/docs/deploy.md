# Deploy one private vault

Get separate owner approvals for paid trials, deployment, enrollment,
restore and migration. Log proof and gaps. Run commands individually.
Stop on errors, unexpected changes or uncertain responses.

## Prepare and trial the snapshot

1. [Prepare Mac](../../docs/layout.md). Verify signatures and locks.
   Require Terraform 1.16.2, hcloud provider 1.72.0, Packer 1.16.3,
   hcloud plugin 1.9.0 and hcloud CLI (tested 1.69.0) on PATH.
   Use default endpoints and one private vault `HCLOUD_TOKEN` via environment.
   Pass offline tests and guest rehearsals including `members.py`.
2. Verify account security, Console recovery, project isolation, quota and
   Mac key. Approve German software-only snapshot and builder/image/clone
   costs. Never snapshot the running vault.
3. Precreate build firewall without rules or selectors. Exclude other matches.
   Keep attached until temporary servers are gone.

```bash
RUN="$(./server new-run obsidian)"
export RUN
```

In `RUN` create only `build.json`. Use decimal strings for `base_image_id`
(verified Ubuntu 24.04 x86) and `build_firewall_id`. Use
`git rev-parse --short=12 HEAD` for `revision` (12 lowercase hex digits).

```bash
python3 obsidian/tools/bake.py prepare "$RUN"
packer init obsidian/image
packer fmt -check obsidian/image
packer validate -var-file="$RUN/build.pkrvars.hcl" obsidian/image
packer build -var-file="$RUN/build.pkrvars.hcl" obsidian/image
```

- Match VNC `PASS RUN_ID SERVER_ID DIGEST` to variables and builder ID.
  Within 20 minutes atomically rename a file with that line to `$RUN/receipt`.
- Require identity check, `hcloud server shutdown --wait` and independent
  `off` confirmation before Packer repeats shutdown.
- Require success, `receipt.accepted` and matching manifest. Inspect unbooted
  copy. Boot two disposable clones with separate synthetic keys. Verify
  cloud-init, distinct machine IDs, host keys and cookies, exact authorized
  keys and no enrollment.
- Reconcile servers, IPs, keys, firewalls and images even on failure. Retain
  protected verified snapshot, prerequisites and original build directory.

## Assemble private input files

Approve project, snapshot and costs. Preserve each run. Start every plan
in a fresh `RUN` with exactly three files.

```bash
RUN="$(./server new-run obsidian)"
export RUN
```

Copy reviewed `manifest.json` unchanged. Supply `vault.tfvars.json`.

- Original `revision` and `run_id`, pinned approved `image_id` and Mac
  `key_id` (decimal strings). Match approved Ed25519 key independently,
  including `key_fingerprint` (lowercase colon-separated MD5, no prefix).
- Start `initial_endpoints` and `egress` equal. Freeze the former.
  Both need nonempty `https`, `dns`, `ntp` arrays of unique IPv4 /32
  strings. Count DNS twice toward 500 destinations.

Fetch `inventory.json` with Terraform's project token. Privately combine
all fresh Hetzner pages verbatim without wrappers or filtering.

- `image` from `GET /images/{image_id}` including deletion and protection.
- `server_type` from `GET /server_types?name=cx23`, one CX23 with
  [availability](https://github.com/hetznercloud/hcloud-go/blob/main/hcloud/schema/server_type.go).
- Arrays `ssh_keys`, `servers`, `firewalls` from `GET /ssh_keys`,
  `GET /servers`, `GET /firewalls` respectively.

Independently verify these trusted inputs.

- Owner's `approved_project_id` and Console `observed_project_id` as
  decimal strings. Verify project token, image and key ownership.
- `quota_ok` true only after confirming Helsinki quota and stock.
  `captured_at` actual UTC collection time (ISO 8601).
  Plan and inventory expire after 15 minutes.
- `approved_digest` from verified original receipt.
- `release` null only on first create. Verify empty state, no prior release,
  servers or firewalls against history and backups. Otherwise copy verified
  original release. Never guess.

## Review and apply

Check project and Finder sync. Keep the token through apply. Verify
backend, `default` workspace and refreshed untargeted plan.

```bash
./server status obsidian
./server plan obsidian --mode create
```

1. Secure `vault.plan` (create/refresh) or `steady.plan` with `plan.json`.
   Match embedded configuration and lock to checkout, parsed JSON to fresh
   Terraform 1.16.2 `show -json`. Check origin and CLI overrides separately.
2. Compare plan to source. JSON hides reference arithmetic. After `main.tf`
   edits review both resources and firewall assignment before updating
   `MAIN_SHA256`. Require two creates, direct inline firewall ID, four
   restricted egress rules, deletion/rebuild protection, no public ingress
   or provisioners.
3. `review.json` binds plan, inputs, credential fingerprint and state to
   service and path. Apply once. Recheck displayed plan and confirm privately.

```bash
./server apply obsidian
```

Check actual IDs, effective firewall, both protections, seven rotating
daily backups and Proton sync. Under
`$PROTON_DRIVE_ROOT/cloud-server/obsidian/releases/<release-id>/` save
manifest, accepted receipt, project ID, source revision, state lineage
and serial. Save immutable private `release.json` with verified output
strings `server_id`, `firewall_id`, approved `image_id`, receipt `digest`,
sorted creation plan `initial_endpoints` and planned `user_data` provider hash.

Verify server ID. Use protected owner Console password reset for temporary
VNC root. Keep recording, SSH and enrollment off.

1. Require successful first-boot `vault-bootstrap.service` and setup
   `cloud-init status --wait` reporting `done`.
2. Require `/etc/vault/ready`, nonempty `/etc/netplan/50-cloud-init.yaml`
   and `/etc/cloud/cloud-init.disabled`. Verify error-free
   `cloud-init status --long` reports `disabled-by-marker-file` before
   reboot and stays disabled afterward. Never fabricate markers.
3. Check IPv4 route, guard, database and blocked metadata with empty set.
4. Even on failure run `passwd -l root` and verify lock via
   `passwd -S root` before logout.

[Repeat assembly](#assemble-private-input-files) with unchanged manifest
and variables, fresh inventory and original release. Require exit 0 and
`Verified. No changes.`

```bash
./server plan obsidian
```

For approved firewall destination changes only, [refresh in place](relay-and-certificate.md).

## Interruptions and later approvals

If interrupted preserve evidence and [recover state](../../docs/terraform-state-recovery.md).
`apply-pending` blocks retries.

After steady verification approve policy and certificate name before
[enrollment](access.md).
Require approved [restore](recovery.md) and [source verification](migration.md)
before migration.
