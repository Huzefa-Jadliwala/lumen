# GenAI pipeline

Code: [`backend/lumen/pipeline/`](../backend/lumen/pipeline). All prompts: [`prompts.py`](../backend/lumen/pipeline/prompts.py).

## Flow

```
POST /api/contexts  (once per PDF pair; every later article reuses the saved context)
  PDF ──pypdf──> text per page
        └─ same file read before (SHA-256, same role)? reuse its saved text + facts, skip the steps below
           (both PDFs known as this pair: return the saved pair, no model call)
        └─ page without a text layer (scan) ──image──LLM OCR──> text  (fails? page reported as unreadable)
      ──> short document: 1 chunk │ long document: page-aligned chunks with 1 page overlap
      ──LLM per chunk (in parallel)──> facts (id, statement, exact quote, page)
         └─ code: drop every fact whose quote is not really in that text
      ──> merge chunks: drop duplicates (same statement, same or partial quote), number again S1.. / R1..
      ──> keep the original PDF + page-1 thumbnail (file store)
      ──LLM──> 4 article ideas, each citing fact ids; code keeps only ideas whose ids exist (≥ 1 S and ≥ 1 R)

POST /api/articles
  more than SELECT_FACTS_ABOVE (40) facts? ──LLM──> pick ~25 facts for the angle; code checks the ids
      (fails or too thin: all facts)
  fact sheets + prompt ──LLM writer──> draft article + the fact ids each sentence uses
      ├─ code: template rules (word counts, exactly 3 paragraphs)
      ├─ LLM checker: each sentence supported / unsupported / no factual claim
      ├─ code: hard rules on the verdicts (coverage, numbers, agreement, citations) + 1 recheck if disputed
      │   └─ code: "supported" must cite fact ids that exist
      └─ any problem? ──> targeted repair (only the broken parts), max MAX_REPAIR_ROUNDS
  ──> article JSON + quality report ("passed" or "needs editor review") + token usage
```

| Step name (in the logs) | LLM calls | What |
|---|---|---|
| `ocr_sender`, `ocr_receiver` | 1 per scanned page | Transcribe a page image (only pages without a text layer) |
| `facts_sender`, `facts_receiver` | 1 each | Extract up to 40 facts with an exact quote and page (short document) |
| `facts_sender_chunk1`, `…_chunk2` … | 1 per chunk | Same, per chunk of a long document; then merged |
| `ideas` | 1 per upload, 1 per "More ideas" | Suggest article angles grounded in fact ids |
| `select_facts` | 0–1 | Only above `SELECT_FACTS_ABOVE` facts: pick the facts for the angle |
| `write` | 1 | First draft in the template, plus citations per sentence |
| `fact_check` | 1 per round | Independent judge, sentence by sentence |
| `fact_recheck` | 0–1 per round | Only when code disputes verdicts: the disputed sentences, rated again as claims |
| `repair_1`, `repair_2` | 0–2 | Fix only the listed problems |

A typical article costs 4–6 calls and about 9,000–13,000 tokens with Gemini Flash-Lite.

## The template

From the agency's brief, enforced by the `Article` schema and checked in code (`quality.check_template`):

| Field | Rule |
|---|---|
| `headline` | max 10 words |
| `lead` | 30–50 words |
| `body` | exactly 3 paragraphs, 180–250 words together |
| `call_to_action` | max 15 words |

## Reading long and scanned PDFs

**Chunking, without search.** We want *all* facts of a document, not the few most relevant passages, so classic
RAG (embed, search, retrieve) is the wrong tool for extraction. But one call cannot return hundreds of facts (the
answer has a length limit, and the prompt asks for at most 40), and long inputs make models skip the middle. So:

- A document whose estimated size (about 4 characters per token) is at most `CHUNK_MAX_TOKENS` (6,000) is read
  in one call, as before. The demo PDFs are 1–2 pages: one call each.
- A longer one is split on **page boundaries** (facts keep their exact page), with `CHUNK_OVERLAP_PAGES` (1)
  shared page between neighbours, so a fact over a page break is seen whole. A single huge page is its own chunk.
- Chunks are read in parallel (`LLM_CONCURRENCY`, 3), each quote is checked against its own chunk text.
- **Merge** (`pipeline/merge.py`): two facts are duplicates when, ignoring case, spacing and punctuation, their
  statements are the same, their quotes are the same, or one quote is part of the other (as whole words, at least
  4 words). The last rule is for the overlap page: two calls read the same sentence, and one may quote all of it
  and the other only part. Of the duplicates, the one with the longest quote stays. "140 experts" is never
  merged with "14 experts" or "1140 experts". Facts that say the same thing in different words stay (see design
  choices). Ids are numbered again, so the writer and checker work unchanged. The company name is the one most
  chunks agree on.

