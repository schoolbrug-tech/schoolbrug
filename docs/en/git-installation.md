---
layout: default
home: ../index.html
title: Install with Git — English
lang: en
---
# Git and the guided installer

[Documentation](../index.md) · [Full installation](installation.md) · [Nederlands](../nl/git-installatie.md)

Git downloads the source code. Docker Compose runs the application, database and HTTPS proxy. There is no universal `git install` command.

Requirements: Git, Python 3.10+, Docker and Docker Compose using Linux containers. This route can run on Windows, Linux and macOS when these prerequisites are configured. With `--install-tools`, the helper can install missing Git/Docker tools through an existing package manager. It does not install Python or change DNS, firewall or router rules. Set up the school's actual hostname and port 80/443 reachability first.

```bash
git clone https://github.com/schoolbrug-tech/schoolbrug.git
cd schoolbrug
python3 install.py --install-tools
```

On Windows, use `py install.py --install-tools` for the last command if appropriate. v0.15 includes the installer and automatic updater. Git and Python must be available to begin this short Git-based route.

The helper selects the latest published numbered release (including pilots), asks for the hostname, creates `.env` with unique random secrets, builds/starts containers, and authorises first-time setup with a one-time key. Create the school administrator in the browser. No demo accounts are created. Existing `.env`, accounts and volumes are retained. Incomplete existing secrets require manual attention, not automatic overwriting.

Read-only prerequisite check:

```bash
python3 install.py --check
```

Prepare configuration without starting containers:

```bash
python3 install.py --host parents.yourschool.org --prepare-only
```

New Unix `.env` files use mode 600. On Windows, restrict file permissions to authorised administrators yourself. Never publish `.env` or the one-time setup key.

SMTP, push, backup/restore and external reachability still require the full installation guide. Local container health does not prove public HTTPS or delivery of emails/notifications. Updates require a tested backup and the upgrade procedure; `git pull` alone is not a complete upgrade.

## Run again: update or skip

From the same original Git directory:

```bash
python3 install.py
```

The helper selects the latest published numbered release, including pilot releases. Source updates must be Git fast-forwards. Newer local development revisions are not downgraded, and local edits are never stashed, reset or overwritten.

Matching code/configuration and healthy containers are skipped: no rebuild, container recreation or additional backup. Before changes or a required restart, the existing database and private media are backed up. The default backup directory is next to the checkout; select a protected location using `--backup-dir`. Backups also include `configuration.env`, which is secret and must never reach GitHub or a public website. Keep a copy off the server.

After backup, web and an existing push worker remain stopped during the update. Source, image build and database migrations follow. Deployment state is saved only after a healthy start. A failed backup blocks the update. A failed migration does not trigger an automatic database restore; the administrator reviews the failure and follows the recovery procedure if necessary. A previously enabled push worker is restarted after a successful update.

Options:

- `--check`: read-only prerequisite check; no installations or changes.
- `--install-tools`: install missing tools through package management after confirmation. WinGet/Homebrew must exist; Debian/Ubuntu require sudo/root. Suitable existing tools are not reinstalled or automatically upgraded across major versions.
- `--yes`: confirms only the missing-tool prompt. OS approvals and licence prompts may remain.
- `--local`: deliberately deploy this reviewed checkout or extracted ZIP without fetching a release. Existing data is still backed up before changes.
- `--refresh-images`: deliberately refresh container images within configured versions and rebuild. This is not a full OS upgrade.

`.schoolbrug-installation.json` records local deployment state, not login secrets. `.schoolbrug-update.lock` prevents concurrent installers. Both are excluded from Git and images. A hard interruption can leave a stale lock; remove it only after confirming that no installer remains active.

The package route uses [WinGet](https://learn.microsoft.com/en-us/windows/package-manager/winget/), [Homebrew Docker Desktop](https://formulae.brew.sh/cask/docker-desktop), or configured Debian/Ubuntu package sources. Other distributions, unavailable package managers, virtualisation and Docker service permissions may require manual setup. No downloaded shell script is executed and no terms are accepted on behalf of the administrator.
