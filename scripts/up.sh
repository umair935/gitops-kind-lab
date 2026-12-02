#!/usr/bin/env bash
# Creates the kind cluster, ingress-nginx and Argo CD, then hands the app to Argo CD.
set -euo pipefail
cd "$(dirname "$0")/.."

CLUSTER=gitops-lab
IMAGE=gitops-kind-lab/hello:0.1.0
INGRESS_NGINX_VERSION=${INGRESS_NGINX_VERSION:-controller-v1.12.1}
ARGOCD_VERSION=${ARGOCD_VERSION:-stable}

need() { command -v "$1" >/dev/null || { echo "Missing $1. See the README for install links."; exit 1; }; }
need docker; need kind; need kubectl

if ! kind get clusters | grep -qx "$CLUSTER"; then
  echo "==> Creating kind cluster"
  kind create cluster --config kind/cluster.yaml
fi

echo "==> Building the app image and loading it into the cluster"
docker build -t "$IMAGE" app
kind load docker-image "$IMAGE" --name "$CLUSTER"

echo "==> Installing ingress-nginx ($INGRESS_NGINX_VERSION)"
kubectl apply -f "https://raw.githubusercontent.com/kubernetes/ingress-nginx/${INGRESS_NGINX_VERSION}/deploy/static/provider/kind/deploy.yaml"
kubectl -n ingress-nginx rollout status deployment/ingress-nginx-controller --timeout=180s

echo "==> Installing Argo CD ($ARGOCD_VERSION)"
kubectl create namespace argocd --dry-run=client -o yaml | kubectl apply -f -
kubectl -n argocd apply --server-side -f "https://raw.githubusercontent.com/argoproj/argo-cd/${ARGOCD_VERSION}/manifests/install.yaml"
kubectl -n argocd rollout status deployment/argocd-server --timeout=300s
kubectl -n argocd rollout status deployment/argocd-repo-server --timeout=300s

echo "==> Creating the Argo CD Application"
kubectl apply -f argocd/application.yaml

echo "==> Waiting for the first sync"
for _ in $(seq 1 60); do
  status=$(kubectl -n argocd get application hello -o jsonpath='{.status.sync.status}/{.status.health.status}' 2>/dev/null || true)
  [ "$status" = "Synced/Healthy" ] && break
  sleep 5
done
echo "Application status: ${status:-unknown}"

password=$(kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath='{.data.password}' | base64 -d)
cat <<INFO

Done.
  App:      http://hello.localtest.me/
  Argo CD:  kubectl -n argocd port-forward svc/argocd-server 8443:443
            then open https://localhost:8443 (user: admin, password: $password)
INFO
