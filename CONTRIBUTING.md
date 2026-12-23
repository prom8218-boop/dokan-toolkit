# Contributing to dokan-toolkit

Thanks for helping small local businesses get free tools.

## Ground rules

1. **Zero dependencies.** The library and tests must run on the Python
   standard library alone (3.10+).
2. **Offline and private.** No network calls, no analytics, no API keys.
3. **No spam, no money movement.** Helpers may build links a customer taps
   themselves. They must not send messages, scrape contacts, or initiate
   payments.
4. **No secrets or real customer data** in code, tests, or examples. Use
   clearly fictional names and numbers such as `98765 43210`.
5. **Tests for every change.** Money maths uses `Decimal`; add a test with
   a hand-checked expected value.

## Getting started

```bash
git clone https://github.com/prom8218-boop/dokan-toolkit.git
cd dokan-toolkit
PYTHONPATH=src python -m unittest discover -s tests -v
```

## Pull requests

- Keep each pull request to one helper or one fix.
- Update the README table if you add a public function, and export it from
  `dokan_toolkit/__init__.py`.
- Describe the real shop problem your change solves in the PR description.

## Good first issues

- Add a scoped example for a salon, clinic or restaurant.
- Add examples for a salon, clinic, or restaurant.
- Improve validation messages so a non-programmer can understand them.