**OCR for scanned pages.** A normal PDF stores its characters (a text layer). A scan is only a picture of each
page, so pypdf finds nothing. Per page:

- Fewer than `OCR_MIN_CHARS` (20) characters → the page is rendered as a PNG (pypdfium2, 144 dpi) and the model
  transcribes it (`OCR_PROMPT`). Mixed PDFs work: only the scanned pages go to OCR.
- **Why text first, not "facts straight from the image":** the quote check needs text to compare against. With OCR
  text, a fact from a scanned page is still checked in code.
- Guard rails: at most `MAX_OCR_PAGES` (20) scanned pages per PDF, checked before any model call. OCR calls use a
  short timeout (`OCR_TIMEOUT_SECONDS`, 45 s) and `OCR_MAX_RETRIES` (1).
- A page the model cannot read is **reported, not hidden**: `unreadable_pages` in the response, and a warning in
  the UI ("page 1 could not be read; facts from that page are missing"). The rest of the document still works.
- POC: the same Gemini model and key. Production: a dedicated OCR service (Google Document AI, AWS Textract,
  Azure Document Intelligence), stronger on tables and forms.

## Article ideas

After the facts are extracted, one call (`IDEAS_SYSTEM` in `prompts.py`) suggests `IDEAS_PER_REQUEST` (4) angles
that connect a receiver need with a sender strength, each with the fact ids behind it. Code (`pipeline/ideas.py`)
keeps an idea only if all its fact ids exist and it cites at least one S and one R fact, and drops repeats of earlier
titles. "More ideas" asks again, with the earlier titles listed as "do not repeat".

Why: an editor no longer starts from a blank line, and an angle the PDFs do not support is the main reason articles
drift from the brief (see "Known weaknesses"). Each idea's "why" names the concrete receiver need and sender strength that meet (not a generic "Connecting X with Y"). Ideas are a convenience: if the call fails, the upload is still saved.

## Design choices (and why)

- **The same PDF always gives the same facts.** Fact extraction is not deterministic: two runs on the same page
  pick a somewhat different set of true facts (seen: 9 and 13 facts from the DHL sample). So a file is read once:
  its SHA-256 is stored, and the same file uploaded again in the same role reuses the saved text and facts
  (`services/contexts.py`, `_read_or_reuse`). Measured on the samples: first upload 10 s, 3 calls, 4,680 tokens;
  the same upload again 1 s, 0 calls, the same 16 + 10 facts. Only byte-identical files match; an edited PDF is
  read again.

- **Long fact lists: select first, then write.** The writer, checker, recheck and repairs all read the fact list,
  so with hundreds of facts every call gets big and the writer and checker lose focus. Above
  `SELECT_FACTS_ABOVE` (40) facts, one call first picks about `SELECTED_FACTS_TARGET` (25) for the angle
  (`pipeline/selection.py`). Code keeps only existing ids and needs at least `SELECTED_FACTS_MIN_PER_COMPANY` (8)
  per company; otherwise, or when the call fails, the writer gets every fact (never worse than without it). Ids are
  not renumbered, so citations still point to the reviewed facts. The report says "the writer saw 25 of 312
  facts". It is one extra call, but each later call reads 25 facts instead of hundreds, so a long list costs fewer
  tokens overall (an estimate, not measured: 300 facts × 5 calls ≈ 30,000 fact tokens, with selection ≈ 8,500).
  Below the limit selecting would cost a call and save almost nothing. Why a call and not embeddings: no new
  infrastructure for a POC. At scale, embeddings replace it: one vector per fact at upload, then a cheap
  similarity search per article. For selecting, a near miss only adds a fact, so embeddings are safe here (unlike
  for merging, below). Not tested yet with a real long PDF pair.

- **No vector DB yet.** Extraction reads everything (chunked when long), so it needs no search. Embeddings become
  useful when a document yields hundreds of facts: to give the writer only the facts that fit the angle, and to
  merge facts that say the same thing in different words. Not for merging yet: embeddings place "Acme has 140
  experts" and "Acme has 14 experts" almost on top of each other, so a similarity merge could delete a correct
  fact. That needs a "numbers must match" guard and a threshold chosen on an eval set; a leftover duplicate is
  harmless, a wrong merge is not.
- **Facts first, then writing.** The writer never sees raw PDF text, only numbered facts with a verified quote.
  That makes "no unsupported facts" checkable: every sentence → fact ids → quote → page.
- **Quote check in code.** A fact is kept only if its quote appears in the PDF text (after normalising
  ligatures, quotes, dashes, line-break hyphens and whitespace). This removes facts the model "remembered"
  from training data.
- **Count in code, not in the model.** Models are bad at counting words. Python counts; the model only gets a
  targeted "fix only this" request.
