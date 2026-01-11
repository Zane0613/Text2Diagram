'use client'

import { Tldraw, TLEditorSnapshot } from 'tldraw'
import 'tldraw/tldraw.css'
import ErrorBoundary from './ErrorBoundary' // 引入错误边界

interface TldrawRendererProps {
  snapshot: TLEditorSnapshot | null
}

export default function TldrawRenderer({ snapshot }: TldrawRendererProps) {
  if (!snapshot) {
    return (
      <div id="render-error" style={{ padding: '20px', color: 'red' }}>
        <h1>Data Loading Error</h1>
        <p>No valid tldraw snapshot data was provided.</p>
      </div>
    )
  }

  return (
    // 使用 ErrorBoundary 包裹 Tldraw 组件
    <ErrorBoundary>
      <div className="tldraw__editor" style={{ position: 'fixed', inset: 0 }}>
        <Tldraw
          snapshot={snapshot}
          hideUi
        />
      </div>
    </ErrorBoundary>
  )
}