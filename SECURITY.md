# Security policy

## Supported versions

Only the latest release of COG receives fixes. Run `./cog-update.sh` to update an existing vault.

## Reporting a vulnerability

Report security issues privately through GitHub: open the repository's **Security** tab and choose **Report a vulnerability**. Do not open a public issue for a security problem.

Include the COG version (`COG-VERSION`), the agent you use, and the steps to reproduce. You can expect a first reply within 7 days.

## Scope

COG is markdown files, shell scripts and agent instructions that run on your own machine. Reports about `cog-update.sh`, the hooks in `.claude/hooks/`, and any skill that runs shell commands or writes outside the vault are in scope.
