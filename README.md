# TaskBoard — Kubernetes Deployment Patterns with Helm & Kustomize

A small Flask + Redis API deployed to Kubernetes **two different, idiomatic ways** in the same repo, so the trade-offs between the two most common Kubernetes configuration-management tools are directly comparable:

| | Helm | Kustomize |
|---|---|---|
| Location | `helm/taskboard/` | `kustomize/` |
| Mechanism | Templating (`values.yaml` + Go templates) | Patching (base + overlays, no templating) |
| Environments | `values-dev.yaml`, `values-prod.yaml` | `overlays/dev`, `overlays/staging`, `overlays/prod` |
| Package/version | Chart.yaml (semver, packageable, shareable) | Plain Kubernetes YAML (no packaging step) |

No cloud provider is required — everything runs locally on `kind` or `minikube`, and CI proves it by deploying both ways on an ephemeral cluster.

## Architecture

```
Client -> Service (taskboard) -> Deployment (Flask API) -> Service (taskboard-redis) -> Deployment (Redis)
```

- `GET /healthz` / `GET /readyz` — liveness/readiness probes
- `GET /tasks` / `POST /tasks` — task list backed by Redis

## Repo layout

```
.
├── app/                     # Flask application
├── Dockerfile
├── helm/taskboard/          # Helm chart
│   ├── Chart.yaml
│   ├── values.yaml
│   ├── values-dev.yaml
│   ├── values-prod.yaml
│   └── templates/
├── kustomize/
│   ├── base/                # shared raw manifests
│   └── overlays/{dev,staging,prod}/
└── .github/workflows/ci.yml # lint + build + smoke test on kind
```

## Run it locally

Prereqs: Docker, `kind`, `kubectl`, `helm`.

```bash
# 1. Build the image and load it into a local kind cluster
kind create cluster --name taskboard
docker build -t taskboard:local .
kind load docker-image taskboard:local --name taskboard

# 2. Deploy with Helm
helm install taskboard ./helm/taskboard \
  -f ./helm/taskboard/values-dev.yaml \
  --set image.repository=taskboard --set image.tag=local

kubectl port-forward svc/taskboard-taskboard 8080:80
curl localhost:8080/healthz

# 3. Tear down, then deploy the same app with Kustomize instead
helm uninstall taskboard
kubectl apply -k ./kustomize/overlays/dev
kubectl port-forward svc/taskboard -n taskboard-dev 8080:80
curl localhost:8080/healthz
```

## What this project demonstrates

- Writing a Helm chart from scratch: `Chart.yaml`, `_helpers.tpl`, conditional templates (`ingress.yaml`, `hpa.yaml` only render `if .Values.X.enabled`), and per-environment values files.
- Kustomize's layered model: a single `base/` with strategic-merge patches (`replica-patch.yaml`), a targeted patch (`configmap-patch.yaml`), and a **JSON6902 patch** (`resources-patch.json`) for prod resource limits — showing both patch styles in one repo.
- CI (`.github/workflows/ci.yml`) that: builds and pushes the image to GHCR, runs `helm lint` + `helm template` across all three values files, runs `kubectl kustomize` across all overlays, then spins up a real `kind` cluster and deploys the app **both ways** as an end-to-end smoke test — not just static linting.

## Why two tools for one app?

Helm is better when you need packaging, versioning, and distribution (e.g. publishing a chart others install). Kustomize is better when you want to manage plain Kubernetes YAML without a templating layer and patch it per environment. Production platforms often use both — e.g. Kustomize patching a chart's rendered output. This repo keeps them separate so each tool's mechanics are clear on their own.

## License

MIT — see [LICENSE](LICENSE).
