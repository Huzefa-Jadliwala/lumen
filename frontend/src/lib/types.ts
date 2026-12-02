// API types. They mirror backend/lumen/schemas/ on the backend.

export type Article = {
  headline: string
  lead: string
  body: string[]
  call_to_action: string
}

export type SentenceSource = { field: string; sentence: string; fact_ids: string[] }

export type Verdict = 'supported' | 'unsupported' | 'no_factual_claim'

export type ClaimCheck = {
  field: string
  sentence: string
  verdict: Verdict
  evidence_fact_ids: string[]
  reason: string
}

export type RuleCheck = { rule: string; ok: boolean; detail: string }

/** The facts the writer and checker were given, when a long list was narrowed to the angle first. */
export type FactSelection = {
  fact_ids: string[]
  total: number
}

export type QualityReport = {
  template_rules: RuleCheck[]
  fact_checks: ClaimCheck[]
  rounds: number
  passed: boolean
  /** null: the writer saw every fact. */
  fact_selection: FactSelection | null
}

/** Tokens and model calls of one request (one PDF pair, one article). */
export type TokenTotals = {
  calls: number
  input_tokens: number
  output_tokens: number
  total_tokens: number
}

export type ArticleResponse = {
  article_id: string
  context_id: string
  created_at: string
  sender_company: string
  receiver_company: string
  prompt: string
  article: Article
  sources: SentenceSource[]
  report: QualityReport
  usage: TokenTotals
}

export type ArticleSummary = {
  article_id: string
  context_id: string
  created_at: string
  headline: string
  prompt: string
  sender_company: string
  receiver_company: string
  passed: boolean
}

export type DocumentSummary = {
  document_id: string
  /** The original PDF is stored: its file and thumbnail can be fetched. */
  has_file: boolean
  company: string
  filename: string
  pages: number
  facts: number
  /** Pieces the text was split into for fact extraction (1 = read in one go). */
  chunks: number
  /** Pages without a text layer, read by OCR. */
  ocr_pages: number
  /** Which pages were read by OCR; facts from them deserve a second look. */
  ocr_page_numbers: number[]
  /** Pages where no text could be read, not even by OCR; their facts are missing. */
  unreadable_pages: number[]
}
/** A saved sender + receiver pair. New articles can be written from it without uploading again. */
export type ContextSummary = {
  context_id: string
  created_at: string
  sender: DocumentSummary
  receiver: DocumentSummary
  articles: number
}
export type ContextResponse = ContextSummary & { usage: TokenTotals }

export type Fact = { id: string; statement: string; quote: string; page: number }
export type FactSheet = { company_name: string; facts: Fact[] }
/** An article angle the PDFs support; fact_ids are the facts behind it (checked to exist). */
export type ArticleIdea = { id: string; title: string; why: string; fact_ids: string[] }
/** Everything steps 2 and 3 (PairPage) show for one saved PDF pair. */
export type ContextDetail = ContextSummary & { sender_facts: FactSheet; receiver_facts: FactSheet; ideas: ArticleIdea[] }
export type IdeasResponse = { ideas: ArticleIdea[]; usage: TokenTotals }
