---
name: add-cloud-service
description: Use when adding a new service folder, server setup or independent Terraform root to cloud-server, including ports from another repository.
---

# Add a cloud service

Implement and test locally by default. For a design or plan request, stop
there. Keep changes to an existing service with its current owner.

## Scope the service

Read [the layout](../../../docs/layout.md#find-or-add-a-service). Name the
service, owned resources, external dependencies, allowed traffic, secret
holders and one observable success case. Resolve consequential gaps before
building. Treat outside blueprints as references. Verify any reused revision
and keep implementation in this repo.

## Build one working path

Use a branch off current main. Start with a failing acceptance test. Add
only the folders the service needs. Choose boot and recovery steps for the
workload. A firewall alone needs neither Packer nor guest scripts.

Choose how [the CLI](../../../shared/server.py) will review changes.

| Lifecycle | Integration |
| --- | --- |
| Fresh manifest, inventory and variables per plan | Implement `tools/release.py check RUN MODE` before adding `INPUT_STEMS`. Check allowed resources and modes. |
| Resumable setup or different inputs | Dispatch to a service driver. See [brain](../../../brain/tools/driver.py) for run identity and recovery. |

Expose only supported actions. Bind approval to the project, inputs, state
and exact saved plan. Point every reader, writer and lock, including setup
and recovery, at the same per-service Proton state. Keep runs private on
the Mac. Worktrees share deployments.

Update CLI help, [the index](../../../README.md), concise operating and
recovery steps, and [validation](../../../.github/workflows/validate.yml).

## Prove it locally

Use disposable homes outside Git, separate state and fake credentials.
Real plans can contact providers. Check Mac and Linux provider hashes,
backend-disabled read-only init, mocks and existing services. Exercise the
packaged workload, rejected plans, lock contention, interrupted recovery
and a clean follow-up plan.

From the repo root, replace `uptime` with the new Terraform service.
[This probe](scripts/check_status.py) corrupts one synthetic state at a time.
Only its owner should refuse offline status.

```sh
python3 -IB .agents/skills/add-cloud-service/scripts/check_status.py uptime obsidian brain
```

## Hand off

Report what passed, what was simulated and what remains unverified.
Ask separately for each outstanding choice. “Run a disposable trial?”
“Open a PR?” Honor existing approval for this scope.

- **Trial.** Confirm price, project, inventory, isolated trial roots and
  teardown. Use synthetic data and private prompts. Keep disk consent
  separate. On interruption preserve evidence and reconcile before retry.
  Retire only proven trial IDs, even on failure. Verify baseline inventory,
  peers and listeners before clearing disposable files.
- **PR.** Check secrets and the diff. Explain scope, risk and proof. Watch
  CI and reviews. Merge only on request after independent verification of
  the current head. Production needs separate approval.
