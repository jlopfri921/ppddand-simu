# Base image manifests

Original manifests verified by [Base image lock #12](https://github.com/jlopfri921/ppddand-simu/actions/runs/49012166882) on 2026-12-12.

| Reference | Manifest digest |
|---|---|
| `alpine:3.23` (Caddy) | `sha256:469c9ea410b9215eaee7976ba6c0639039b444be8e5d638f7abbada189971eb2` |
| `nginx:alpine` | `sha256:15306c4d74667b1bc983f3683fd35331b2eceb1325c860df6905b568b3a0ebbb` |
| `node:22-alpine` | `sha256:2dcba0c1231f6aeb65339ab6c76a46f4c1e5f697de5a48243abdcbf50edbc498` |
| `postgres:17-alpine` | `sha256:69bacad2d537e24ac7f3e54cf875c3f0c2e8a985a40db3f63d27ab777748cd67` |
| `python:3.12-alpine` | `sha256:bc21b0346f531d55bcf3759f1f03df668fa0f0ba6bb1f5fa50f395f9dd680ea7` |

These are registry manifest digests, not local image IDs. Pinning them fixes the base manifest, but package upgrades during builds still depend on current Alpine repositories. The resulting images are not bit-for-bit reproducible. Security updates require a reviewed digest change and fresh integration and vulnerability scans. The integrated gateway scan #22 reports no findings. Container inventory #25 supersedes the earlier PostgreSQL findings: all four runtime images passed the HIGH/CRITICAL gate without exclusions, with five MEDIUM and one LOW finding in the backend. This is scan evidence, not a guarantee of absence of vulnerabilities.

The gateway base was replaced and verified by [Base image lock #16](https://github.com/jlopfri921/ppddand-simu/actions/runs/49014258483). Its digest is now pinned in the Dockerfile.

## Integrated verification

- [Base image lock #19](https://github.com/jlopfri921/ppddand-simu/actions/runs/49015050817): all five external manifests matched the pinned references; scratch is not a registry image.
- [Container inventory #25](https://github.com/jlopfri921/ppddand-simu/actions/runs/49015055836): OS package coverage db 46, gateway 18, backend 152, frontend 72; zero HIGH and CRITICAL findings. Backend retains five MEDIUM and one LOW finding.
- [Database upgrade #2](https://github.com/jlopfri921/ppddand-simu/actions/runs/49014941467): schema 0050 to 0052 and backup restoration to 0050 passed with the replacement PostgreSQL image.

The PostgreSQL image uses a pinned upstream stage, su-exec in place of Gosu, and a scratch final stage containing the effective filesystem. Upstream metadata, licensing and filesystem provenance must remain under review for future updates. Full recovery regression [#5](https://github.com/jlopfri921/ppddand-simu/actions/runs/49014941498), general CI [#1145](https://github.com/jlopfri921/ppddand-simu/actions/runs/49015408623) and network policy [#6](https://github.com/jlopfri921/ppddand-simu/actions/runs/49015404662) passed. The network policy verifies effective non-root PostgreSQL and backend processes, backend NoNewPrivs, zero effective capabilities and default loopback-only publication in four Compose configurations. Runtime installation was tested in HTTP; recovery exercised HTTPS. The six residual backend findings were subsequently investigated and superseded by the installer-free backend audit described below.

## Installer-free backend and integrated security baseline

[Container inventory #29](https://github.com/jlopfri921/ppddand-simu/actions/runs/49017258816) at `04659054ebde6484f32ee58cbf8a2144b95a0d80` supersedes #25 and #26: zero reported findings across db, gateway, backend and frontend, with OS package counts 46, 18, 152 and 72 respectively. The backend build stage installs locked application dependencies, removes pip, setuptools and ensurepip, and copies its effective filesystem into a scratch runtime stage. The candidate additionally checked Python dependency coverage and imports ([candidate #2](https://github.com/jlopfri921/ppddand-simu/actions/runs/49016658977)).

[Base image lock #22](https://github.com/jlopfri921/ppddand-simu/actions/runs/49017258828), [network policy #9](https://github.com/jlopfri921/ppddand-simu/actions/runs/49017258881) and [database upgrade #3](https://github.com/jlopfri921/ppddand-simu/actions/runs/49017310414) passed. [Recovery #6](https://github.com/jlopfri921/ppddand-simu/actions/runs/49017304815) and general CI [#1159](https://github.com/jlopfri921/ppddand-simu/actions/runs/49017263311) passed with the installer-free runtime. The F3.01f technical container acceptance checklist is complete for this audited baseline; distribution licensing, deployment on the target host and overall release acceptance remain separate gates. Zero reported findings is a point-in-time scanner result, not a guarantee of absolute security or permission to release. Future rebuilds must repeat the scans and functional checks. Licensing and distribution review remains separate.
