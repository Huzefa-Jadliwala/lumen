import { Handle, Position, type Node, type NodeProps } from '@xyflow/react'
import { KeyRound } from 'lucide-react'
import { Fragment } from 'react'
import { cn } from '../../../lib/cn'
import { KIND_STYLE } from './kinds'
import type { BoxData, DecisionData, TableData, ZoneData } from './types'

const SIDES = [
  { id: 't', position: Position.Top },
  { id: 'b', position: Position.Bottom },
  { id: 'l', position: Position.Left },
  { id: 'r', position: Position.Right },
] as const

/** A source and a target handle on every side, so arrows can leave or enter anywhere. Invisible: lines are not editable. */
function SideHandles() {
  return (
    <>
      {SIDES.map(({ id, position }) => (
        <Fragment key={id}>
          <Handle id={`${id}-s`} type="source" position={position} isConnectable={false} className="!opacity-0" />
          <Handle id={`${id}-t`} type="target" position={position} isConnectable={false} className="!opacity-0" />
        </Fragment>
      ))}
    </>
  )
}

export function BoxNode({ data, selected }: NodeProps<Node<BoxData>>) {
  return (
    <div
      style={{ width: data.width ?? 210 }}
      className={cn('rounded-lg border-2 px-3 py-2 shadow-sm transition', KIND_STYLE[data.kind].box, selected && 'ring-2 ring-brand ring-offset-2 ring-offset-bg')}
    >
      <SideHandles />
      <div className="text-[13px] leading-tight font-semibold">{data.title}</div>
      {data.sub && <div className="mt-1 font-mono text-[10px] leading-snug text-muted">{data.sub}</div>}
    </div>
  )
}

/** A database table: name, then one row per column (key icon = primary key, FK = foreign key). */
export function TableNode({ data, selected }: NodeProps<Node<TableData>>) {
  return (
    <div className={cn('w-[270px] overflow-hidden rounded-lg border-2 border-ok bg-panel shadow-sm', selected && 'ring-2 ring-brand ring-offset-2 ring-offset-bg')}>
      <div className="bg-ok/15 px-3 py-2 font-mono text-[13px] font-bold">{data.title}</div>
      {data.columns.map((c) => (
        <div key={c.name} className="relative flex items-center gap-2 border-t border-line px-3 py-1 font-mono text-[11px]">
          {(['l', 'r'] as const).map((side) => (
            <Fragment key={side}>
              <Handle id={`${c.name}-${side}-s`} type="source" position={side === 'l' ? Position.Left : Position.Right} isConnectable={false} className="!opacity-0" />
              <Handle id={`${c.name}-${side}-t`} type="target" position={side === 'l' ? Position.Left : Position.Right} isConnectable={false} className="!opacity-0" />
            </Fragment>
          ))}
          <span className="w-4 shrink-0 text-warn">{c.pk && <KeyRound size={11} />}</span>
          <span className={cn('flex-1', c.pk && 'font-bold')}>{c.name}</span>
          {c.fk && <span className="rounded bg-brand-soft px-1 text-[9px] font-bold text-brand">FK</span>}
          <span className="text-muted">{c.type}</span>
        </div>
      ))}
    </div>
  )
}

/** A yes/no question in a flow (diamond). */
export function DecisionNode({ data, selected }: NodeProps<Node<DecisionData>>) {
  return (
    <div className="relative grid h-[120px] w-[120px] place-items-center">
      <SideHandles />
      <div className={cn('absolute inset-[14px] rotate-45 rounded-md border-2 border-warn bg-panel', selected && 'ring-2 ring-brand')} />
      <div className="relative px-5 text-center text-[11px] leading-tight font-semibold">{data.title}</div>
    </div>
  )
}

/** A labelled background area grouping boxes. */
export function ZoneNode({ data }: NodeProps<Node<ZoneData>>) {
  return (
    <div className="h-full w-full rounded-xl border-2 border-dashed border-line bg-hover/40">
      <div className="px-3 py-1.5 font-mono text-[11px] font-bold tracking-wider text-muted uppercase">{data.title}</div>
    </div>
  )
}

