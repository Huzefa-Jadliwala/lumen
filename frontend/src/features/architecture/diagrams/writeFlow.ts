import { box, decision, edge, type Diagram } from '../canvas/types'

// POST /api/articles: from a saved PDF pair + an angle to a checked article. Runs as often as needed.
const X = 300
const D = X + 45

export const writeFlowDiagram: Diagram = {
  id: 'write',
  label: 'Flow: write article',
  nodes: [
    box('pick', X, 170, {
      kind: 'ui',
      title: 'Step 3: idea or own angle',
      sub: 'POST /api/articles · no new PDF reading',
      files: ['features/lumen/pair/', 'services/articles.py'],
    }),
    box('select', X + 330, 170, {
      kind: 'ai',
      title: 'Pick facts for the angle',
      sub: 'only above 40 facts · 1 call',
      detail:
        'A long PDF pair can give hundreds of facts. One call picks about 25 that fit the angle (at least 8 per company); code checks the ids. The writer, checker and repairs then read only those. Fails or too thin? The writer gets every fact. At scale: embeddings instead of this call.',
      files: ['pipeline/selection.py', 'pipeline/prompts.py'],
    }),
    box('writer', X, 290, {
      kind: 'ai',
      title: 'Writer · Gemini',
      sub: 'sees only the numbered facts',
      detail: 'Returns the article in the template plus, per sentence, the fact ids it uses. Never sees the raw PDF.',
      files: ['pipeline/writer.py', 'pipeline/prompts.py'],
    }),
    box('rules', X, 400, {
      kind: 'code',
      title: 'Template rules',
      sub: 'Python counts the words',
      detail: 'Headline ≤ 10 words · lead 30–50 · body exactly 3 paragraphs, 180–250 · call to action ≤ 15.',
      files: ['pipeline/quality.py'],
    }),
    box('checker', X, 510, {
      kind: 'ai',
      title: 'Fact checker · Gemini',
      sub: 'rates every sentence',
      detail: 'supported · unsupported · no factual claim. A separate, strict call.',
      files: ['pipeline/writer.py'],
    }),
    box('cite', X, 620, {
      kind: 'code',
      title: 'Hard rules in code',
      sub: 'every sentence rated · numbers · agreement · ids',
      detail:
        'Every sentence needs a verdict; a sentence with a number is never general wording; writer and checker must agree; "supported" needs existing fact ids. Disputed sentences get one focused recheck call; what is still wrong counts as unsupported.',
      files: ['pipeline/claims.py'],
    }),
    decision('problems', D, 720, 'Problems left?'),
    decision('rounds', X + 375, 720, 'Repair rounds left? (max 2)'),
    box('repair', X + 330, 400, {
      kind: 'ai',
      title: 'Repair · Gemini',
      sub: 'only the broken parts',
      files: ['pipeline/writer.py'],
    }),
    box('passed', X - 130, 910, { kind: 'ok', title: 'Passed ✓', sub: 'all rules and facts OK' }),
    box('review', X + 330, 910, { kind: 'warn', title: 'Needs editor review', sub: 'with the exact remaining problems' }),
    box('save', X + 100, 1030, {
      kind: 'data',
      title: 'Save article',
      sub: 'sources · quality report · token count',
      detail: 'Stored whole as JSON. The article PDF (page 1 for the client, then the fact check) is rendered when it is downloaded.',
      files: ['db/repositories/articles.py', 'documents/renderer.py'],
    }),
  ],
  edges: [
    edge('pick', 'writer', { from: 'b', to: 't', label: '≤ 40 facts' }),
    edge('pick', 'select', { from: 'r', to: 'l', label: 'long list' }),
    edge('select', 'writer', { from: 'b', to: 'r', label: '~25 facts' }),
    edge('writer', 'rules', { from: 'b', to: 't' }),
    edge('rules', 'checker', { from: 'b', to: 't' }),
    edge('checker', 'cite', { from: 'b', to: 't' }),
    edge('cite', 'problems', { from: 'b', to: 't' }),
    edge('problems', 'passed', { from: 'b', to: 't', label: 'no' }),
    edge('problems', 'rounds', { from: 'r', to: 'l', label: 'yes' }),
    edge('rounds', 'repair', { from: 't', to: 'b', label: 'yes' }),
    edge('repair', 'rules', { from: 'l', to: 'r', label: 'check again', animated: true }),
    edge('rounds', 'review', { from: 'b', to: 't', label: 'no' }),
    edge('passed', 'save', { from: 'b', to: 'l' }),
    edge('review', 'save', { from: 'b', to: 'r' }),
  ],
}
