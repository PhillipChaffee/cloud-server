mock_provider "hcloud" {
  override_during = plan

  mock_data "hcloud_image" {
    defaults = {
      type         = "snapshot"
      architecture = "x86"
      labels       = { owner = "obsidian", revision = "aabbccddeeff", run_id = "0123456789abcdef0123456789abcdef" }
    }
  }
  mock_data "hcloud_ssh_key" {
    defaults = {
      public_key = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAINdamAGCsQq31Uv+08lkBzoO4XLz2qYjJa8CGmj3B1Ea fixture"
    }
  }
  mock_resource "hcloud_firewall" {
    defaults = { id = "4343" }
  }
  mock_resource "hcloud_server" {
    defaults = { id = "4040" }
  }
}

variables {
  image_id          = "111"
  key_id            = "222"
  key_fingerprint   = "cf:07:be:9d:68:ae:65:54:6d:a0:93:c3:6f:bd:0d:82"
  revision          = "aabbccddeeff"
  run_id            = "0123456789abcdef0123456789abcdef"
  initial_endpoints = { https = ["192.0.2.2/32", "192.0.2.1/32"], dns = ["192.0.2.3/32"], ntp = ["192.0.2.4/32"] }
  egress            = { https = ["192.0.2.5/32"], dns = ["192.0.2.3/32"], ntp = ["192.0.2.4/32"] }
}

run "protect_root_disk" {
  command = plan
  assert {
    condition = (
      hcloud_server.sync.backups && hcloud_server.sync.delete_protection && hcloud_server.sync.rebuild_protection &&
      hcloud_server.sync.image == "111" && hcloud_server.sync.name == "node-01" &&
      hcloud_server.sync.server_type == "cx23" && hcloud_server.sync.location == "hel1" &&
      one(hcloud_server.sync.public_net).ipv4_enabled && !one(hcloud_server.sync.public_net).ipv6_enabled &&
      one(hcloud_server.sync.ssh_keys) == "222" && one(hcloud_server.sync.firewall_ids) == 4343 &&
      output.server_id == "4040" && output.firewall_id == "4343"
    )
    error_message = "Expected a protected Helsinki CX23 with only the pinned key, image, firewall and IPv4."
  }
  assert {
    condition = tomap({ for rule in hcloud_firewall.sync.rule : "${rule.direction}-${rule.protocol}-${rule.port}" => one(rule.destination_ips) }) == tomap({
      out-tcp-443 = "192.0.2.5/32"
      out-tcp-53  = "192.0.2.3/32"
      out-udp-53  = "192.0.2.3/32"
      out-udp-123 = "192.0.2.4/32"
    })
    error_message = "Expected exactly four restricted outbound rules."
  }
  assert {
    condition = (
      one(yamldecode(hcloud_server.sync.user_data).users).name == "vaultops" &&
      one(one(yamldecode(hcloud_server.sync.user_data).users).ssh_authorized_keys) == "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAINdamAGCsQq31Uv+08lkBzoO4XLz2qYjJa8CGmj3B1Ea" &&
      yamldecode(hcloud_server.sync.user_data).disable_root &&
      !yamldecode(hcloud_server.sync.user_data).ssh_pwauth &&
      !yamldecode(hcloud_server.sync.user_data).allow_public_ssh_keys &&
      one(yamldecode(hcloud_server.sync.user_data).ssh_genkeytypes) == "ed25519" &&
      one([for file in yamldecode(hcloud_server.sync.user_data).write_files : jsondecode(file.content) if file.path == "/etc/vault/endpoints.json"]) ==
      { https = ["192.0.2.1/32", "192.0.2.2/32"], dns = ["192.0.2.3/32"], ntp = ["192.0.2.4/32"] } &&
      !can(regex("(?i)token|private key|authkey|fixture", hcloud_server.sync.user_data))
    )
    error_message = "Boot must use one bare key and frozen sorted endpoints."
  }
  assert {
    condition = endswith(trimspace(one([
      for file in yamldecode(hcloud_server.sync.user_data).write_files : file.content
      if file.path == "/etc/systemd/system/vault-bootstrap.service"
      ])), join("\n", [
      "ExecStart=/opt/vault/host/bootstrap",
      "ExecStart=/opt/vault/db/configure",
      "ExecStart=/usr/bin/test -s /etc/netplan/50-cloud-init.yaml",
      "ExecStart=/usr/bin/touch /etc/cloud/cloud-init.disabled",
      "ExecStart=/usr/bin/touch /etc/vault/ready",
    ]))
    error_message = "Retire cloud-init only after successful setup with a persistent network configuration."
  }
}

