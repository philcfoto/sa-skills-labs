# Lab 09 · Customer identity: OAuth 2.1 + PKCE and OIDC protecting an MCP server (skill 14)

> Shows the authorisation flow an MCP client (Claude, Cursor) uses against a remote MCP server, with a mock CIAM provider standing in for Auth0, Okta or Entra External ID, and the attacks it defeats.

## The customer problem
A martech vendor wants to expose its platform to AI assistants through a remote MCP server. Security asks: how do users log in, how do we stop a token for one API being used on another, and what if a refresh token is stolen?

## Architecture
```mermaid
sequenceDiagram
  autonumber
  participant C as MCP client
  participant R as MCP server
  participant A as CIAM
  C->>R: call tool (no token)
  R-->>C: 401 + resource_metadata URL (RFC 9728)
  C->>R: GET /.well-known/oauth-protected-resource
  C->>A: /authorize (S256 challenge, state, nonce, resource=R)
  A-->>C: code
  C->>A: /token (code + verifier)
  A-->>C: access token (aud=R, scopes) + ID token + refresh token
  C->>R: Bearer token → verified offline via JWKS
```

## What this proves
- **OAuth vs OIDC:** access token for the API, ID token (with `nonce`) for the client's login
- **Authorization Code + PKCE (S256 only)**, `state` round-trip, exact redirect URI matching, single-use codes
- **Audience-bound tokens** (RFC 8707 `resource`) so a token for another API is rejected
- **Scopes** enforced per tool with `insufficient_scope` responses
- **RS256 + JWKS** offline validation with algorithm pinning; forged and expired tokens rejected
- **Refresh-token rotation with reuse detection** (replaying an old token revokes the whole session)
- MCP's **Protected Resource Metadata** discovery

## Run it
```bash
cd labs/additions/09-ciam-oauth-pkce && pytest -q tests    # 8 tests
```
To try a real provider: create an Auth0/Okta developer tenant, register a native app with redirect `http://127.0.0.1:33418/callback`, create an API with audience `https://mcp.lab.example/mcp`, then point `ISSUER` and the JWKS fetcher at the tenant.

## Production considerations
| Area | What I'd do for real |
|---|---|
| Provider | Managed CIAM (Auth0, Okta CIC, Entra External ID, Cognito) rather than rolling your own |
| Tokens | Short access-token TTL; JWKS caching with key rotation; DPoP or mTLS for high-risk scopes |
| Consent | Store marketing consent with the identity record; propagate to the CDP |
| MCP | Dynamic client registration or pre-registered clients; per-tool scopes; approval for write tools |

## Interview talking points
- "PKCE stops an intercepted authorisation code being redeemed by anyone but the client that started the flow."
- "Login identity is the strongest deterministic key for identity resolution, and the natural place to record consent."
