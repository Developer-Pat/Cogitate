# Security Policy

## Supported Versions

Currently, only the latest version of Cogitate is supported with security updates.

| Version | Supported          |
|---------|-------------------|
| 0.1.x   | ✅ Active         |

## Dependencies

Cogitate installs from two lockfiles: `uv.lock` at the repository root (one uv workspace, whose member is
`backend`) and `frontend/package-lock.json`. Dependabot watches both weekly and opens grouped minor/patch pull
requests. `scripts/diagnostics/audit_dependencies.py` is the independent second opinion — it asks OSV, the
advisory database Dependabot ingests, about the exact versions the lockfile resolves, and separates direct
dependencies from transitive ones.

A dependency update ships only behind the same gate as any other change: the four fast test groups, `tsc -b`, the
frontend test suite and the frontend build.

### Accepted risks

These findings are open on purpose. Each closes only with a major-version jump of a build or test tool, or of a
parent that has to take one. None is reachable by a running install through a path that grants code execution,
privilege escalation or data access, and there is no open critical or high finding.

| Package | Severity | Pinned by | What closes it |
|---|---|---|---|
| `postcss-selector-parser` | moderate | `@tailwindcss/typography` 0.5.20 | a typography release on `postcss-selector-parser` 6.1.5 or later |
| `minimatch` | moderate | `glob` 13 (storybook's docgen plugin) and `typedoc` 0.28 | both parents resolving `minimatch` 11.0.8 or later |
| `glob` | moderate | storybook's `@joshwooding/vite-plugin-react-docgen-typescript` | the `glob` 14.0.6 chain |
| `katex` (shipped, via `mermaid`) | low | `mermaid` | a release on katex 0.18 |

All four are build- or test-time tooling: none is in the bundle a browser runs. `npm audit fix`
(which never changes `package.json`) closes everything a parent's own range allows; the rows above
are the ones that need a parent release or a major.

The live list is the repository's [Security tab](https://github.com/Developer-Pat/Cogitate/security/dependabot);
this table records only the findings already decided.

## Reporting a Vulnerability

We take security vulnerabilities seriously. If you discover a security issue in Cogitate, **please do not open a public Issue**.

Instead, report it privately:

1. **Use the repository's private reporting channel** — Security → Advisories → *Report a vulnerability* in the
   [Security tab](https://github.com/Developer-Pat/Cogitate/security/advisories/new). That opens a private advisory
   only you and the maintainers can see.
2. **Contacting the repository maintainer** directly through GitHub, if the advisory form is not available.

### What to Include

- A clear description of the vulnerability
- Steps to reproduce it (if possible)
- The potential impact
- Any suggested remediation (optional)

### Response Timeline

- **Acknowledgement:** Within 5 business days
- **Initial Assessment:** Within 10 business days
- **Fix or Mitigation:** Timeline depends on severity and complexity

We will keep you informed of progress throughout the process.

## Disclosure Policy

We follow a coordinated disclosure approach:

1. The reporter submits a vulnerability report privately.
2. We confirm receipt and begin assessment.
3. We work on a fix and prepare a release.
4. Once a fix is released, we publicly disclose the vulnerability with credit to the reporter (if desired).

We appreciate your help in keeping Cogitate and its users safe.