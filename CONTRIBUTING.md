# Contributing

Contributions should keep the engine inspectable and provider-independent.

1. Create a focused branch.
2. Add or update tests for behavioral changes.
3. Run `pytest -q`.
4. Do not commit briefs, outputs, credentials, client material, or paid-provider responses.
5. Open a pull request explaining the user-facing effect and the validation performed.

New planning or rendering providers must preserve the existing campaign and `AdSpec` output contracts.
