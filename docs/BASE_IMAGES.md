# Base image manifests

Verified by [Base image lock #12](https://github.com/jlopfri921/ppddand-simu/actions/runs/49012166882) on 2026-12-12.

| Reference | Manifest digest |
|---|---|
| `caddy:2.11-alpine` | `sha256:003a97808e781aa9f7e75cc2f43d34d461099031faf5e20faefb9f61126836f0` |
| `nginx:alpine` | `sha256:15306c4d74667b1bc983f3683fd35331b2eceb1325c860df6905b568b3a0ebbb` |
| `node:22-alpine` | `sha256:2dcba0c1231f6aeb65339ab6c76a46f4c1e5f697de5a48243abdcbf50edbc498` |
| `postgres:17-alpine` | `sha256:69bacad2d537e24ac7f3e54cf875c3f0c2e8a985a40db3f63d27ab777748cd67` |
| `python:3.12-alpine` | `sha256:bc21b0346f531d55bcf3759f1f03df668fa0f0ba6bb1f5fa50f395f9dd680ea7` |

These are registry manifest digests, not local image IDs. Pinning them fixes the base manifest, but package upgrades during builds still depend on current Alpine repositories. The resulting images are not bit-for-bit reproducible. Security updates require a reviewed digest change and fresh integration and vulnerability scans. The current PostgreSQL and gateway findings remain release blockers; recording these digests does not waive them.
