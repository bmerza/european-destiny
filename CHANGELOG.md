# Changelog

All notable changes to **European Destiny** are documented here. The format is
based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project
adheres to [Semantic Versioning](https://semver.org/).

## [1.0.0] — 2026-12-07

First public release.

### Added

- **Simulation core** — deterministic quarterly engine covering tax revenue,
  nine spending envelopes, sovereign debt and credit ratings, GDP growth,
  inflation, Okun's-law unemployment, migration-driven population and a
  weighted 0–100 living-standard score.
- **31 playable European nations** across four difficulty tiers, seeded with
  approximate 2024–2025 demographic and macroeconomic data.
- **Living world** — every non-player nation is advanced each turn, producing
  live rankings rather than a static leaderboard.
- **News engine** — live Google News RSS ingestion, keyword classification into
  nine categories, auditable typed effects, and an offline simulated fallback.
- **European Union politics** — commission regulations, subsidies and sanctions,
  weighted council voting, and economy-wide effects for member states.
- **AI narrative layer** — political events, advisor opinions and diplomatic
  messages from a deterministic offline generator, with optional OpenAI-compatible
  provider. Strictly isolated from economic calculations.
- **Collapse conditions** — living standard, inflation, debt, stability and
  population-loss failure states with a dedicated end-of-run banner.
- **React 18 + TypeScript dashboard** — dark command-console theme, KPI cards,
  dependency-free SVG history charts, tax and budget sliders with validation,
  filterable intelligence feed, EU voting panel and rankings.
- **REST API** — documented in [`docs/API.md`](docs/API.md) with a shared
  TypeScript contract, served alongside interactive OpenAPI docs at `/docs`.
- **Single-process deployment** — FastAPI serves the built SPA from `web/dist`
  when present.
- **Documentation** — README, architecture guide, original design specification,
  contributing guide, Makefile, screenshots and environment template.

### Known limitations

- One active save slot and no save import/export.
- AI nations use fixed fiscal policy; only their indicators evolve.
- News effects are keyword-derived rather than semantic.
- No authentication or multiplayer; the server is intended for local play.

[1.0.0]: https://github.com/bmerza/european-destiny/releases/tag/v1.0.0
