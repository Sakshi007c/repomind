# Security

This document describes RepoMind's threat model and the controls in place. It is
written for reviewers and for anyone operating a deployment.

> **Reporting a vulnerability.** Please open a private security advisory on the
> repository (GitHub → *Security → Report a vulnerability*) rather than a public
> issue. Include repro steps and impact. We aim to acknowledge within a few days.

---

## Assets we protect

1. **User credentials** — passwords and session tokens.
2. **Per-repo MCP tokens** (`rmk_…`) — they grant programmatic read/write to one
   repo's knowledge.
3. **Indexed repository content** — potentially private source code and the
   memories/answers derived from it.
4. **The host/network** — the worker fetches arbitrary user-supplied Git URLs.

---

## Authentication

- **Human users** authenticate with email + password; passwords are hashed with
  **bcrypt** (`passlib`/`bcrypt`), never stored or logged in clear. Inputs longer
  than bcrypt's 72-byte limit are handled safely.
- Sessions use **JWT** bearer tokens (`HS256`) with an expiry
  (`ACCESS_TOKEN_EXPIRE_MINUTES`). The subject is the user id; `get_current_user`
  rejects missing/invalid tokens and inactive users.
- **Agents** authenticate with opaque per-repo tokens of the form `rmk_<random>`.
  Only a **sha256 hash** is stored; the 12-char prefix is kept in clear solely for
  lookup and display. A token both authenticates the client **and names its repo**,
  so no repo id is trusted from the caller. Tokens can be revoked; revocation is
  immediate.

## Authorization

- Every repo-scoped HTTP route depends on **`get_owned_repo`**, which loads the repo
  and checks `repo.user_id == current_user.id`. On mismatch it raises **404, not
  403**, so an attacker cannot distinguish "not yours" from "doesn't exist" — no
  existence/enumeration leak.
- MCP routes resolve the repo **from the token**, so an agent can only ever touch
  the single repo its token names.

## SSRF & repository cloning

The worker clones user-supplied URLs, which is a classic SSRF vector. `normalize_repo_url`
enforces, before any network call:

- scheme must be `http`/`https` (no `file://`, `ssh://`, `git://`);
- **no inline credentials** (`user:pass@`) in the URL;
- the host must be on the **allow-list** `ALLOWED_GIT_HOSTS`
  (default `github.com,gitlab.com,bitbucket.org`);
- the path must look like `owner/repo`.

Git is invoked via an **argv list** (no shell), so URL contents can't inject shell
commands. Clones are bounded by `MAX_REPO_MB`, `CLONE_TIMEOUT_SECONDS`, and
`MAX_FILES_PER_REPO`, and the temp checkout is always removed in a `finally` block.

> **Note on internal hosts.** The allow-list is the primary SSRF defense. For
> deployments on networks with sensitive internal services, also restrict the
> worker's egress at the network layer (it only needs the allowed Git hosts and,
> if configured, the embedding/LLM provider APIs).

## Code is never executed

Indexed repositories are only **parsed** (tree-sitter) and **embedded**. RepoMind
never runs, imports, or evaluates the code it ingests. There is no build step on
user content.

## Transport, CORS & headers

- Deployments terminate TLS at the platform edge (Railway/Vercel).
- **CORS** allows only the origins listed in `CORS_ORIGINS`. Because
  `allow_credentials` is enabled, a wildcard origin is unsafe — and is **rejected at
  startup in production** (see below).
- Every response carries an `x-request-id` for traceability.

## Production hardening (fail-fast config)

When `APP_ENV=production`, the settings model refuses to boot if:

- `JWT_SECRET` is the insecure default or shorter than 32 chars
  (generate with `openssl rand -hex 32`);
- `CORS_ORIGINS` contains `*`;
- `DEBUG` is `true`.

This converts the most damaging misconfigurations (forgeable tokens, open CORS,
verbose error leakage) from silent production risks into a startup error.

## Secrets management

- Secrets live only in environment variables (`.env` locally — **git-ignored** —
  and platform secret stores in deployment). `.env.example` documents every key
  with safe defaults.
- No API keys are required to run: local providers are the default. Keys are read
  from the environment only when a provider is explicitly enabled.
- User PII (e.g. email) is used only for identity/attribution and is never sent to
  third-party services.

## Input validation & abuse limits

- Request bodies are validated by **Pydantic** schemas; DB access is through the
  SQLAlchemy ORM with bound parameters (no string-built SQL on user input).
- Free-tier limits cap repositories per user (`FREE_TIER_MAX_REPOS`) and daily
  queries (`FREE_TIER_DAILY_QUERIES`).
- Errors are returned as structured `{ "error": { "code", "message" } }` without
  stack traces (and `DEBUG=false` is enforced in production).

## What is intentionally out of scope (MVP)

- Multi-tenant org/RBAC beyond single-owner repos.
- Secret scanning / redaction of secrets that may exist *inside* an indexed repo.
- Rate limiting at the edge (rely on platform + free-tier counters for now).

These are tracked as future work, not oversights.
