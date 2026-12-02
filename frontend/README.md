# Lumen frontend

React 19 + TypeScript + Vite + Tailwind CSS 4, with ML6 branding (orange accent, Space Grotesk / Space Mono).
It talks to the backend only through `/api`, which Vite (dev) or nginx (Docker) forwards to FastAPI.

## Run

```bash
npm install
npm run dev        # http://localhost:5173, backend must run on :8000 (or set LUMEN_API_URL)
npm run build      # type-check + production build into dist/
npm run lint       # oxlint
```

## Layout

```
src/
  main.tsx                 providers: Theme > Library > App
  App.tsx                  React Router: every screen and its URL, inside one layout (sidebar, breadcrumb, drawer)
  index.css                design tokens (light + dark) mapped into Tailwind
  lib/
    api.ts                 typed API client, one function per endpoint, ApiError(status), errorMessage()
    types.ts               API types (mirror backend/lumen/schemas)
    paths.ts               every URL: PATTERNS for React Router (App.tsx) and builders for links: /agents/lumen,
                           …/pdfs/:id/facts|ideas, /articles/:id, /architecture
    format.ts, cn.ts       formatting helpers (plural, bytes, time), class names
    stagger.ts             staggerStyle(i): cards that appear one after the other
    pdfjs.ts               loads pdf.js on first use (upload preview, PDF viewer)
  providers/ + hooks/      shared state through React context
    Theme                  light / dark / system, saved in localStorage
    Library                everything saved: article history, saved PDF pairs; refresh()
  components/
    ui/                    Button (+ buttonStyles for links), Card, Badge, Alert, Modal, TextField, SegmentedControl,
                           CardGrid + CardButton, ShowAllSection (first 3 + "Show all" dialog), useDismiss
                           (close on Escape / outside click)
    layout/                AppLayout, Sidebar (Agents), RightDrawer (agent history), SettingsMenu, NavGroup, PageHeader
    brand/                 ML6 logo (SVG)
    pdf/                   PDF viewer used by step 2 and step 4: PdfView (pdf.js, page under page, fitted to the
                           width), PdfPage (canvas + highlight), findQuote (quote → boxes on the page, same
                           normalising as the backend's quote check)
  features/                one folder per feature: its page(s) and the parts only it uses
    lumen/                 the Lumen agent: one folder per step, each with one …Page.tsx as its entry point
      upload/              step 1  /agents/lumen. UploadPage = always a fresh upload, recent pairs as cards below.
                           Sender → receiver boxes: checks in the browser (PDF bytes, 15 MB), page-1 preview with
                           pdf.js (loaded on first use), swap, drop one or two files anywhere, sample PDFs
      pair/                steps 2 and 3 on one saved PDF pair. PairPage is one component for both, so the typed
                           angle survives switching:
                           FactsStep  /agents/lumen/pdfs/{id}/facts: PDF left, facts with ⓘ proof right
                           IdeasStep  /agents/lumen/pdfs/{id}/ideas: 4 ideas at a time (fact chips: hover = fact
                                      + quote, click = step 2 with the quote highlighted), angle + Generate
      article/             step 4  /articles/{id}, the evidence view: the article with every checked sentence
                           marked (backed / needs review / general wording); click one → its facts, quotes and the
                           source PDF with the quote highlighted. sentences.ts places the checker's sentences in
                           the text; QualityCard = verdict, sentences backed, template rules, facts seen, tokens
      history/             HistoryList: the agent's articles in the right-hand drawer
      shared/              used by several steps: StepStrip + steps.ts (the 4 steps; reachable ones are links),
                           StepHeader (title, steps, actions), roles.ts + FactIdBadge (sender orange, receiver
                           blue, S3 / R5), factIndex.ts (every fact of a pair by id)
    architecture/          zoomable diagrams (React Flow): architecture, data model, read flow, write flow,
                           live deployment (VM), production plan (proposal)
      canvas/              node types (box, table, decision diamond, zone), builders, the canvas with legend
      diagrams/            one file per diagram: boxes + arrows with positions
```

**Rules of thumb**
- `components/ui` has no app knowledge; `features/*` compose them into screens.
- A feature imports from `components/`, `lib/`, `hooks/` and its own folders, never from another feature. A file
  used by several steps of Lumen goes to `features/lumen/shared/`.
- One PDF pair is a "context" in the API (`ContextSummary`, `/api/contexts`) and a "pair" in the UI and its code.
- Only `lib/api.ts` calls `fetch` (pdf.js loads a PDF itself, from the URL `api.documents.fileUrl` gives). Types in `lib/types.ts` match the backend's Pydantic schemas.
- Colors come from tokens (`bg-panel`, `text-muted`, `bg-brand` ...), never hard-coded, so dark mode works everywhere.
