import { MarkerType, type Edge, type Node } from '@xyflow/react'

/** What a box is, which sets its colour: AI call, plain code, data store, UI, outside service, warning or success. */
export type Kind = 'ai' | 'code' | 'data' | 'ui' | 'external' | 'warn' | 'ok'

/** Shown in the side panel when a box is clicked. */
export type Detail = { detail?: string; files?: string[] }

export type BoxData = Detail & { title: string; sub?: string; kind: Kind; width?: number }
export type Column = { name: string; type: string; pk?: boolean; fk?: boolean }
export type TableData = Detail & { title: string; columns: Column[] }
export type DecisionData = Detail & { title: string }
export type ZoneData = { title: string }

export type Diagram = { id: string; label: string; nodes: Node[]; edges: Edge[] }

type Side = 't' | 'b' | 'l' | 'r'

// --- small builders, so each diagram file reads like a list of boxes and arrows -------------------

export const box = (id: string, x: number, y: number, data: BoxData): Node => ({ id, type: 'box', position: { x, y }, data })

export const table = (id: string, x: number, y: number, data: TableData): Node => ({ id, type: 'table', position: { x, y }, data })

export const decision = (id: string, x: number, y: number, title: string, detail?: string): Node => ({
  id,
  type: 'decision',
  position: { x, y },
  data: { title, detail },
})

/** A labelled area behind other boxes, e.g. "Backend". */
export const zone = (id: string, x: number, y: number, width: number, height: number, title: string): Node => ({
  id,
  type: 'zone',
  position: { x, y },
  width,
  height,
  data: { title },
  zIndex: -1,
  selectable: false,
  draggable: false,
})

type EdgeOptions = { from?: Side; to?: Side; label?: string; dashed?: boolean; animated?: boolean; fromHandle?: string; toHandle?: string }

/** An arrow from `source` to `target`; by default from the right side to the left side. */
export function edge(source: string, target: string, opts: EdgeOptions = {}): Edge {
  const { from = 'r', to = 'l', label, dashed = false, animated = false } = opts
  return {
    id: `${source}-${opts.fromHandle ?? from}-${target}-${opts.toHandle ?? to}`,
    source,
    target,
    sourceHandle: opts.fromHandle ?? `${from}-s`,
    targetHandle: opts.toHandle ?? `${to}-t`,
    type: 'smoothstep',
    label,
    animated,
    markerEnd: { type: MarkerType.ArrowClosed, width: 16, height: 16, color: 'var(--muted)' },
    style: { stroke: 'var(--muted)', strokeWidth: 1.5, ...(dashed ? { strokeDasharray: '5 4' } : {}) },
    labelStyle: { fill: 'var(--ink)', fontSize: 11, fontFamily: 'var(--font-mono)' },
    labelBgStyle: { fill: 'var(--panel)' },
    labelBgPadding: [4, 2],
  }
}
