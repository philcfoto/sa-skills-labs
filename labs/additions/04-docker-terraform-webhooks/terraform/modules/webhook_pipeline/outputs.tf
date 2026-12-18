output "webhook_base_url" {
  description = "POST to <url>/webhooks/<source>"
  value       = aws_apigatewayv2_stage.default.invoke_url
}

output "landing_bucket" {
  value = aws_s3_bucket.landing.bucket
}

output "webhook_secret_arn" {
  description = "Read with: aws secretsmanager get-secret-value --secret-id <arn>"
  value       = aws_secretsmanager_secret.webhook.arn
}

output "dlq_url" {
  value = aws_sqs_queue.dlq.url
}
