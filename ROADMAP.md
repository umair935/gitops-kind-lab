# Roadmap

- [x] Demo app with health, readiness and metrics endpoints
- [x] Helm chart with security context, probes, PDB, optional ingress and HPA
- [x] helm test hook
- [x] Three-node kind cluster with ingress port mappings
- [x] Argo CD Application with automated sync, prune and self-heal
- [x] One-command setup and teardown scripts
- [x] CI: lint, kubeconform, shellcheck and an install-and-test job on kind
- [x] Step-by-step guide

Ideas for later

- Separate dev and prod environments with an ApplicationSet
- Prometheus and Grafana scraping the app's /metrics
