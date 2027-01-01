data "hcloud_image" "release" {
  id = tonumber(var.image_id)

  lifecycle {
    postcondition {
      condition = (
        tostring(self.id) == var.image_id && self.type == "snapshot" &&
        self.architecture == "x86" && self.labels == tomap({
          owner    = "obsidian"
          revision = var.revision
          run_id   = var.run_id
        })
      )
      error_message = "Expected the exact pinned x86 vault snapshot and build labels."
    }
  }
}

# In v1.72.0 fingerprint is an optional selector, not a computed field.
# Resolve both selectors independently and compare the returned keys.
data "hcloud_ssh_key" "pinned" {
  fingerprint = var.key_fingerprint
}

data "hcloud_ssh_key" "admin" {
  id = tonumber(var.key_id)

  lifecycle {
    postcondition {
      condition = (
        tostring(self.id) == var.key_id &&
        data.hcloud_ssh_key.pinned.fingerprint == var.key_fingerprint &&
        self.public_key == data.hcloud_ssh_key.pinned.public_key &&
        can(regex("^ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAA[I-L][A-Za-z0-9+/]{43}( [^\\r\\n]*)?$", self.public_key))
      )
      error_message = "Expected the pinned fingerprint and one registered Ed25519 public key."
    }
  }
}

locals {
  first_boot = templatefile("${path.module}/first-boot.yaml.tftpl", {
    public_key = join(" ", slice(split(" ", data.hcloud_ssh_key.admin.public_key), 0, 2))
    endpoints  = { for name, hosts in var.initial_endpoints : name => sort(tolist(hosts)) }
  })
  outbound = {
    https   = { protocol = "tcp", port = "443", hosts = var.egress.https }
    dns_tcp = { protocol = "tcp", port = "53", hosts = var.egress.dns }
    dns_udp = { protocol = "udp", port = "53", hosts = var.egress.dns }
    ntp     = { protocol = "udp", port = "123", hosts = var.egress.ntp }
  }
}

resource "hcloud_firewall" "sync" {
  name = "node-01"
  dynamic "rule" {
    for_each = local.outbound
    content {
      direction       = "out"
      protocol        = rule.value.protocol
      port            = rule.value.port
      destination_ips = rule.value.hosts
    }
  }
  lifecycle {
    prevent_destroy = true
    precondition {
      condition     = local.valid_destinations.egress
      error_message = "Each egress list requires nonempty canonical IPv4 /32 destinations allowed by the guest."
    }
  }
}

resource "hcloud_server" "sync" {
  name               = "node-01"
  location           = "hel1"
  server_type        = "cx23"
  image              = tostring(data.hcloud_image.release.id)
  ssh_keys           = [tostring(data.hcloud_ssh_key.admin.id)]
  firewall_ids       = [hcloud_firewall.sync.id]
  backups            = true
  delete_protection  = true
  rebuild_protection = true
  user_data          = local.first_boot

  public_net {
    ipv4_enabled = true
    ipv6_enabled = false
  }

  lifecycle {
    prevent_destroy = true
    precondition {
      condition     = local.valid_destinations.initial_endpoints
      error_message = "Each initial_endpoints list requires nonempty canonical IPv4 /32 destinations allowed by the guest."
    }
    precondition {
      condition     = floor(length(replace(base64encode(local.first_boot), "=", "")) * 3 / 4) <= 32768
      error_message = "First-boot user data exceeds 32,768 bytes."
    }
  }
}
