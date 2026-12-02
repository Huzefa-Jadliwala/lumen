# Deployment

## Docker Compose (local or a single VM)

```bash
cp .env.example .env     # add the key
docker compose up --build
```

| Service | Image | Port | What |
|---|---|---|---|
| `api` | `backend/Dockerfile` (python:3.12-slim, non-root user) | internal 8000 | FastAPI, health check on `/api/health` |
| `web` | `frontend/Dockerfile` (Node build → nginx:1.27-alpine) | **8080** (`LUMEN_PORT`) | Static app; forwards `/api` to `api:8000` |

nginx allows 40 MB uploads and a 300 s read timeout (an article can take 30–90 s on a free tier), and serves
`.mjs` as JavaScript (the pdf.js worker). `samples/` is mounted read-only for "Try with sample PDFs".
Tested on 2026-11-27: build, health check, a real Gemini run through nginx, and the PDF viewer.

The `api` container keeps its SQLite file and the uploaded PDFs (`/srv/data/files`) in the named volume
`lumen-data` (mounted at `/srv/data`), so the data
survives `docker compose down` and `up --build`. `docker compose down -v` deletes it.

## Demo deployment: one VM on Google Cloud (built 2026-11-27)

The live demo runs the same Docker Compose setup on one small VM in Belgium. Images are built on the laptop and
copied over SSH, so the VM never builds and no image registry is needed.

| Part | Value |
|---|---|
| Project | `lumen-demo-515922` (personal Google account, Free Trial credit) |
| VM | `lumen-vm`, e2-small (2 vCPU shared, 2 GB), Debian 12, 10 GB balanced disk, zone `europe-west1-b` (Belgium) |
| Cost | US$14.45/month shown by the console for this VM + disk (2026-11-27); paid from the trial credit |
| Docker | Docker Engine + Compose plugin from Docker's apt repository |
| Access | Caddy (`deploy/Caddyfile`, `deploy/docker-compose.vm.yml`) is the only public entry: HTTPS with a Let's Encrypt certificate (renewed automatically) and one login (basic auth; Lumen itself has no users). Firewall rule `lumen-allow-https`: tcp 80/443 + udp 443 from anywhere. The web container is not published on the VM |
| Login | `deploy/set-password.sh` (run by the owner): the password is hashed on the laptop (bcrypt), only the hash goes to `~/lumen/caddy.env` (mode 600) |
| IP | Static address `lumen-ip` (207.175.137.53), US$0.005/hour while attached to the VM (Google network pricing, 2026-11-27); US$0.01/hour if reserved but unused |
| DNS | GoDaddy: A record `lumen` → 207.175.137.53, so `lumen.zavex.in` points to the VM |
| URL | `https://lumen.zavex.in` |
| Data | `lumen-data` volume on the VM disk (SQLite + uploaded PDFs) |
| Secrets | `~/lumen/.env` on the VM, copied once by hand, mode 600. Never in an image |

**Update the demo** (from the project root):

```bash
./deploy/deploy.sh        # checks → build → copy images → copy compose + samples → start → health check
```

`deploy/deploy.sh` runs the backend tests, ruff and the frontend lint first and stops on a failure. It needs the
`gcloud` CLI, logged in with `gcloud auth login`. The first run creates the SSH key. On the VM it runs
`docker compose -f docker-compose.yml -f docker-compose.vm.yml up -d` (the app plus Caddy). Change the login with
`./deploy/set-password.sh`; it restarts Caddy.

**First-time setup** (already done for `lumen-vm`):

```bash
gcloud compute instances create lumen-vm --zone=europe-west1-b --machine-type=e2-small \
  --image-family=debian-12 --image-project=debian-cloud --boot-disk-size=10GB --boot-disk-type=pd-balanced \
  --tags=lumen-web --labels=app=lumen
gcloud compute addresses create lumen-ip --addresses=<the VM's IP> --region=europe-west1   # keep the IP
gcloud compute firewall-rules create lumen-allow-https --direction=INGRESS --action=ALLOW \
  --rules=tcp:80,tcp:443,udp:443 --source-ranges=0.0.0.0/0 --target-tags=lumen-web
# DNS (GoDaddy): A record lumen -> the VM's IP
# then install Docker on the VM (docs.docker.com/engine/install/debian), copy the .env and set the login:
gcloud compute scp .env lumen-vm:~/lumen/.env --zone=europe-west1-b
./deploy/set-password.sh
```

