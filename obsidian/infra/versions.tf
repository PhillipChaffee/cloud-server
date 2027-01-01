terraform {
  required_version = "= 1.16.2"
  backend "local" {}
  required_providers {
    hcloud = {
      source  = "hetznercloud/hcloud"
      version = "= 1.72.0"
    }
  }
}

provider "hcloud" {}