run "short_revision" {
  command = plan
  variables { revision = "aabbccddeef" }
  expect_failures = [var.revision]
}

run "long_revision" {
  command = plan
  variables { revision = "aabbccddeeff0" }
  expect_failures = [var.revision]
}

run "wrong_revision" {
  command = plan
  variables { revision = "ffffffffffff" }
  expect_failures = [data.hcloud_image.release]
}

run "wrong_architecture" {
  command = plan
  override_data {
    target = data.hcloud_image.release
    values = { architecture = "arm", type = "snapshot", labels = { owner = "obsidian", revision = "aabbccddeeff", run_id = "0123456789abcdef0123456789abcdef" } }
  }
  expect_failures = [data.hcloud_image.release]
}

run "backup_instead_of_snapshot" {
  command = plan
  override_data {
    target = data.hcloud_image.release
    values = { architecture = "x86", type = "backup", labels = { owner = "obsidian", revision = "aabbccddeeff", run_id = "0123456789abcdef0123456789abcdef" } }
  }
  expect_failures = [data.hcloud_image.release]
}

run "wrong_key" {
  command = plan
  override_data {
    target = data.hcloud_ssh_key.pinned
    values = { public_key = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA fixture" }
  }
  expect_failures = [data.hcloud_ssh_key.admin]
}

run "extra_key" {
  command = plan
  override_data {
    target = data.hcloud_ssh_key.admin
    values = {
      public_key = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAINdamAGCsQq31Uv+08lkBzoO4XLz2qYjJa8CGmj3B1Ea\nssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAINdamAGCsQq31Uv+08lkBzoO4XLz2qYjJa8CGmj3B1Ea"
    }
  }
  override_data {
    target = data.hcloud_ssh_key.pinned
    values = {
      public_key = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAINdamAGCsQq31Uv+08lkBzoO4XLz2qYjJa8CGmj3B1Ea\nssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAINdamAGCsQq31Uv+08lkBzoO4XLz2qYjJa8CGmj3B1Ea"
    }
  }
  expect_failures = [data.hcloud_ssh_key.admin]
}

run "empty_dns" {
  command = plan
  variables { egress = { https = ["192.0.2.2/32"], dns = [], ntp = ["192.0.2.4/32"] } }
  expect_failures = [hcloud_firewall.sync]
}

run "broad_boot" {
  command = plan
  variables { initial_endpoints = { https = ["192.0.2.0/24"], dns = ["192.0.2.3/32"], ntp = ["192.0.2.4/32"] } }
  expect_failures = [hcloud_server.sync]
}

run "broad_firewall" {
  command = plan
  variables { egress = { https = ["0.0.0.0/0"], dns = ["192.0.2.3/32"], ntp = ["192.0.2.4/32"] } }
  expect_failures = [hcloud_firewall.sync]
}

run "reject_tailnet" {
  command = plan
  variables { egress = { https = ["100.64.0.1/32"], dns = ["192.0.2.3/32"], ntp = ["192.0.2.4/32"] } }
  expect_failures = [hcloud_firewall.sync]
}

run "reject_ipv6" {
  command = plan
  variables { initial_endpoints = { https = ["2001:db8::/32"], dns = ["192.0.2.3/32"], ntp = ["192.0.2.4/32"] } }
  expect_failures = [hcloud_server.sync]
}

run "count_dns_twice" {
  command = plan
  variables { egress = { https = ["192.0.2.1/32"], dns = [for i in range(250) : "192.0.2.${i}/32"], ntp = ["192.0.2.4/32"] } }
  expect_failures = [var.egress]
}

run "oversized_boot" {
  command = plan
  variables {
    initial_endpoints = {
      https = flatten([for i in range(10) : [for j in range(256) : "198.51.${i}.${j}/32"]])
      dns   = ["192.0.2.3/32"]
      ntp   = ["192.0.2.4/32"]
    }
  }
  expect_failures = [hcloud_server.sync]
}
