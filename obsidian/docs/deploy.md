# Deploy one private vault

Get separate owner approval for each paid trial, production deployment,
enrollment, restore drill and migration. Keep evidence for each check. Stop on
failure, unexpected changes or uncertain provider responses.

## Prepare and trial the snapshot

1. Run offline tests and guest rehearsals with all runtime files including
   `members.py`. Check tool signatures, locked packages, account security,
   console recovery, project isolation, quota, price and the approved Mac key.
   Confirm acceptance of a software-only snapshot in Germany. Get approval for
   builder, image and clone costs. Never snapshot the running vault.
2. Follow [Mac setup](../../docs/layout.md) to select the signed-in
   `PROTON_DRIVE_ROOT` and initialize Obsidian. In a private terminal, work from
   a clean, reviewed checkout root with `umask 077`. Supply `HCLOUD_TOKEN` only
   via the private operator environment. Scope it to the vault project. Unset
   `TF_WORKSPACE`. Before plan and apply, unset `HCLOUD_ENDPOINT` and
   `HETZNER_ENDPOINT`. Plans hide endpoint overrides. Clear debug logging and
   extra Terraform CLI arguments.
3. Use Terraform 1.16.2 and the locked hcloud provider 1.72.0. Verify
   Packer 1.16.3 and hcloud plugin 1.9.0. Install the hcloud CLI (tested
   with 1.69.0) on the same PATH. Both clients need the same vault token
   and default endpoints.
4. Precreate a build firewall without rules or selectors. Verify no other
   selectors match. Keep it attached until each temporary server is gone.

Run commands individually. Stop on failure.

```bash
RUN="$(./server new-run obsidian)"
export RUN
```

Create only `build.json` in `RUN`. Use decimal strings for `base_image_id`
(verified Ubuntu 24.04 x86) and `build_firewall_id`. Set `revision` from
`git rev-parse --short=12 HEAD`. Require exactly 12 lowercase hex digits.

```bash
python3 obsidian/tools/bake.py prepare "$RUN"
packer init obsidian/image
packer fmt -check obsidian/image
packer validate -var-file="$RUN/build.pkrvars.hcl" obsidian/image
packer build -var-file="$RUN/build.pkrvars.hcl" obsidian/image
```

During the build, match VNC's `PASS RUN_ID SERVER_ID DIGEST` to the build
variables and actual builder ID. Within 20 minutes, atomically rename a
temporary file containing that exact line to `$RUN/receipt`.

Before Packer resumes, the helper verifies builder identity, requests graceful
shutdown via `hcloud server shutdown --wait` and independently confirms `off`.
Timeouts or mismatches fail the build. The plugin requests shutdown again on the
stopped builder.

Require build success, `receipt.accepted` and a matching manifest. Inspect an
unbooted copy. Boot two disposable clones with separate synthetic keys. Verify
cloud-init, distinct machine IDs, host keys and cookies, exact authorized keys
and no enrollment.

Always reconcile temporary servers, IPs, keys, firewalls and images. Retain only
the protected, verified snapshot, deployment prerequisites and original build
evidence.

## Assemble private input files

Get owner approval for this project, snapshot and current costs. Preserve the
build directory. Start every plan, including follow-up, in a new directory. Stop
if either command fails.

```bash
RUN="$(./server new-run obsidian)"
export RUN
```

Put exactly three files in `RUN`. Copy the reviewed `manifest.json` unchanged,
collect `inventory.json` and set these variables in `vault.tfvars.json`.

- Permanently pin `image_id` to the approved decimal artifact ID string. Match
  `revision` and `run_id` to original build variables.
- Set `key_id` to the registered Mac key's decimal ID string. Independently
  match `key_fingerprint` (lowercase colon-separated MD5 without prefix) and
  full Ed25519 public key to the approved Mac key.
- Start `initial_endpoints` and `egress` equal. Each needs three nonempty arrays
  of unique IPv4 /32 strings under `https`, `dns` and `ntp`. Freeze initial
  endpoints. Count DNS twice toward 500 total destinations.

For `inventory.json`, combine **all pages** of fresh unfiltered Hetzner Cloud
API lists using Terraform's project token. Copy properties verbatim without
outer wrappers. Keep raw evidence private.

