# Diagrams as code (Mermaid)

GitHub renders these natively. One diagram per question; label data, protocol and auth on every arrow.

## C4 context (Mermaid C4)
```mermaid
C4Context
  title Composable CX stack: system context
  Person(shopper, "Shopper")
  Person(marketer, "CRM marketer")
  System(cx, "Composable CX platform", "Edge, storefront, warehouse, activation, AI agent")
  System_Ext(stripe, "Stripe", "Payments")
  System_Ext(esp, "ESP", "Klaviyo / Braze / Attentive")
  System_Ext(ads, "Ad platforms", "Meta, Google, retail media")
  System_Ext(cleanroom, "Clean room", "Privacy-safe partner joins")
  Rel(shopper, cx, "Browses, consents, buys", "HTTPS")
  Rel(marketer, cx, "Asks agent, approves drafts")
  Rel(cx, stripe, "PaymentIntents", "HTTPS + idempotency key")
  Rel(stripe, cx, "Webhooks", "HMAC-signed")
  Rel(cx, esp, "Audience syncs", "REST")
  Rel(cx, ads, "Hashed audiences / CAPI", "SHA-256")
  Rel(cx, cleanroom, "Aggregates only", "Secure share")
```

## Sequence: MCP client authorisation (OAuth 2.1 + PKCE), see lab 09
```mermaid
sequenceDiagram
  autonumber
  participant C as MCP client (Claude, Cursor)
  participant R as MCP server (resource)
  participant A as CIAM (Auth0 / Okta / Entra)
  C->>R: POST /mcp (no token)
  R-->>C: 401 WWW-Authenticate: resource_metadata=".../oauth-protected-resource"
  C->>R: GET /.well-known/oauth-protected-resource
  R-->>C: authorization_servers: [A]
  C->>A: GET /.well-known/openid-configuration
  C->>C: verifier = random, challenge = S256(verifier)
  C->>A: /authorize?code_challenge=…&resource=R&state=…
  A-->>C: redirect ?code=…&state=… (after login + consent)
  C->>A: POST /token code + code_verifier
  A-->>C: access_token (aud=R, scope=campaigns:read), refresh_token
  C->>R: POST /mcp Authorization: Bearer …
  R->>R: verify signature via JWKS, iss, aud, exp, scope
  R-->>C: 200 tool result
```

## Sequence: consent-gated tagging, see lab 07
```mermaid
sequenceDiagram
  participant P as Page
  participant G as gtag / GTM
  participant M as CMP (__tcfapi)
  participant V as Vendors
  P->>G: consent default: all denied (before any tag)
  P->>M: load CMP
  M-->>P: banner shown (cmpuishown)
  Note over M: user saves choices → TC string + GPP string
  M-->>G: consent update (ad_storage, ad_user_data, ad_personalization, analytics_storage)
  M-->>V: addEventListener callback: useractioncomplete + TC data
  V->>V: check purpose + vendor consent before firing
```

## Flow: webhook to warehouse, see lab 04
```mermaid
flowchart LR
  V[Vendor webhook<br/>Shopify · Stripe · Klaviyo] -->|HMAC + timestamp| G[API Gateway<br/>HTTP API]
  G --> I[Lambda ingest<br/>verify · validate]
  I -->|202 fast ack| V
  I -->|SendMessage| Q[(SQS)]
  Q -->|batch 100| P[Lambda process<br/>dedupe · partition]
  Q -.->|5 failures| D[(DLQ)] -.-> AL[CloudWatch alarm → PagerDuty]
  P -->|NDJSON source/type/dt| S[(S3 landing)]
  S --> W[(Snowflake / BigQuery<br/>external table)]
```

## State: Stripe order lifecycle, see lab 10
```mermaid
stateDiagram-v2
  [*] --> created
  created --> requires_action: 3DS challenge
  created --> paid: payment_intent.succeeded
  requires_action --> paid
  created --> failed: payment_failed
  failed --> paid: retry with new card
  paid --> partially_refunded: charge.refunded (partial)
  partially_refunded --> refunded
  paid --> refunded: charge.refunded (full)
  paid --> disputed: charge.dispute.created
  refunded --> [*]
```