- **Length the model can hit.** The template numbers live in one place (`TEMPLATE` in `pipeline/quality.py`); the
  rule check and the prompts both read it. The writer is asked for 3 paragraphs of 65–80 words *each* (a size a
  model can aim for) instead of only "180–250 in total". If the length is still wrong, the repair prompt gets
  numbers measured in code: the per-paragraph counts, how many words to add or cut to reach about 215, and the
  fact ids the draft has not used yet, so it grows with real content instead of filler the checker would reject.
- **Independent checker.** A separate call with a strict fact-checker role judges every sentence. "General
  wording" is only an invitation, a question or a transition; benefits and impact ("significantly streamline")
  are claims. The prompt has short examples of each.
- **Hard rules in code on the verdicts** (`pipeline/claims.py`), because the model's judgement varies from run to
  run (the same sentence was rated "supported" once and "unsupported" the next time):
  1. *Coverage:* code splits the article into sentences; every sentence needs a verdict.
  2. *Numbers:* a sentence with a standalone number (584,000 · 12 weeks; not the 6 in "ML6") is never general wording.
  3. *Agreement:* if the writer cited facts for a sentence, the checker may not call it general wording.
  4. *Citations:* "supported" needs at least one fact id, and every id must exist.

  Sentences that break rules 1-3 go to **one focused recheck call** (only when there are any). Whatever is still
  wrong is decided in code: not rated or a number without a fact counts as unsupported, never as fine.
- **Honest result.** If problems remain after the repair rounds, the article is returned with
  `passed: false` and the exact problems, so the editor sees them. Nothing is hidden.
- **Structured Outputs** (JSON schema) so every answer parses into the Pydantic models.
- **Prompt injection.** PDF text is wrapped in `<document>` tags and marked as data. The writer only sees
  extracted facts, never raw PDF text, which limits what an injected instruction can reach.
- **Provider-neutral.** The pipeline uses the `LLM` interface (`structured(...)`, `read_image(...)`). LiteLLM
  implements it (100+ providers, the provider is the `LLM_MODEL` prefix); tests use a fake one. Changing provider is a `.env` change (see [configuration](configuration.md#providers)).

## Assumptions

- PDFs are in English, one sender and one receiver per context. Text PDFs are read directly; scanned pages go
  through OCR (see above). One PDF pair can be reused for any number of articles.
- The prompt is a short angle written by an agency editor.
- "No unsupported facts" means every factual detail can be traced to a fact (with a quote) from one of the two
  PDFs. General phrasing and invitations are allowed.
- A human editor reviews every article before it is sent.
- **The headline is checked as strictly as every other sentence** (decided 2026-11-27). A headline that promises
  something the PDFs do not support (e.g. "Responsible AI for DHL Group operations" when the PDFs never mention
  responsible AI) makes the article "needs review". That is how a weak angle shows up honestly.

## Known weaknesses (seen in test runs)

- The writer sometimes ignores the editor's angle when the PDFs have few matching facts. It should say so
  in the report instead.
- ~~The body can end a little under 180 words~~ Fixed on 2026-11-27 (see "Length the model can hit"). Before: one
  test article ended at 171 words, "needs review". After: 3 of 3 live articles with `gemini-3.5-flash-lite` passed
  (body 194, 189, 199 words); two needed one repair round for length. Three runs are a smoke test, not an eval.
- ~~The checker can be lenient with general claims~~ Tightened on 2026-11-27 (see "Hard rules in code"). Re-rating
  a saved article that had passed: the old checker called 7 of 16 sentences general wording, the new one 2; 4
  benefit claims (e.g. "Integrating advanced machine learning systems can significantly streamline complex
  operational workflows") are now unsupported, so that article would go to repair instead of passing. Live, 3
  angles: 2 passed, 1 needs review (its headline "Responsible AI for DHL Group operations": the PDFs do not talk
  about responsible AI). Cost: 3 to 9 AI calls per article instead of 4 to 6, because of rechecks and repairs.
  Three runs are a smoke test, not an eval.
- Some filler phrases slip in.
- **OCR with `gemini-3.5-flash-lite` is unreliable on dense pages.** Test on 2026-11-26 with an image-only copy
  of the DHL sample: page 2 (468 characters) was transcribed almost exactly in 2.5 s; page 1 (2,229 characters)
  timed out every time. Cut in half, the top half worked in 2.4 s and the bottom half still timed out. The cause
  is not visible from outside. The page is now reported as unreadable after about 90 s instead of blocking for
  minutes.

Planned fixes: an angle-coverage check in the report and a tighter writer prompt (no filler, use receiver facts). Each change should be measured on an
eval set, not judged on single runs.

## Evaluation (next step)

~20 real sender/receiver pairs, rated by editors, and tracked automatically:
rule pass rate, unsupported-claim rate, rounds needed, angle coverage, tokens, cost and time per article.
Use it to compare models and prompts before changing them.
