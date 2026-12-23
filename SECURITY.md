# Security Policy

## Supported Versions

| Version | Supported |
|---|---|
| Latest `3.x` release on PyPI | Yes |
| Older releases | No: upgrade to the latest release |

Fixes ship as a new release from `main`; there are no backport branches.

## Reporting a Vulnerability

Report vulnerabilities privately through GitHub:

1. Open <https://github.com/andrii-su/datoon/security/advisories/new> (Security tab → Report a vulnerability).
1. Describe the affected version, the input or configuration that triggers the issue, and the impact.
1. Include a minimal reproduction if you can.

Do not open a public issue, pull request or discussion with vulnerability details. If the private form is unavailable, open an issue that asks for a private contact channel and contains no details.

## What to Expect

- Acknowledgement within 3 business days.
- A fix or mitigation plan within 7 business days for high-severity issues.
- Coordinated disclosure: the advisory is published when a fixed release is on PyPI, and credits the reporter unless they ask otherwise.

## Scope

In scope:

- Parsing untrusted payloads: JSON, CSV, JSONL, YAML, XML, Excel, Parquet, ORC, Avro and Numbers input that crashes datoon in an unexpected way, uses excessive memory or CPU, or changes values or keys without an error.
- Data leaving the machine in ways the docs do not describe.
- The release pipeline: workflows, published wheels and sdists.

Out of scope:

- Vulnerabilities in optional dependencies (`pyarrow`, `openpyxl`, `tokenizers`, …) that datoon does not make worse. Report those upstream.
- Behaviour that the docs describe: the `claude:` tokenizer sends the payload to Anthropic's token counting API; `tiktoken` and `hf:` download tokenizer files on first use.
- Resource use proportional to input size. Callers that accept untrusted input should bound its size before passing it to datoon.

## Release Integrity

Releases are published to PyPI from GitHub Actions with trusted publishing (no long-lived PyPI token). Releases published after 2026-12-23 carry PEP 740 attestations on PyPI and a GitHub build provenance attestation. To verify a downloaded file:

```bash
gh attestation verify datoon-<version>-py3-none-any.whl --repo andrii-su/datoon
```
