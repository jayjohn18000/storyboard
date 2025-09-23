## Summary
<!-- What change is being made and why? Keep it short. -->

## How to Test
- [ ] Commands to run:
```bash
make up
curl -f http://localhost:8000/health
pytest -q
```

* [ ] Expected outcomes (what should I see?)

## Acceptance Criteria

* [ ] Meets the task brief's Acceptance section
* [ ] No hardcoded URLs/secrets; env-driven config only
* [ ] Health endpoints fast (short timeouts; no sleeps)
* [ ] Typed errors (400/502/504) with corr\_id
* [ ] Logs include structured JSON with corr\_id and latency

## Docs / Governance

* [ ] **Pinned docs touched?** If yes, reviewers added (CODEOWNERS)
* [ ] **No-Mocks guard passes** (blocked tokens: `MOCK`, `dev-user`, `127.0.0.1`, `PLACEHOLDER_TOKEN`, `FAKE_`, `DUMMY_`)
* [ ] Import hygiene passes (`python -c "import services.api_gateway"`)

## Links

* Task: <!-- /tasks/... -->
* Spec section: <!-- SPECS/...#heading -->
* Related PRs/issues:

## Screenshots / Logs (optional)
