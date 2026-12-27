# Frequently Asked Questions

## What is dokan-toolkit?

Dokan-toolkit is a clean-room, MIT licensed toolkit for building Windows filesystems. It has one core contract and several ports, with a Python reference implementation and a Python-to-Rust port path.

## Where should I start?

Read `README.md` first, then use the `docs` and `examples` directories for the current guides and runnable examples. The `conformance` directory contains material for checking behaviour against the contract.

## Which port should I use?

Start with the port that matches your language and maturity needs. Check the README and the `ports` directory for the current state of each port before building production work on it, since ports can differ in completeness.

## Do I need Windows to develop with it?

Windows filesystem behaviour is the target, so final testing should happen on Windows. Some development, documentation, and test work can be done elsewhere, but filesystem semantics, paths, and driver behaviour need a Windows check before release.

## How do I run the tests?

Check `CONTRIBUTING.md` and `pyproject.toml` for the current commands. Run the smallest relevant test first, then the broader suite. Conformance tests are especially useful when changing contract behaviour or a port.

## How should I report a problem?

Search existing issues before opening a new one. Include your Windows version, the port and language you used, the exact command or minimal filesystem example, the error output, and the result you expected. Remove private paths and data from logs before sharing them.

## Where can I find contribution guidance?

See `CONTRIBUTING.md` for the contribution process and `CODE_OF_CONDUCT.md` for community expectations. For security concerns, follow `SECURITY.md` instead of posting sensitive details in a public issue.