| Field | Evidence |
| --- | --- |
| `image` | `GET /images/{image_id}`, including deletion status and protection |
| `server_type` | Single CX23 object from `GET /server_types?name=cx23`, including [location availability](https://github.com/hetznercloud/hcloud-go/blob/main/hcloud/schema/server_type.go) |
| `ssh_keys` | Array from `GET /ssh_keys` |
| `servers` | Array from `GET /servers` |
| `firewalls` | Array from `GET /firewalls` |

Add operator evidence to this object. The offline check trusts it and cannot
authenticate tokens or reserve capacity.

- Record decimal strings for `approved_project_id` (owner's record) and
  `observed_project_id` (independent Console verification of project and token).
  Verify project ownership of the returned image and key.
- Set `quota_ok` true only after confirming Helsinki quota and stock. Set
  `captured_at` to actual UTC collection time (ISO 8601). Inventory and plan
  must each be at most 15 minutes old.
- Set `approved_digest` to the verified receipt's original build digest.
- Use null for `release` only before first creation. Independently confirm empty
  managed state and no prior release record, servers or firewalls against
  private history and backups. Later copy the original release object below.
  Never guess missing records.

## Review and apply

Check Drive sync in Finder. Before first creation, verify the project and
confirm no deployment exists. Use one project-scoped token through plan and
apply. The runner checks the backend and `default` workspace before a refreshed,
untargeted plan.

```bash
./server status obsidian
./server plan obsidian --mode create
```

The runner generates `plan.json` from the exact saved binary in the same
directory. The checker reads `vault.plan` for create and refresh, `steady.plan`
for steady. It compares the embedded configuration and lock with the reviewed
checkout. It validates a fresh render of that binary using local Terraform
1.16.2 `show -json`. Render failure or any mismatch with parsed `plan.json`
stops the release.

Review source and saved plan together. JSON references cannot distinguish a
direct firewall ID from arithmetic on it. After `main.tf` changes, review both
resources and firewall assignment before updating the checker's `MAIN_SHA256`.
Require exactly two creates, the inline firewall reference, four restricted
egress rules and both server protections. Reject public ingress and any
provisioners.

Keep JSON and binary together and protect both from edits. The checker cannot
prove file origin or detect all CLI overrides. Local `review.json` binds plan,
inputs, credential fingerprint and state to this service and path. Apply only
the reviewed file once. Recheck the displayed plan and type the requested
confirmation in a private terminal.

```bash
./server apply obsidian
```

Verify the new state reached Proton Drive. Under
`$PROTON_DRIVE_ROOT/cloud-server/obsidian/releases/<release-id>/`, keep the
build manifest, accepted receipt, project ID, source revision, state lineage and
serial. Save an immutable private `release.json` with `server_id` and
`firewall_id` strings from verified outputs, approved `image_id` pin, receipt
`digest`, sorted `initial_endpoints` from plan variables and planned server
`user_data` (provider hash). Verify actual IDs, effective firewall, both
protections and seven rotating daily backups.

Before enrollment, verify the server ID. Disable recording. Use the owner's
protected Hetzner Console password reset for temporary VNC root access. Keep the
password private, SSH closed and server unenrolled.

- Verify `vault-bootstrap.service` succeeded on first boot. Setup requires
  `cloud-init status --wait` to report `done`.
- After setup, require `/etc/vault/ready`, nonempty
  `/etc/netplan/50-cloud-init.yaml` and `/etc/cloud/cloud-init.disabled`. Expect
  `cloud-init status --long` to report `disabled-by-marker-file` without errors
  before reboot. Verify cloud-init stays disabled on reboot.
- Verify the IPv4 route, guard and database services, and empty metadata set.
  Leave metadata blocked. Investigate first-boot failures before proceeding.
  Never create markers manually.
- Even on failure, run `passwd -l root` and confirm locked status with
  `passwd -S root` before logout. Stop on failure.

Keep the creation run intact. Repeat
[input assembly](#assemble-private-input-files) in a new `RUN` with unchanged
manifest and variables, fresh inventory and verified original release record.
Default mode requires Terraform exit code **0** and a passing steady release
check.

```bash
./server plan obsidian
```

Keep both saved plans private. For approved egress changes, coordinate
[guest and cloud filters](relay-and-certificate.md).
Change only `egress` and run `./server plan obsidian --mode refresh`. Accept
only an in-place firewall destination change. Review, then run
`./server apply obsidian`. Repeat sync, inventory and steady checks.

## Interruptions and later approvals

If interrupted, stop. Preserve state and evidence.
[Recover state](../../docs/terraform-state-recovery.md). `apply-pending` blocks
retries.

Before enrollment, require a passing steady check and approve the full policy
and certificate name. Test the Mac, iOS and Android with synthetic data. After a
completed daily backup, get approval for temporary recovery infrastructure and
rehearse restore. Record results and independently verify the source before
seeking migration approval. Mark unperformed checks pending.
