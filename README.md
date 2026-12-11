# gitops-kind-lab

A Kubernetes and GitOps lab that runs on a laptop. One script creates a three-node [kind](https://kind.sigs.k8s.io) cluster with ingress-nginx and Argo CD, then hands a small web app, packaged as a Helm chart, to Argo CD. From then on you deploy by editing files in Git.

[![CI](https://github.com/umair935/gitops-kind-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/umair935/gitops-kind-lab/actions/workflows/ci.yml)
![Kubernetes](https://img.shields.io/badge/Kubernetes-326CE5?style=flat&logo=kubernetes&logoColor=white)
![Helm](https://img.shields.io/badge/Helm-0F1689?style=flat&logo=helm&logoColor=white)
![Argo CD](https://img.shields.io/badge/Argo%20CD-EF7B4D?style=flat&logo=argo&logoColor=white)
![kind](https://img.shields.io/badge/kind-local%20cluster-326CE5?style=flat)

<p align="center"><img src="docs/images/poster.jpg" alt="gitops-kind-lab overview" width="460"></p>

## Screenshots

<p>
  <img src="docs/images/01-git-is-the-source-of-truth.jpg" alt="Git is the source of truth" width="49%">
  <img src="docs/images/02-production-habits-in-a-local-lab.jpg" alt="Production habits in a local lab" width="49%">
</p>

## What is in the lab

```
GitHub repo (charts/hello + values-dev.yaml)
        │  Argo CD polls and syncs
        ▼
kind cluster: control plane + 2 workers
  ├── argocd         Argo CD
  ├── ingress-nginx  ports 80/443 mapped to your machine
  └── hello          Deployment (2 pods), Service, Ingress, ConfigMap, PodDisruptionBudget
```

| Path | What it is |
|---|---|
| `app/` | Tiny Python web service with `/`, `/healthz`, `/readyz` and `/metrics`, plus its Dockerfile and tests |
| `charts/hello/` | Helm chart: Deployment, Service, ConfigMap, optional Ingress and HPA, PodDisruptionBudget, `helm test` hook |
| `kind/cluster.yaml` | Three-node cluster with ports 80 and 443 forwarded to the ingress controller |
| `argocd/application.yaml` | Argo CD Application with automated sync, pruning and self-heal |
| `scripts/up.sh`, `down.sh` | Create and delete the whole lab |

The chart follows the habits you would want in production: pods run as non-root with a read-only filesystem and all capabilities dropped, readiness and liveness probes, resource requests, `maxUnavailable: 0` rolling updates, and a config checksum annotation so pods restart when the message changes.

## Requirements

[Docker](https://docs.docker.com/get-docker/), [kind](https://kind.sigs.k8s.io/docs/user/quick-start/#installation) and [kubectl](https://kubernetes.io/docs/tasks/tools/). Helm is optional (only for running the chart without Argo CD). About 4 GB of free RAM.

## Step by step

**1. Fork this repository** so Argo CD can watch your own copy, then set `repoURL` in `argocd/application.yaml` to your fork.

**2. Start the lab.**

```bash
./scripts/up.sh
```

It creates the cluster, builds the app image and loads it into the nodes, installs ingress-nginx and Argo CD, and creates the Application. At the end it prints the Argo CD password.

**3. Open the app** at http://hello.localtest.me/ (`localtest.me` always resolves to 127.0.0.1). Refresh a few times and the `pod` field changes as requests go to both replicas.

**4. Open Argo CD.**

```bash
kubectl -n argocd port-forward svc/argocd-server 8443:443
```

Go to https://localhost:8443, log in as `admin` with the printed password, and open the `hello` application to see every resource it manages.

**5. Deploy by committing.** Change `message` in `charts/hello/values-dev.yaml`, commit and push. Within about three minutes (or press Refresh in Argo CD) the ConfigMap changes, the checksum annotation changes, and the pods roll one at a time with no downtime.

**6. Watch self-heal.** Break something by hand:

```bash
kubectl -n hello scale deployment hello --replicas=0
```

Argo CD notices the cluster no longer matches Git and scales it back to two.

**7. Roll back** by reverting the commit, or from the History tab in Argo CD.

**8. Clean up.**

```bash
./scripts/down.sh
```

## Running the chart without Argo CD

```bash
helm install hello charts/hello -n hello --create-namespace --wait
helm test hello -n hello
```

## CI

- **lint:** app unit tests, `helm lint` with both values files, every rendered manifest checked against Kubernetes 1.31 schemas with kubeconform, and shellcheck on the scripts
- **kind:** creates a real kind cluster from `kind/cluster.yaml`, builds and loads the image, installs the chart, runs `helm test`, upgrades with a new message and tests again, and validates the Argo CD Application against the real CRD

## License

MIT
