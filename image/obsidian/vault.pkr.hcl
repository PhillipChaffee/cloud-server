packer {
  required_version = "= 1.16.3"
  required_plugins {
    hcloud = {
      source  = "github.com/hetznercloud/hcloud"
      version = "= 1.9.0"
    }
  }
}

variable "base_image_id" { type = string }
variable "build_firewall_id" { type = string }
variable "revision" { type = string }
variable "run_id" { type = string }
variable "digest" { type = string }
variable "run_dir" { type = string }

locals {
  labels = {
    owner    = "obsidian"
    revision = var.revision
    run_id   = var.run_id
  }
}

source "hcloud" "vault" {
  communicator         = "none"
  location             = "hel1"
  server_type          = "cx23"
  image                = var.base_image_id
  public_ipv4_disabled = false
  public_ipv6_disabled = true
  firewalls            = [var.build_firewall_id]
  server_name          = "build-${var.run_id}"
  server_labels        = local.labels
  snapshot_name        = "sealed-${var.run_id}"
  snapshot_labels      = local.labels
  user_data_file       = "${var.run_dir}/user-data"
}

build {
  sources = ["source.hcloud.vault"]

  provisioner "shell-local" {
    inline = ["python3 tools/obsidian/bake.py wait '${var.run_dir}' '${build.ID}'"]
  }

  post-processor "manifest" {
    output      = "${var.run_dir}/manifest.json"
    custom_data = merge(local.labels, { digest = var.digest })
  }
}
