variable "image_id" {
  type     = string
  nullable = false
  validation {
    condition     = can(regex("^[1-9][0-9]*$", var.image_id))
    error_message = "Pin a positive decimal snapshot ID."
  }
}

variable "key_id" {
  type     = string
  nullable = false
  validation {
    condition     = can(regex("^[1-9][0-9]*$", var.key_id))
    error_message = "Pin a positive decimal SSH key ID."
  }
}

variable "key_fingerprint" {
  type     = string
  nullable = false
  validation {
    condition     = can(regex("^([0-9a-f]{2}:){15}[0-9a-f]{2}$", var.key_fingerprint))
    error_message = "Pin a lowercase colon-separated key fingerprint."
  }
}

variable "revision" {
  type     = string
  nullable = false
  validation {
    condition     = can(regex("^[0-9a-f]{7,40}$", var.revision))
    error_message = "Pin a lowercase Git revision."
  }
}

variable "run_id" {
  type     = string
  nullable = false
  validation {
    condition     = can(regex("^[0-9a-f]{32}$", var.run_id))
    error_message = "Pin a 32-character lowercase hexadecimal run ID."
  }
}

locals {
  # Match transport exclusions for local, tailnet, multicast and reserved IPv4.
  excluded_hosts = "^(0|127|169[.]254|100[.](6[4-9]|[7-9][0-9]|1[01][0-9]|12[0-7])|22[4-9]|2[3-5][0-9])[.]"
}

variable "initial_endpoints" {
  type     = object({ https = set(string), dns = set(string), ntp = set(string) })
  nullable = false
  validation {
    condition = try(alltrue([for hosts in var.initial_endpoints :
      length(hosts) > 0 && alltrue([for prefix in hosts :
        cidrnetmask(prefix) == "255.255.255.255" && "${cidrhost(prefix, 0)}/32" == prefix && !can(regex(local.excluded_hosts, prefix))
      ])
    ]), false)
    error_message = "Each list requires nonempty canonical IPv4 /32 destinations allowed by the guest."
  }
}

variable "egress" {
  type     = object({ https = set(string), dns = set(string), ntp = set(string) })
  nullable = false
  validation {
    condition = try(alltrue([for hosts in var.egress :
      length(hosts) > 0 && alltrue([for prefix in hosts :
        cidrnetmask(prefix) == "255.255.255.255" && "${cidrhost(prefix, 0)}/32" == prefix && !can(regex(local.excluded_hosts, prefix))
      ])
    ]), false)
    error_message = "Each list requires nonempty canonical IPv4 /32 destinations allowed by the guest."
  }
  validation {
    condition     = try(length(var.egress.https) + 2 * length(var.egress.dns) + length(var.egress.ntp) <= 500, false)
    error_message = "Maximum 500 effective firewall destinations including both DNS protocols."
  }
}
