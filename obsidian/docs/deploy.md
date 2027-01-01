# Deploy one private vault

This runbook requires separate owner approval for each paid trial, production
deployment, enrollment, restore drill and migration. Keep evidence for each
gate. Stop on a failed check, unexpected change or uncertain provider response.

## Prepare and trial the snapshot

1. Run the offline tests and guest rehearsals with all runtime files, including
   `members.py`. Verify tool signatures, locked packages, account security,
   console recovery, project isolation, quota, price and the approved Mac key.
   Confirm acceptance of a software-only snapshot in Germany. Never snapshot
   the running vault. Get approval for builder, image and clone costs.
2. Follow the [Mac setup](../../docs/layout.md) to select the signed-in
   `PROTON_DRIVE_ROOT` and initialize Obsidian. Use Terraform 1.16.2 with
   the locked hcloud provider 1.72.0. Run from the root of a clean, reviewed
   checkout with `umask 077`. Unset `TF_WORKSPACE`. Keep a private terminal.
   Supply `HCLOUD_TOKEN` only through the private operator environment.
   Unset `HCLOUD_ENDPOINT` and `HETZNER_ENDPOINT` before planning and applying.
   These overrides are invisible in the plan. Clear debug logging and
   extra Terraform CLI arguments. Scope the token to the vault project.
3. Precreate a build firewall with no rules or selectors. Verify no other
   selectors match. Keep it attached until each temporary server is gone.
   Place only `build.json` in `RUN`. Use decimal strings for `base_image_id`
   (verified Ubuntu 24.04 x86) and `build_firewall_id`, and the output of
   `git rev-parse --short=12 HEAD` for `revision`. Require exactly 12
   lowercase hexadecimal characters. Verify Packer 1.16.3
   and hcloud plugin 1.9.0. Install the hcloud CLI (tested with 1.69.0)
   on the same PATH. Both clients must use the same vault token and
   default endpoints. Run commands individually.

```bash
RUN="$(./server new-run obsidian)"
export RUN
```

Stop on failure. Create `build.json` there, then run the build steps.

```bash
python3 obsidian/tools/bake.py prepare "$RUN"
packer init obsidian/image
packer fmt -check obsidian/image
packer validate -var-file="$RUN/build.pkrvars.hcl" obsidian/image
packer build -var-file="$RUN/build.pkrvars.hcl" obsidian/image
```

During the build compare the VNC line `PASS RUN_ID SERVER_ID DIGEST` to
the build variables and actual builder ID. Atomically rename a temporary
file containing that exact line to `$RUN/receipt` within 20 minutes.
The helper checks builder identity, requests a graceful shutdown with
`hcloud server shutdown --wait` and verifies an independent `off` reading
before allowing Packer to continue. A timeout or mismatch fails the build.
The plugin sends another shutdown request to the stopped builder.
Require `receipt.accepted`, successful completion and a matching manifest.
Inspect an unbooted copy. Boot two disposable clones with separate synthetic
keys. Verify cloud-init, distinct machine IDs, host keys and cookies, exact
authorized keys and no enrollment. Reconcile temporary servers, IPs, keys,
firewalls and images on every outcome. Retain only the protected, verified
snapshot and deployment prerequisites. Preserve the original build evidence.

## Assemble private input files

Get owner approval for the specific project, snapshot and current costs.
Preserve the original build directory. Create a new directory for every
plan cycle, including the follow-up check. Stop if either command fails.

```bash
RUN="$(./server new-run obsidian)"
export RUN
```

Put exactly three files in `RUN`. Copy the reviewed `manifest.json`
unchanged, collect `inventory.json` and prepare `vault.tfvars.json`
with the following keys.

- `image_id` is the approved decimal artifact ID string. Pin it permanently.
  Match `revision` and `run_id` to the original build variables.
- `key_id` is the registered Mac key ID as a decimal string. Compare
  `key_fingerprint` (lowercase colon-separated MD5 without prefix) and
  the full Ed25519 public key independently to the approved Mac key.
- `initial_endpoints` and `egress` each contain three nonempty arrays of
  unique IPv4 /32 strings under `https`, `dns` and `ntp`. Start them equal.
  Freeze initial endpoints. Count DNS twice towards 500 total destinations.

Build `inventory.json` with the fields below. Use fresh, complete, unfiltered
project lists, combining **all pages** from the Hetzner Cloud API using the
same project token as Terraform. Keep raw evidence privately. Copy response
properties directly, without their outer response object.