**Open ports.** Besides `lumen-allow-https`, the project's default network rules allow SSH on 22 (key login only; `deploy.sh`
uses it), ping, and RDP on 3389 (nothing listens there on Debian). To tighten: SSH only from Google's IAP range
(35.235.240.0/20) and delete `default-allow-rdp`.

The in-app diagram **Architecture → Live deployment (VM)** shows this setup.

**Limits, said openly:** one VM is a single point of failure, basic auth is one shared login (no users, no SSO),
and there is no CI. For production, see the architecture below.

## Proposed production architecture: Kubernetes on Google Cloud (GKE)

Not built in the POC. The in-app diagram **Architecture → Production plan (proposal)** shows the same;
**Live deployment (VM)** shows what runs today. It uses common, proven Kubernetes tools; on Google Cloud the cluster is GKE.

```
 Agency editors ──HTTPS──> Cloud Load Balancer ──> Traefik ingress (cert-manager TLS) ──login──> Keycloak (agency SSO)
                                                     │ /                    │ /api
                                              lumen-web pods        lumen-api pods (HPA) ──> Postgres (CloudNativePG,
                                              (nginx, React)               │ job              3 instances) ──backups──> Cloud Storage
                                                                       RabbitMQ ──> lumen-worker pods ──> Vertex AI Gemini (EU)
                                                                                     ▲ KEDA: more workers when the queue grows
 Sealed Secrets · NetworkPolicies (default deny) · Prometheus + Grafana + Loki (metrics, dashboards, logs, alerts)

 GitLab ──merge to main──> GitLab CI runner in the cluster (lint, tests, Kaniko build) ──> Artifact Registry
                          ──> kubectl apply -k overlays/dev, then overlays/prod
```

| Concern | Choice | Why |
|---|---|---|
| Compute | GKE (Kubernetes), EU region; cluster autoscaler | The same two images run as pods; lumen-web and lumen-api with 2+ replicas and an HPA |
| Long runs | RabbitMQ + lumen-worker pods (same image, other start command), scaled by KEDA on queue length | The API returns a job id at once, the UI polls; failed jobs are retried, then go to a dead-letter queue |
| Ingress / TLS | Traefik + cert-manager (Let's Encrypt) | What Caddy does today, inside the cluster |
| Login | Keycloak (OIDC), one realm per agency | Real accounts instead of one shared login; the API checks the token |
| Model | Vertex AI Gemini (EU) | Data stays in the EU, enterprise terms; with LiteLLM only `LLM_MODEL=vertex_ai/…` changes. Workload Identity links the worker to a Google service account, so no model key exists |
| Database | Postgres with the CloudNativePG operator: 1 primary + 2 replicas, failover, continuous backups to Cloud Storage | `DATABASE_URL` points here; same models, repositories and Alembic migrations |
| Files | Cloud Storage | A Cloud Storage `FileStore` replaces today's folder (same methods); PDFs and DB backups |
| Secrets | Sealed Secrets | Committed encrypted to git; only the controller in the cluster can open them |
| Network | NetworkPolicies, default deny | Each pod may only reach what it needs (e.g. only the worker reaches the model) |
| Observability | Prometheus + Grafana + Loki, uptime checks | The `key=value` logs already include step, tokens and seconds per AI call; alerts on errors, queue length, failed jobs |
| Cost control | Token count per request (already in the code) + budget alerts | Per-agency daily budgets and rate limits at the ingress |
| CI/CD | GitLab CI (runner in the cluster): lint, tests, Kaniko build, push to Artifact Registry, Kustomize overlays `dev` → `prod` | Same checks as `deploy.sh`; every image kept, so a rollback is deploying the previous one |

**Simpler alternative.** For one small service, Cloud Run (with Cloud SQL and a task queue) would be less to
operate. GKE fits when Lumen runs next to other services, and it is the stack I know how to run and debug.

**GDPR.** Uploaded PDFs are company marketing material, but they can contain names. Keep data in an EU region,
set retention (e.g. delete PDFs after 30 days), and log tokens and cost, not document text.
