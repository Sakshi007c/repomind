---
version: 1
slug: "frontend-src-pages-landing-tsx"
primary_target: "frontend/src/pages/Landing.tsx"
related_targets: ["frontend/src/pages/Repos.tsx","frontend/src/pages/RepoLayout.tsx","frontend/src/pages/Auth.tsx","frontend/src/components/AnswerView.tsx"]
---

# RepoMind web: landing + app

Scope: frontend/src (Landing = Persuade; Auth, Repos, repo tabs Ask / Code graph / Memories / MCP = Operate). One world across both.
Audience: engineering teams sharing one grounded memory of a repo across people and AI agents. Action: paste a public repo URL and index it. Proof: a worked example answer whose citations are visibly checked (labelled as example). Constraints: no invented customers, numbers, pricing; copy may be rewritten for clarity, no new claims.

## Direction contract

THESIS: RepoMind is a team's engineering notebook that checks its own references. The page is a sheet from a green engineering computation pad; refused: the dark navy SaaS hero with a centred headline over three icon cards.

OWN-WORLD: pale pad green paper (#e8efe3 family) with a faint darker-green 5 mm grid, graphite-green ink for text, a single red margin rule, stamp-blue only for "verified". Archivo (variable width) for everything, condensed and heavy for headings like the pad's printed header; JetBrains Mono only for paths, code and tokens. Square-ish 4 px corners, 1 px ink rules, no glows, no gradients.

STORY: a lead understands that answers carry file:line citations checked against the source, believes it because the example shows a hallucinated one caught, and pastes a repo URL.

FIRST VIEWPORT: the pad header strip carries the wordmark and nav as printed fields. Left of the red margin rule: nothing but marks. Right: a condensed headline (max ~4.5rem), one sentence, and the repo URL field + "Index repo" button as the primary action at the top fold. Below it, the worked example entry: question, answer with inline citation chips, and each citation witnessed in the margin (verified / unverified / hallucinated).

FORM: engineering computation pad, candidate 5 of 7 in my resonance order (1 drawing sheet, 2 critical edition apparatus, 3 transit map, 4 inspection tags, 5 engineering pad, 6 card catalogue, 7 wayfinding signage). seed:8245ff0f4cc727bd. Signature move in the app: answers render as a numbered pad page with a ruled margin column where each citation is witnessed; memories are signed entries (person or agent).

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance
