variable "name" {
  description = "Prefix for every resource (e.g. sa-webhooks-dev)"
  type        = string
}

variable "source_dir" {
  description = "Path to the Python source (pipeline/ + lambda handlers)"
  type        = string
}

variable "sources" {
  description = "Webhook sources accepted at POST /webhooks/{source}"
  type        = list(string)
  default     = ["shopify", "klaviyo", "attentive", "stripe"]
}

variable "landing_retention_days" {
  description = "Days to keep raw NDJSON before expiry"
  type        = number
  default     = 30
}

variable "alarm_topic_arn" {
  description = "Optional SNS topic for DLQ alarms (wire to PagerDuty/Slack)"
  type        = string
  default     = null
}

variable "tags" {
  type    = map(string)
  default = {}
}
