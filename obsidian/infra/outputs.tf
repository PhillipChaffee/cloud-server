output "server_id" {
  value = tostring(hcloud_server.sync.id)
}

output "firewall_id" {
  value = tostring(hcloud_firewall.sync.id)
}
