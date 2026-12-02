import { box, edge, zone, type Diagram } from '../canvas/types'

// What runs today at https://lumen.zavex.in (docs/deployment.md, "Demo deployment"): one VM with Docker Compose.
// The production plan is the next tab, "Production plan (proposal)".
export const deploymentDiagram: Diagram = {
  id: 'deployment',
  label: 'Live deployment (VM)',
  nodes: [
    box('dns', 0, -60, {
      kind: 'external',
      title: 'DNS · GoDaddy',
      sub: 'lumen.zavex.in → 207.175.137.53',
      detail: 'An A record points the name to the VM’s static IP address (lumen-ip), so it stays the same after a VM restart.',
    }),
    box('browser', 0, 140, { kind: 'ui', title: 'Editor’s browser', sub: 'https://lumen.zavex.in' }),
    box('laptop', 0, 470, {
      kind: 'code',
      title: 'Laptop · deploy/deploy.sh',
      sub: 'tests + lint → build both images',
      detail: 'Runs the checks, builds the images with docker compose, copies them and the compose files over SSH, starts the containers and waits for /api/health.',
      files: ['deploy/deploy.sh', 'deploy/common.sh'],
    }),

    zone('z-vm', 260, 60, 1220, 560, 'lumen-vm · Google Cloud'),
    box('firewall', 290, 140, {
      kind: 'external',
      title: 'Firewall',
      sub: '80 + 443 for the app · 22 for SSH',
      detail: 'The VM: e2-small (2 vCPU shared, 2 GB), Debian 12, europe-west1-b (Belgium), static IP lumen-ip. lumen-allow-https opens TCP 80/443 and UDP 443 (HTTP/3). Google’s default rules also allow SSH on 22 (key login only; deploy.sh uses it), ping, and RDP on 3389 (nothing listens there on Linux). To tighten: SSH only through Google’s IAP range, delete the RDP rule.',
    }),
    box('letsencrypt', 600, -60, {
      kind: 'external',
      title: 'Let’s Encrypt',
      sub: 'free HTTPS certificates',
      detail: 'Caddy proves it controls lumen.zavex.in (a check over port 80), gets a certificate valid for 90 days and renews it on its own.',
    }),

    zone('z-compose', 540, 90, 900, 510, 'Docker Compose'),
    box('caddy', 600, 140, {
      kind: 'code',
      title: 'caddy · ports 80, 443',
      sub: 'HTTPS · login · the only public door',
      detail: 'Turns HTTPS into plain HTTP inside the VM, asks for the one shared login (basic auth, password stored as a bcrypt hash), then passes every request to web.',
      files: ['deploy/Caddyfile', 'deploy/docker-compose.vm.yml'],
    }),
    box('web', 900, 140, {
      kind: 'code',
      title: 'web · nginx',
      sub: 'React app · /api → api',
      detail: 'Serves the built React files; any app URL gets index.html (clean URLs survive a reload); /api/… is forwarded to the api container. No port open to the outside.',
      files: ['frontend/Dockerfile', 'frontend/nginx.conf'],
    }),
    box('api', 1190, 140, {
      kind: 'code',
      title: 'api · FastAPI',
      sub: 'port 8000 · inside Docker only',
      detail: 'The Python backend, run as a non-root user. Reachable only from web, by the name "api" on Docker’s internal network. Health check every 10 s.',
      files: ['backend/Dockerfile', 'docker-compose.yml'],
    }),
    box('caddydata', 600, 300, {
      kind: 'data',
      title: 'Volume caddy-data',
      sub: 'certificates',
      detail: 'Kept across restarts, so Caddy does not ask Let’s Encrypt again each time.',
    }),
    box('secrets', 900, 300, {
      kind: 'data',
      title: '.env · caddy.env',
      sub: 'on the VM disk only · mode 600',
      detail: '.env holds the model key (read by api), caddy.env the login with the password hash (read by caddy). Copied once by hand; never in an image or in git.',
    }),
    box('lumendata', 1190, 300, {
      kind: 'data',
      title: 'Volume lumen-data',
      sub: 'SQLite + uploaded PDFs',
      detail: 'Outside the image, so a new deploy replaces the code but keeps every saved pair and article. Deleted only by docker compose down -v.',
    }),
    box('images', 900, 470, {
      kind: 'code',
      title: 'Images lumen-api · lumen-web',
      sub: 'built on the laptop',
      detail: 'The VM never builds and needs no source code and no image registry: the images arrive over SSH (docker save | gzip | ssh | docker load).',
    }),

    box('gemini', 1540, 140, {
      kind: 'external',
      title: 'Google Gemini',
      sub: 'through LiteLLM',
      detail: 'The only call that leaves the VM while an article is made: HTTPS to the model provider, with the key from .env.',
    }),
  ],
  edges: [
    edge('browser', 'dns', { from: 't', to: 'b', label: 'which IP?', dashed: true }),
    edge('browser', 'firewall', { label: 'HTTPS', animated: true }),
    edge('firewall', 'caddy'),
    edge('caddy', 'web', { label: 'after login' }),
    edge('web', 'api', { label: '/api' }),
    edge('caddy', 'letsencrypt', { from: 't', to: 'b', label: 'certificate', dashed: true }),
    edge('caddy', 'caddydata', { from: 'b', to: 't' }),
    edge('api', 'lumendata', { from: 'b', to: 't' }),
    edge('api', 'gemini', { label: 'HTTPS', animated: true }),
    edge('laptop', 'images', { label: 'deploy: images over SSH', animated: true }),
  ],
}