| Field | Evidence |
| --- | --- |
| `image` | `GET /images/{image_id}`, including deletion status and protection |
| `server_type` | Single CX23 object from `GET /server_types?name=cx23`, including [location availability](https://github.com/hetznercloud/hcloud-go/blob/main/hcloud/schema/server_type.go) |
| `ssh_keys` | Array from `GET /ssh_keys` |
| `servers` | Array from `GET /servers` |
| `firewalls` | Array from `GET /firewalls` |

Add the following operator evidence to the same object. The offline check
trusts this evidence. It cannot authenticate the token or reserve capacity.

- `approved_project_id` from the owner's record and `observed_project_id`
  from independently verifying the project and token in Console, both
  decimal strings. Confirm the returned image and key belong to that project.
- `quota_ok` is true only after verifying quota and stock in Helsinki.
  `captured_at` is the actual UTC inventory collection time in ISO 8601.
  Inventory and plan must each be at most 15 minutes old.
- `approved_digest` is the original build digest from the verified receipt.
- `release` is null only before first creation with no prior release record,
  empty managed state, no servers and no firewalls. Verify this independently
  from the private history and backups. Later copy the original release
  object described below. Never reconstruct a missing record by guessing.

## Review and apply

Check Drive sync in Finder. Verify the project and the absence of an
existing deployment before first creation. The runner checks the backend
and `default` workspace, then runs a refreshed, untargeted plan. Keep the
same project-scoped token throughout planning and applying.

```bash
./server status obsidian
./server plan obsidian --mode create
```

The runner generates `plan.json` from the exact saved file in the same
directory. The checker reads `vault.plan` for create and refresh,
and `steady.plan` for steady. It checks the embedded configuration and lock
against the reviewed checkout, runs local Terraform 1.16.2 `show -json`
on that binary and requires an exact match with the parsed `plan.json`.
It validates the freshly rendered plan. A failed render or mismatch stops
the release. Terraform JSON references alone cannot distinguish
a direct firewall ID from arithmetic on that ID. Changes to `main.tf` require
a fresh review of both resources and the firewall assignment before updating
`MAIN_SHA256` in the checker. Reject any provisioners.

Verify exactly two creates, the inline firewall reference, no public ingress,
the four restricted egress rules and both server protections. Review the
source and saved plan together. The JSON checker cannot prove the origin
of a file or detect all CLI overrides. Keep the JSON with its binary plan
and protect both from edits. The local `review.json` binds the plan,
inputs, credential fingerprint and state to this service and path.
Apply only the reviewed file once. Check the displayed plan again and
type the requested confirmation in a private terminal.

```bash
./server apply obsidian
```

Verify the new state reached Proton Drive. Under
`$PROTON_DRIVE_ROOT/cloud-server/obsidian/releases/<release-id>/`,
preserve the build manifest, accepted receipt, project ID, source revision,
state lineage and serial. Record an immutable private `release.json` object
with `server_id` and `firewall_id` strings from verified outputs, `image_id`
from the approved pin, `digest` from the receipt, sorted `initial_endpoints`
from the plan variables and `user_data` from the server's planned values
(the provider hash). Verify the actual IDs, effective firewall, both
protections and seven rotating daily backups.

Before enrollment, verify the server ID and use the owner's protected
Hetzner Console password reset for temporary root access via VNC. Disable
recording and keep the password private. Without opening SSH or enrolling,
verify `vault-bootstrap.service` succeeded on first boot. It requires
`cloud-init status --wait` to report `done` before setup. After setup,
require `/etc/vault/ready`, a nonempty `/etc/netplan/50-cloud-init.yaml`
and the marker `/etc/cloud/cloud-init.disabled`. At this point
`cloud-init status --long` should already report `disabled-by-marker-file`
with no errors. On reboot verify cloud-init stays disabled.
Verify the IPv4 route, guard and database services, and empty
metadata set. Leave metadata blocked. On a failed first boot, investigate
before proceeding and never create the markers manually.
Even on failure run `passwd -l root` and confirm locked
status with `passwd -S root` before logging out. Stop on any failure.

Keep the creation run intact. Follow [input assembly](#assemble-private-input-files)
in a new `RUN` with the same manifest and variables and fresh inventory.
Include the verified original release record. The default mode requires
exit code **0** from Terraform and a successful steady release check.

```bash
./server plan obsidian
```

Keep both saved plans privately. For later approved egress changes coordinate
the [guest and cloud filters](access.md#maintain-relay-and-certificate-access).
Use `./server plan obsidian --mode refresh` with only `egress` changed.
Require only an in-place firewall destination change. Review, then use
`./server apply obsidian`. Repeat sync, inventory and steady checks.

## Interruptions and later approvals

On any interruption preserve state and evidence. Follow the
[state recovery procedure](../../docs/layout.md#recovery). An unresolved
`apply-pending` marker blocks retries. Inspect actual
resources, IDs, attachments, protection and backups in Console and compare
against state and history. Even computed drift such as the firewall reporting
its server attachment after creation needs review. Reconcile under separate
approval, restore verified state if necessary and generate a fresh plan.
Never retry with empty state, disable protection or clear guest identities.
Do not enroll until the steady check passes.

Approve the full policy and certificate name before enrollment. Test the Mac,
iOS and Android with synthetic data. After a completed daily backup, obtain
approval for temporary recovery infrastructure and rehearse restore. Record
the result and independently verify the source before seeking migration
approval. Keep unperformed checks marked pending.
