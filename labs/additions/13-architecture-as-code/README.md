# Lab 13 · Architecture diagrams as code: C4, Structurizr and Mermaid (skill 21)

> Shows the composable CX stack from these labs as a versioned C4 model (Structurizr DSL) and as Mermaid diagrams that render on GitHub: context, sequence, flow and state diagrams for the questions customers actually ask.

## What's here
| File | Diagrams |
|---|---|
| [`structurizr/workspace.dsl`](structurizr/workspace.dsl) | C4 **system context**, **containers** and a **dynamic** "order to activation" view of all 13 labs |
| [`mermaid/diagrams.md`](mermaid/diagrams.md) | Mermaid C4 context; sequence diagrams for **MCP OAuth** and **consent-gated tagging**; webhook **flowchart**; Stripe order **state** machine |

## What this proves
- C4 levels (context → containers → components → code) and when to use each
- One model, many views (Structurizr) vs quick inline diagrams (Mermaid)
- The house style used across this repo: one diagram per question; protocol and auth labelled on every arrow
- Diagrams are linted in CI (known types, balanced DSL, every relationship references a declared element)

## Run it
```bash
cd labs/additions/13-architecture-as-code
pytest -q tests                                                         # 3 checks
docker run -it --rm -p 8080:8080 -v "$(pwd)/structurizr:/usr/local/structurizr" structurizr/lite
# open http://localhost:8080
```

## Interview talking points
- "For an exec I show the context view; for the integration team the sequence diagram with auth on every arrow."
- "Diagrams in the repo get reviewed in PRs like code, so they don't drift."
