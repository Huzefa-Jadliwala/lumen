import type { Diagram } from '../canvas/types'
import { cloudDiagram } from './cloud'
import { dataModelDiagram } from './dataModel'
import { deploymentDiagram } from './deployment'
import { readFlowDiagram } from './readFlow'
import { systemDiagram } from './system'
import { writeFlowDiagram } from './writeFlow'

export const DIAGRAMS: Diagram[] = [systemDiagram, dataModelDiagram, readFlowDiagram, writeFlowDiagram, deploymentDiagram, cloudDiagram]
