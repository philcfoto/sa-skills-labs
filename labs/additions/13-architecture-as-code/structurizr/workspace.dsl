/*
 * C4 model of the composable CX stack built across sa-skills-labs.
 * Render: docker run -it --rm -p 8080:8080 -v $(pwd):/usr/local/structurizr structurizr/lite
 * then open http://localhost:8080
 */
workspace "Composable CX stack" "Reference architecture exercised by the sa-skills-labs repo" {

    !identifiers hierarchical

    model {
        shopper = person "Shopper" "Browses, consents, buys, receives messages"
        marketer = person "CRM marketer" "Builds audiences, reviews AI drafts, approves sends"

        cx = softwareSystem "Composable CX platform" "Brand-owned stack: site, data, activation, AI" {
            edge = container "Edge layer" "A/B bucketing, geo banners, bot filtering" "Cloudflare Workers / Vercel / Netlify" "Edge"
            web = container "Storefront" "Headless storefront and checkout page" "Next.js + GraphQL Storefront API"
            cmp = container "Consent management" "TCF 2.2 / GPP strings, Consent Mode v2 signals" "CMP (OneTrust, Didomi, Usercentrics)"
            checkout = container "Checkout service" "Orders and payments, instrumented with OpenTelemetry" "Python / FastAPI"
            webhooks = container "Webhook ingest" "Verifies signatures, enqueues events" "API Gateway + Lambda (Terraform)"
            stream = container "Event stream" "Ordered, replayable customer events" "Kafka / Redpanda" "Queue"
            warehouse = container "Warehouse" "Single source of truth for customer data" "Snowflake / BigQuery" "Database"
            dbt = container "Transformation" "Staging → marts, tests, semantic layer" "dbt"
            retl = container "Reverse ETL" "Diff-based audience syncs" "Hightouch / Census pattern"
            agent = container "Campaign analyst agent" "Answers questions, drafts campaigns, human approval" "Claude API / Agent SDK"
            mcp = container "MCP server" "Task-shaped, consent-aware tools for AI hosts" "TypeScript + zod"
            idp = container "CIAM" "OAuth 2.1 + PKCE, OIDC, token issuance" "Auth0 / Okta / Entra External ID"
            otel = container "Observability pipeline" "Collector: scrub, sample, export" "OpenTelemetry Collector"
        }

        stripe = softwareSystem "Stripe" "Payment Intents, webhooks" "External"
        esp = softwareSystem "ESP / messaging" "Klaviyo, Braze, Attentive" "External"
        ads = softwareSystem "Ad platforms" "Meta CAPI, Google Ads, retail media" "External"
        cleanroom = softwareSystem "Clean room" "Retailer × brand privacy-safe joins" "External"
        apm = softwareSystem "Observability backend" "Datadog / New Relic / Jaeger" "External"

        shopper -> cx.edge "Visits" "HTTPS"
        cx.edge -> cx.web "Proxies / rewrites" "HTTPS"
        shopper -> cx.cmp "Sets consent"
        cx.web -> cx.checkout "Places order" "JSON/HTTPS + traceparent"
        cx.checkout -> stripe "Creates PaymentIntent" "HTTPS, idempotency key"
        stripe -> cx.webhooks "payment_intent.succeeded" "Signed webhook"
        esp -> cx.webhooks "Engagement events" "Signed webhook"
        cx.webhooks -> cx.stream "Publishes events" "Kafka protocol"
        cx.stream -> cx.warehouse "Lands events" "Connector"
        cx.dbt -> cx.warehouse "Builds models" "SQL"
        cx.retl -> cx.warehouse "Reads audiences" "SQL"
        cx.retl -> esp "Syncs adds/removes" "REST, batched"
        cx.retl -> ads "Hashed audiences" "REST, SHA-256"
        cx.warehouse -> cleanroom "Shares aggregates" "Secure share"
        marketer -> cx.agent "Asks questions, approves drafts"
        cx.agent -> cx.mcp "Calls tools" "MCP (Streamable HTTP)"
        cx.mcp -> cx.idp "Validates tokens" "JWKS"
        cx.mcp -> cx.warehouse "Reads consented data" "SQL"
        cx.checkout -> cx.otel "Spans, metrics" "OTLP"
        cx.otel -> apm "Exports" "OTLP / vendor API"
        cx.cmp -> cx.web "Consent signals" "__tcfapi / gtag consent"
    }

    views {
        systemContext cx "Context" {
            include *
            autolayout lr
        }
        container cx "Containers" {
            include *
            autolayout lr
        }
        dynamic cx "Purchase" "Order to activation" {
            shopper -> cx.edge "Visits"
            cx.edge -> cx.web "Rewrites to variant"
            cx.web -> cx.checkout "Places order"
            cx.checkout -> stripe "Creates PaymentIntent"
            stripe -> cx.webhooks "payment_intent.succeeded"
            cx.webhooks -> cx.stream "Publishes event"
            cx.stream -> cx.warehouse "Lands event"
            cx.retl -> esp "Syncs audience"
            autolayout lr
        }
        styles {
            element "Element" {
                background #1f6feb
                color #ffffff
                shape roundedbox
            }
            element "Person" {
                shape person
                background #0b3d91
            }
            element "External" {
                background #6e7781
            }
            element "Database" {
                shape cylinder
            }
            element "Queue" {
                shape pipe
            }
            element "Edge" {
                shape hexagon
            }
        }
    }
}
