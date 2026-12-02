# API reference

Base path: `/api`. Interactive docs (Swagger): `/api/docs`, ReDoc: `/api/redoc`, schema: `/api/openapi.json`.
All errors have the shape `{"detail": "..."}` (422 validation errors from FastAPI have a list in `detail`).

## Contexts

### `POST /api/contexts`

Reads both PDFs, extracts a fact sheet per company, keeps the original files (with page-1 thumbnails) and suggests
the first article ideas. The result is saved: any number of articles can be written from it later
(`POST /api/articles` with its `context_id`), without uploading again. If only the ideas call fails, the upload still
succeeds with no ideas.

**A file read before is not read again.** Each PDF's SHA-256 is stored; the same file uploaded again in the same role
reuses its saved text and facts (no model call, the same facts every time). If both PDFs were read before as this
pair, the saved context is returned as it is: same `context_id`, `usage.calls` = 0.

Request: `multipart/form-data` with `sender_pdf` and `receiver_pdf` (max 15 MB, max 60 pages). Scanned pages are
read by OCR (max 20 per PDF). Long documents are read in chunks.

```bash
curl -F sender_pdf=@samples/sender-ml6.pdf -F receiver_pdf=@samples/receiver-dhl.pdf localhost:8000/api/contexts
```

Response `201`:

```json
{
  "context_id": "ctx_e35717e30b70",
  "created_at": "2026-11-26T21:46:21Z",
  "sender":   {"document_id": "doc_3c1f…", "has_file": true, "company": "ML6", "filename": "sender-ml6.pdf", "pages": 1, "facts": 17,
               "chunks": 1, "ocr_pages": 0, "ocr_page_numbers": [], "unreadable_pages": []},
  "receiver": {"document_id": "doc_9ab0…", "has_file": true, "company": "DHL Group", "filename": "receiver-dhl.pdf", "pages": 2, "facts": 11,
               "chunks": 1, "ocr_pages": 0, "ocr_page_numbers": [], "unreadable_pages": []},
  "articles": 0,
  "usage": {"calls": 2, "input_tokens": 1492, "output_tokens": 2102, "total_tokens": 3594}
}
```

- `chunks`: how many pieces the text was read in (1 = one call).
- `ocr_pages`: pages without a text layer that were transcribed from their image; `ocr_page_numbers` says which
  (step 2 marks facts from those pages "read by OCR").
- `unreadable_pages`: pages where no text could be read, not even by OCR (blank, or the model failed). Facts from
  them are missing; the UI shows a warning.

Errors (`422`, before any model call): not a PDF, too many pages, a scan while `OCR_ENABLED=false`, or more
scanned pages than `MAX_OCR_PAGES`.

### `GET /api/contexts`

Saved PDF pairs, newest first, without `usage`: `[{context_id, created_at, sender, receiver, articles}]`.
`articles` is how many articles were written from the pair. The UI lists these under **Saved PDFs**.

### `GET /api/contexts/{context_id}`

Everything steps 2 and 3 show: the summary fields of `GET /api/contexts` plus

```json
{
  "sender_facts":   {"company_name": "ML6", "facts": [{"id": "S1", "statement": "...", "quote": "...", "page": 1}]},
  "receiver_facts": {"company_name": "DHL Group", "facts": [...]},
  "ideas": [{"id": "idea_…", "title": "Scaling production-ready AI systems across the world's leading logistics network",
             "why": "...", "fact_ids": ["S11", "R8"]}]
}
```

`ideas` are article angles suggested right after the upload (`IDEAS_PER_REQUEST`, default 4). Code keeps only ideas
whose `fact_ids` all exist and include at least one sender (S) and one receiver (R) fact.

### `POST /api/contexts/{context_id}/ideas`

"More ideas": one model call, new ideas are appended (repeats of earlier titles are dropped).
Response: `{ideas: [all ideas of the context], usage}`.

## Documents

Each document in a context summary has a `document_id` and `has_file`. Uploads since 2026-11-27 keep the original
PDF and a page-1 thumbnail in the file store; older ones have `has_file: false` (both endpoints answer 404).

### `GET /api/documents/{document_id}/file`

The original PDF (`application/pdf`, shown inline in the browser).

### `GET /api/documents/{document_id}/thumbnail`

Page 1 as a PNG (about 400 px wide), for the preview card.

## Samples

### `GET /api/samples/{role}`

`role` is `sender` or `receiver`. Returns the sample PDF (`application/pdf`, filename in `Content-Disposition`) for
"Try with sample PDFs" on the start screen. Paths come from `SAMPLE_SENDER_PDF` / `SAMPLE_RECEIVER_PDF`
(default: `samples/` in the project). 404 if the file is missing, 422 for another role. No model call.

## Articles

### `POST /api/articles`

```json
{"context_id": "ctx_e35717e30b70", "prompt": "how ML6 document AI can cut customs delays for DHL"}
```

`prompt`: 3–500 characters. Response `201` (`ArticleResponse`):

```json
{
  "article_id": "art_…", "context_id": "ctx_…", "created_at": "2026-11-22T…Z",
  "sender_company": "ML6", "receiver_company": "DHL Group", "prompt": "…",
  "article": {"headline": "…", "lead": "…", "body": ["…", "…", "…"], "call_to_action": "…"},
  "sources": [{"field": "lead", "sentence": "…", "fact_ids": ["R2", "S4"]}],
  "report": {
    "template_rules": [{"rule": "lead: 30 to 50 words", "ok": true, "detail": "41 words"}],
    "fact_checks": [{"field": "lead", "sentence": "…", "verdict": "supported", "evidence_fact_ids": ["R2"], "reason": "…"}],
    "rounds": 2,
    "passed": true,
    "fact_selection": null
  },
  "usage": {"calls": 4, "input_tokens": 4447, "output_tokens": 4803, "total_tokens": 9250}
}
```

`article` is exactly the agency's template. `passed: false` means "needs editor review"; the report says why.
`fact_selection` is `null` when the writer saw every fact; for a long fact list it is
`{"fact_ids": ["S2", "R7", …], "total": 312}`: the facts the writer and checker were given (see
[pipeline](pipeline.md#design-choices-and-why)).

### `GET /api/articles`

History, newest first: `[{article_id, context_id, created_at, headline, prompt, sender_company, receiver_company, passed}]`.

### `GET /api/articles/{article_id}`

One `ArticleResponse`.

### `GET /api/articles/{article_id}.pdf`

The article as a PDF (`application/pdf`, shown inline) in two parts:
- **Page 1, for the client:** the sender's brand band ("Newsletter for <receiver>", date) and the article. Nothing
  internal, so it can be sent as is.
- **Page 2 on, for the editor:** a "FACT CHECK" band, the verdict ("Fact-checked: 10 of 10 factual sentences backed
  by the source PDFs · 5 of 5 template rules met") and **Sources**: every factual sentence with the facts, exact
  quotes, file and page behind it. If the PDF pair was deleted, Sources lists fact ids only.

An article that did not pass gets a diagonal "DRAFT - NEEDS EDITOR REVIEW" watermark on every page, page 1
included. No model call.

## Meta

`GET /api/health` → `{"status": "ok"}` (used by Docker health checks).

## Status codes

| Code | When |
|---|---|
| 201 | Context or article created |
| 404 | Unknown `context_id`, `article_id` or `document_id`, or no stored file |
| 413 | PDF too large |
| 422 | Not a PDF / no text / too many pages, or invalid JSON fields |
| 502 | The model provider returned an error (bad key, overload, rate limit) |
| 503 | No `LLM_API_KEY` configured |
