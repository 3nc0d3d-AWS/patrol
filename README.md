# patrol

[![CI](https://github.com/3nc0d3d-AWS/patrol/actions/workflows/ci.yml/badge.svg)](https://github.com/3nc0d3d-AWS/patrol/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.11%20%7C%203.12-blue)
![License](https://img.shields.io/badge/license-MIT-green)

A small, config-driven **health-check and auto-remediation** toolkit — the "is it up? no? fix it." loop, as one dependency-light CLI.

Describe your services, how to check each one, and what to do when it's down — all in a single YAML file. `patrol` runs the checks and, when something is unhealthy, takes the remediation action. It is **dry-run by default**: it will *tell* you what it would do and only acts when you pass `--apply`.

```text
$ patrol examples/patrol.example.yaml          # safe: dry-run

[OK ] nginx: exit 0
[DOWN] api-health: http 502
       -> DRY-RUN: would run `docker restart api`
[DOWN] postgres-port: port closed
```

---

## Design principles

- **Safe by default.** Checks are read-only; remediations never run unless you explicitly pass `--apply`. You can always see the plan first.
- **Bounded action.** Every remediation has `max_attempts` and a `cooldown` — `patrol` won't thrash a broken service in a restart loop.
- **No magic.** Checks and fixes are plain shell commands, HTTP calls, or TCP probes. What you put in the file is exactly what runs.
- **Light.** Standard library for checks; just `pydantic` + `PyYAML` as dependencies.

## Checks

| Type | Healthy when | Fields |
|---|---|---|
| `command` | the command exits `expect_exit` (default `0`) | `command` |
| `http` | a GET returns `expect_status` (default `200`) | `url` |
| `port` | a TCP connection succeeds | `host`, `port` |

## Configuration

```yaml
# patrol.yaml
interval: 30            # seconds between cycles in --loop mode

targets:
  - name: nginx
    check:
      type: command
      command: "systemctl is-active --quiet nginx"
    remediation:
      command: "systemctl restart nginx"
      max_attempts: 3
      cooldown_seconds: 120

  - name: api-health
    check:
      type: http
      url: "http://localhost:8000/health"
      expect_status: 200
    remediation:
      command: "docker restart api"

  - name: postgres-port
    check:
      type: port
      host: "127.0.0.1"
      port: 5432
```

> Fleet note: a remediation command can be anything — including `ssh web01 'systemctl restart nginx'` — so one config can patrol many hosts.

## Usage

```bash
make install

patrol patrol.yaml                 # dry-run: report + what WOULD be fixed
patrol patrol.yaml --apply         # actually run remediations
patrol patrol.yaml --loop --apply  # run forever on the interval (self-healing)
patrol patrol.yaml --json          # machine-readable output
```

The exit code is `0` when everything is healthy and `1` when any target is down — so a one-shot run doubles as a CI/monitoring gate.

## Deploying it (systemd timer)

`patrol` is a one-shot command, so a timer is all you need — no daemon to babysit. Units are in [`deploy/`](deploy/):

```bash
sudo cp deploy/patrol.service deploy/patrol.timer /etc/systemd/system/
sudo systemctl enable --now patrol.timer
```

Or the one-liner crontab equivalent:

```cron
*/2 * * * * /opt/patrol/.venv/bin/python -m patrol /etc/patrol/patrol.yaml --apply
```

## CI/CD

[`.github/workflows/ci.yml`](.github/workflows/ci.yml) lints with `ruff` and runs the `pytest` suite on Python **3.11 and 3.12** on every push and PR. The engine's logic — remediation gating, attempt limits, cooldowns — is covered against a mock executor, so nothing real is ever run in CI.

## Tech

Python 3.12 · Pydantic v2 · PyYAML · pytest · ruff · GitHub Actions · systemd

## Roadmap

- [ ] Notifications on state change (webhook / email)
- [ ] Per-target parallelism for large fleets
- [ ] `patrol plan` to validate config and print the action graph
- [ ] Prometheus textfile output

## License

MIT © JC McGhee
