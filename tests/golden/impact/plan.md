# Profile time zone

Add an optional `timeZone` string to `GET /profile`. Document the response and display it in the browser.

## Cross-repository impact

Keep `name` unchanged. The old client must still work when the server omits `timeZone`. See the central `AGENTS.md` and `.specify/memory/constitution.md`. For documentation, read the central `docs/style.md` and use the central `.agents/skills/docs/SKILL.md`. Include response examples with and without the field.

Each worker must read its member's `AGENTS.md` and the supplied constitution bundle. Keep the member tests offline. Paths in the table start at the named member's root unless labeled central.

| Owner | Evidence and proposed work | Required local check |
| --- | --- | --- |
| `repo: contract` | `profile.json:1` declares only `name`. Add the optional string and document the two responses. | `python3 -m json.tool profile.json` |
| `repo: api` | `profile.js:1-2` imports the contract and registers the handler. Return the field when available. Preserve authorization as required by the central `rules/services.md`. | `node --check profile.js` |
| `repo: edge` | `routes.json:1` forwards only `name`. Allow `timeZone` on this route. Check that the gateway still filters other fields. | `python3 -m json.tool routes.json` |
| `repo: web` | `src/profile.mjs:1-2` fetches the response and validates it locally. Accept the optional string. Display the label only when the field is present. | `node --check src/profile.mjs` |
| `repo: web` | `mocks/profile.js:1` returns only `name`. Keep that case and add a response with a time zone. | `node --check mocks/profile.js` |
| `repo: audit` | The central `.specify/workspace.yml` maps this ID to the contract checkout. Verify both responses against `profile.json:1` without a second edit. | Confirm the compatibility check with the developer. |

### Implementation order

Before editing code, obtain plan review and recheck branches and working trees. Ask the developer how to handle unrelated changes.

1. Add the field to the contract. Install the local build in the API and compare the installed schema with the producer's output. Only the API imports this package.
2. Update the handler, gateway filter, and browser validation in parallel. Exercise the missing-field case first. Check that an old response still shows the name without a time zone label.
3. Add the new mock and test the populated case. In the browser, compare the mock with a real response through the gateway. Both should show the same time zone. If the contract fails, correct it, refresh the API copy, and repeat both cases. Keep the local build through convergence.

The local commands check syntax only. The browser checks remain manual. Confirm the source of the time zone, the local build and install commands, and the compatibility test before implementation.
