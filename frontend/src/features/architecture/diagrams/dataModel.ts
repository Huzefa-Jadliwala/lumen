import { edge, table, type Diagram } from '../canvas/types'

// The tables exactly as in backend/lumen/db/models/ (key = primary key, FK = foreign key).
export const dataModelDiagram: Diagram = {
  id: 'data',
  label: 'Data model',
  nodes: [
    table('facts', 0, 60, {
      title: 'facts',
      detail: 'One fact sheet entry. It belongs to the document it was read from. The quote is checked against the PDF text before saving.',
      files: ['db/models/fact.py'],
      columns: [
        { name: 'document_id', type: 'str', pk: true, fk: true },
        { name: 'label', type: 'S1 / R1', pk: true },
        { name: 'position', type: 'int' },
        { name: 'statement', type: 'text' },
        { name: 'quote', type: 'text' },
        { name: 'page', type: 'int' },
      ],
    }),
    table('documents', 380, 0, {
      title: 'documents',
      detail: 'One uploaded PDF: its text per page and how it was read. The original file and a page-1 thumbnail are in the file store; file_key / thumbnail_key point to them. sha256 is the file’s fingerprint: the same file uploaded again in the same role reuses this row and its facts.',
      files: ['db/models/document.py'],
      columns: [
        { name: 'id', type: 'str', pk: true },
        { name: 'role', type: 'sender|receiver' },
        { name: 'filename', type: 'str' },
        { name: 'company_name', type: 'str' },
        { name: 'pages', type: 'JSON' },
        { name: 'page_count', type: 'int' },
        { name: 'chunks', type: 'int' },
        { name: 'ocr_pages', type: 'int' },
        { name: 'unreadable_pages', type: 'JSON' },
        { name: 'file_key', type: 'str?' },
        { name: 'thumbnail_key', type: 'str?' },
        { name: 'sha256', type: 'str? · index' },
        { name: 'created_at', type: 'UTC time' },
      ],
    }),
    table('contexts', 780, 60, {
      title: 'contexts',
      detail: 'One PDF pair: a sender document and a receiver document. Read once, then any number of articles are written from it. Two pairs can share a document (the same file uploaded again).',
      files: ['db/models/context.py'],
      columns: [
        { name: 'id', type: 'str', pk: true },
        { name: 'sender_document_id', type: 'str', fk: true },
        { name: 'receiver_document_id', type: 'str', fk: true },
        { name: 'created_at', type: 'UTC time' },
      ],
    }),
    table('articles', 1160, 60, {
      title: 'articles',
      detail: 'One article: the template JSON, the fact ids per sentence, the quality report and its token count, stored as one JSON column.',
      files: ['db/models/article.py'],
      columns: [
        { name: 'id', type: 'str', pk: true },
        { name: 'context_id', type: 'str', fk: true },
        { name: 'created_at', type: 'UTC time' },
        { name: 'data', type: 'JSON' },
      ],
    }),
    table('ideas', 1160, -230, {
      title: 'article_ideas',
      detail: 'Suggested article angles per context. Each cites the facts behind it; code keeps only ideas whose fact ids exist (at least one S and one R).',
      files: ['db/models/idea.py'],
      columns: [
        { name: 'id', type: 'str', pk: true },
        { name: 'context_id', type: 'str', fk: true },
        { name: 'position', type: 'int' },
        { name: 'title', type: 'str' },
        { name: 'why', type: 'text' },
        { name: 'fact_ids', type: 'JSON' },
        { name: 'created_at', type: 'UTC time' },
      ],
    }),
  ],
  edges: [
    edge('facts', 'documents', { fromHandle: 'document_id-r-s', toHandle: 'id-l-t', label: 'many → 1' }),
    edge('contexts', 'documents', { fromHandle: 'sender_document_id-l-s', toHandle: 'id-r-t', label: 'sender' }),
    edge('contexts', 'documents', { fromHandle: 'receiver_document_id-l-s', toHandle: 'id-r-t', label: 'receiver' }),
    edge('articles', 'contexts', { fromHandle: 'context_id-l-s', toHandle: 'id-r-t', label: 'many → 1' }),
    edge('ideas', 'contexts', { fromHandle: 'context_id-l-s', toHandle: 'id-r-t', label: 'many → 1' }),
  ],
}
