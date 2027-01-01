# Private Goose brain

One Helsinki CPX42 boots Debian 13, verifies Ubuntu 24.04.5 and installs
an encrypted root. Tailscale carries SSH on TCP 22 and Goose TLS on 3284.
The brain has no vault credentials or mount.

## Inference

Supply the future Agent Gateway's Tailscale IPv4 address at first plan.
Allow only trusted clients to the brain and the brain to that peer on
TCP 3000. The gateway must accept OpenAI-compatible streaming
`POST /v1/chat/completions` for `zai-org/GLM-5.3-Flash` with a dedicated
bearer token (`bg_` and 64 lowercase hex digits). Keep Together credentials
on the gateway. The gateway and provider can read prompts.

HTTP uses the encrypted Tailscale link. [Guest rules](ops/goose.nft)
restrict new connections by `goosehub` to that IP and port on `tailscale0`.
A missing gateway stops inference. The host can still fetch updates and
run Tailscale. Review the tailnet policy separately.

## Disposable trial

Use a private Mac Terminal with tracing off, [Proton Drive](../docs/layout.md),
Git, Python 3.11+, Terraform 1.16.2, hcloud, age 1.4, OpenSSH, Tailscale,
`websockets>=15,<18`, `Pillow>=11` and `zxing-cpp>=3,<4`.

```sh
python3 -IB brain/tests/trial.py
```

Confirm the empty `brain-test` context. Allow TCP 3000 from the trial
to this Mac for synthetic replies. Use a one-use ephemeral Tailscale
key. Review the price before purchase and the exact disk before Return.
Keep the terminal open until it verifies retirement. Charges can continue
after a failure. To retry cleanup, append `--retire TRIAL_ID` to the
same command. Check inventory and revoke trial credentials.

## Operate a lasting brain

Wait for the gateway. Use a dedicated project and its original
`HCLOUD_TOKEN` privately with `HCLOUD_CONTEXT` unset. Prepare a new
Ed25519 public key with its signer loaded, a native age identity
(`age-keygen -pq=false`), its recipient and a new independent backup
path. Keep a separate copy of the identity. Use absolute paths.

```sh
./server init brain
export RUN="$(./server new-run brain)"
./server plan brain --project "$PROJECT" --gateway-ip "$GATEWAY_IP" \
  --ssh-public-key "$OWNER_PUB" --identity "$AGE_IDENTITY" --recipient "$AGE_RECIPIENT"
```

Check the plan, gateway and project. After purchase approval, supply a
one-use non-ephemeral enrollment key and the gateway token privately.

```sh
./server apply brain --approve "$PURCHASE_CODE" --backup "$BACKUP" --unlock-once --ask-keys
```

Compare the live server, disk serial, size and offer hash before Return.
Wait for `setup-verified`. Pair manually with
`./server resume brain --step pairing` and use `/data/goose`.
Server authentication alone cannot prove model access.

## Resume safely

`status` is offline. `new-run` returns the same private run while healthy.
Preserve `active.json`, `runs/`, the pinned installer and both encrypted
recovery files. These recover access. Back up chat data separately.

```sh
./server status brain
./server reconcile brain
```

After interruption, use the original `RUN` from `active.json`.
Reconcile after the writer exits. This checks live IDs and may import
proven resources. Investigate stale locks. Restore missing or rolled-back
state from verified Drive history. Never repeat a purchase, disk
acknowledgment, enrollment or unlock on uncertain evidence.

Follow [recovery stages](https://github.com/PhillipChaffee/personal-ai-setup/blob/603fa0c29ba7a6c22836d9a51a31ce30354e8cd8/skills/setup-hetzner-brain/references/netboot.md)
using `./server resume brain --step STEP`. The `together` step takes
`BRAIN_GATEWAY_TOKEN`. Reboots require another approved unlock.
`./server destroy brain` only plans retirement. Review all IDs before
adding `--approve "$DESTROY_CODE"`.
