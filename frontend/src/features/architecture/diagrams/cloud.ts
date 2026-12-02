import { box, edge, zone, type Diagram } from '../canvas/types'

// Proposed production setup: Kubernetes on Google Cloud (GKE), with common, proven Kubernetes tools
// (docs/deployment.md, "Proposed production architecture"). Not built in the POC; what runs today is the previous
// tab, "Live deployment (VM)".
export const cloudDiagram: Diagram = {
  id: 'cloud',
  label: 'Production plan (proposal)',
  nodes: [
    box('users', -340, 260, { kind: 'ui', title: 'Agency editors', sub: 'browser · agency account', width: 190 }),
    box('gitlab', -340, 900, {
      kind: 'external',
      title: 'GitLab',
      sub: 'merge request → main',
      width: 190,
      detail: 'Every merge to main starts the pipeline; dev deploys first, prod after a check.',
    }),

    zone('z-gcp', -60, 0, 1620, 1040, 'Google Cloud · EU region (e.g. europe-west1)'),
    box('lb', -30, 260, {
      kind: 'external',
      title: 'Cloud Load Balancer',
      sub: 'one public IP · TCP',
      detail: 'Created by GKE for Traefik’s Service of type LoadBalancer. The only way in from the internet.',
    }),

    zone('z-gke', 200, 30, 1040, 980, 'GKE cluster · namespaces lumen-dev, lumen (Kustomize overlays)'),
    box('keycloak', 230, 80, {
      kind: 'code',
      title: 'Keycloak',
      sub: 'login · agency SSO (OIDC)',
      detail: 'Every editor signs in with their own account; one realm per agency. The API checks the token on every request.',
    }),
    box('traefik', 230, 260, {
      kind: 'code',
      title: 'Traefik ingress',
      sub: 'HTTPS by cert-manager',
      detail: 'Routes / to lumen-web and /api to lumen-api. cert-manager gets and renews the Let’s Encrypt certificates (what Caddy does today).',
    }),
    box('web', 520, 140, {
      kind: 'code',
      title: 'lumen-web pods',
      sub: 'nginx · the React app',
      detail: 'Today’s frontend image, unchanged. 2 replicas, so a restart or a node change never takes the app down.',
    }),
    box('api', 520, 300, {
      kind: 'code',
      title: 'lumen-api pods',
      sub: 'FastAPI · autoscaled (HPA)',
      detail: 'Today’s backend image. Answers short requests directly; reading PDFs and writing articles become jobs on the queue, so no request waits 90 s. /api/health is the readiness probe. More pods under load (Horizontal Pod Autoscaler).',
    }),
    box('rabbit', 520, 470, {
      kind: 'data',
      title: 'RabbitMQ',
      sub: 'job queue · retries',
      detail: 'The API publishes a job and returns a job id at once; the UI polls its status. A failed job is retried, then lands in a dead-letter queue instead of being lost.',
    }),
    box('worker', 810, 470, {
      kind: 'code',
      title: 'lumen-worker pods',
      sub: 'OCR · facts · writer · checks',
      detail: 'The same backend image with another start command: takes jobs from RabbitMQ and runs the pipeline.',
    }),
    box('keda', 810, 640, {
      kind: 'code',
      title: 'KEDA',
      sub: 'scales workers by queue length',
      detail: 'Watches the queue: 0 jobs → few workers, a burst of uploads → more workers; the cluster autoscaler adds nodes when pods do not fit.',
    }),
    box('postgres', 810, 140, {
      kind: 'data',
      title: 'Postgres · CloudNativePG',
      sub: '3 instances · failover',
      detail: 'An operator runs Postgres inside the cluster: one primary, two replicas, automatic failover, continuous backups to Cloud Storage. DATABASE_URL points here; the same models and Alembic migrations as today.',
    }),

    box('sealed', 230, 790, {
      kind: 'code',
      title: 'Sealed Secrets',
      sub: 'encrypted, safe in git',
      detail: 'Secrets (database password, Keycloak client secret) are committed encrypted; only the controller in the cluster can open them.',
    }),
    box('monitoring', 520, 790, {
      kind: 'code',
      title: 'Prometheus · Grafana · Loki',
      sub: 'metrics · dashboards · logs',
      detail: 'Dashboards for tokens, latency and pass rate (the app already logs step, tokens and seconds per AI call; never document text). Alerts on errors, a full queue, failed jobs; uptime checks from outside.',
    }),
    box('netpol', 810, 790, {
      kind: 'code',
      title: 'NetworkPolicies',
      sub: 'default deny',
      detail: 'Pods may only talk to what is allowed: web → api, api/worker → Postgres, RabbitMQ; only the worker reaches the model.',
    }),
    box('runner', 230, 900, {
      kind: 'code',
      title: 'GitLab CI runner',
      sub: 'lint · tests · Kaniko build',
      detail: 'Runs in the cluster: the checks deploy.sh runs today, then builds both images with Kaniko (no Docker daemon needed), pushes them, and applies kubectl apply -k overlays/dev; overlays/prod after a check. A bad release is rolled back to the previous image.',
    }),

    box('gcs', 1300, 140, {
      kind: 'data',
      title: 'Cloud Storage',
      sub: 'PDFs · database backups',
      detail: 'Uploaded PDFs and thumbnails (a Cloud Storage FileStore replaces today’s folder, same methods) and the Postgres backups. Retention, e.g. delete PDFs after 30 days (GDPR).',
    }),
    box('vertex', 1300, 470, {
      kind: 'ai',
      title: 'Vertex AI · Gemini',
      sub: 'EU region · no API key',
      detail: 'Through LiteLLM with LLM_MODEL=vertex_ai/…: a configuration change. The worker’s Kubernetes service account is linked to a Google service account (Workload Identity), so no model key exists.',
    }),
    box('registry', 1300, 900, {
      kind: 'data',
      title: 'Artifact Registry',
      sub: 'versioned images',
      detail: 'Private image store; every build is kept, so any earlier version can be deployed again.',
    }),
  ],
  edges: [
    edge('users', 'lb', { label: 'HTTPS', animated: true }),
    edge('lb', 'traefik'),
    edge('traefik', 'keycloak', { from: 't', to: 'b', label: 'login', dashed: true }),
    edge('traefik', 'web', { label: '/' }),
    edge('traefik', 'api', { label: '/api' }),
    edge('api', 'postgres'),
    edge('api', 'rabbit', { from: 'b', to: 't', label: 'job' }),
    edge('rabbit', 'worker'),
    edge('worker', 'postgres', { from: 't', to: 'b', dashed: true }),
    edge('keda', 'worker', { from: 't', to: 'b', label: 'scale', dashed: true }),
    edge('worker', 'vertex', { animated: true }),
    edge('postgres', 'gcs', { label: 'backups', dashed: true }),
    edge('gitlab', 'runner', { label: 'merge to main' }),
    edge('runner', 'registry', { label: 'push images', dashed: true }),
  ],
}
