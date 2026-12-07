# Contributing to European Destiny

Thanks for taking an interest. This project is a small, self-contained simulator,
so the contribution workflow is deliberately lightweight.

## Getting set up

```bash
make install   # backend requirements + frontend npm packages
make test      # backend smoke test
make build     # TypeScript type-check + production bundle
```

Run the two halves in separate terminals while developing:

```bash
make server    # http://localhost:8000  (API + /docs)
make web       # http://localhost:5173  (Vite, proxies /api to :8000)
```

A database is created and seeded automatically at
`server/data/european_destiny.db` on first start. Delete that file to reseed.

## Project layout

| Path | Contents |
| --- | --- |
| `server/app/engine/` | Pure, deterministic simulation logic. No I/O. |
| `server/app/services/` | Orchestration, news ingestion, AI narrative. |
| `server/app/routers/` | Thin HTTP endpoints. No economic logic. |
| `server/app/schema.sql` | SQLite schema (16 tables + 1 view). |
| `server/app/seed_data.py` | The 31 playable nations and initial state. |
| `web/src/components/` | React panels, one concern per component. |
| `web/src/api/client.ts` | Typed fetch wrapper for the REST API. |
| `docs/` | Design specification and implementation documentation. |

## Ground rules

1. **The economy must stay deterministic and auditable.** If you change an
   equation in `server/app/engine/economy.py`, document the new formula in
   `docs/ARCHITECTURE.md` and update the summary in `README.md`.
2. **AI is narrative-only.** Code in `services/ai_service.py` may return text but
   must never write to the database or influence indicator calculations.
3. **Keep routers thin.** Validation and HTTP translation in routers, decisions
   in services, math in the engine.
4. **News effects use the shared vocabulary** in `server/app/constants.py`. Add a
   new key there, handle it in the engine/effects layer, and expose it in the
   serializer before using it in a rule.
5. **No new frontend dependencies without a good reason.** The UI intentionally
   uses plain CSS and hand-written SVG charts.

## Before opening a pull request

```bash
make test      # must print "✅ smoke test passed"
make build     # must complete with no TypeScript errors
```

If you changed the UI, update or add a screenshot in `screenshots/` and reference
it from the README where appropriate.

## Commit and PR style

- Use short, imperative commit subjects (e.g. `Add energy shock news rule`).
- Describe *why* in the body when the change is not self-explanatory.
- Keep pull requests focused; separate simulation balance changes from UI work.
- Mention any change to starting country data or balance bands explicitly, since
  those alter every existing save.

## Reporting bugs

Please include the nation you played, the turn number, the expected and actual
values, and any traceback from the server console. For frontend issues, include
the browser console output.

## License

By contributing you agree that your work is released under the
[GNU General Public License v3.0](LICENSE), the same license as the project.
