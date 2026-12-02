import { Background, Controls, MiniMap, Panel, ReactFlow, useNodesState, type Node } from '@xyflow/react'
import '@xyflow/react/dist/style.css'
import { useState } from 'react'
import { Badge } from '../../../components/ui/Badge'
import { useTheme } from '../../../hooks/useTheme'
import { KIND_STYLE } from './kinds'
import { nodeTypes } from './nodeTypes'
import type { BoxData, Detail, Diagram, Kind } from './types'

/** Room around the diagram; extra at the bottom so the legend row never covers a box. */
const FIT_PADDING = { padding: { top: '24px', right: '24px', bottom: '64px', left: '24px' } } as const

/** One zoomable, pannable diagram. Boxes can be dragged; clicking one shows its detail. */
export function DiagramCanvas({ diagram }: { diagram: Diagram }) {
  const { resolved } = useTheme()
  const [nodes, , onNodesChange] = useNodesState(diagram.nodes)
  const [selected, setSelected] = useState<Node | null>(null)
  const kinds = [...new Set(diagram.nodes.filter((n) => n.type === 'box').map((n) => (n.data as BoxData).kind))]

  return (
    <ReactFlow
      nodes={nodes}
      edges={diagram.edges}
      onNodesChange={onNodesChange}
      nodeTypes={nodeTypes}
      colorMode={resolved}
      fitView
      fitViewOptions={FIT_PADDING}
      minZoom={0.15}
      maxZoom={2.5}
      nodesConnectable={false}
      onNodeClick={(_, node) => setSelected(node.type === 'zone' ? null : node)}
      onPaneClick={() => setSelected(null)}
    >
      <Background gap={22} size={1.2} />
      <Controls showInteractive={false} />
      <MiniMap pannable zoomable nodeStrokeWidth={2} nodeColor={(n) => (n.type === 'box' ? KIND_STYLE[(n.data as BoxData).kind].swatch : 'var(--line)')} />

      {kinds.length > 0 && (
        // One row at the bottom: at the top-left it covered the diagrams' zone labels.
        <Panel position="bottom-center" className="rounded-lg border border-line bg-panel/90 px-3 py-1.5 backdrop-blur">
          <ul className="flex flex-wrap items-center gap-x-4 gap-y-1">
            {kinds.map((k: Kind) => (
              <li key={k} className="flex items-center gap-2 text-[11px]">
                <span className="h-2.5 w-2.5 rounded-sm" style={{ background: KIND_STYLE[k].swatch }} />
                {KIND_STYLE[k].label}
              </li>
            ))}
          </ul>
        </Panel>
      )}

      {selected && <DetailPanel node={selected} />}
    </ReactFlow>
  )
}

function DetailPanel({ node }: { node: Node }) {
  const data = node.data as Detail & { title: string; sub?: string }
  return (
    <Panel position="top-right" className="w-72 rounded-lg border border-line bg-panel p-3 shadow-lg">
      <h3 className="font-semibold">{data.title}</h3>
      {data.sub && <p className="mt-0.5 font-mono text-[11px] text-muted">{data.sub}</p>}
      {data.detail && <p className="mt-2 text-sm">{data.detail}</p>}
      {data.files && data.files.length > 0 && (
        <div className="mt-2 flex flex-wrap gap-1">
          {data.files.map((f) => (
            <Badge key={f} mono>
              {f}
            </Badge>
          ))}
        </div>
      )}
      {!data.detail && !data.files && <p className="mt-2 text-sm text-muted">Drag to move · scroll to zoom.</p>}
    </Panel>
  )
}
