'use client'

import TldrawRenderer from './components/TldrawRenderer' // '@/app/components/TldrawRenderer'
import { TLEditorSnapshot } from 'tldraw'
import { Suspense, useEffect, useState } from 'react'

// 声明一个全局函数类型，以避免 TypeScript 报错
declare global {
  interface Window {
    loadTldrawSnapshot: (snapshot: TLEditorSnapshot) => void;
  }
}

function Renderer() {
  const [snapshot, setSnapshot] = useState<TLEditorSnapshot | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    // 关键: 在 window 对象上暴露一个函数，供 Playwright 调用
    window.loadTldrawSnapshot = (incomingSnapshot) => {
      console.log('Snapshot received via injection');
      if (!incomingSnapshot || !incomingSnapshot.document) {
        setError('注入的数据无效或缺少 "document" 属性。');
        setSnapshot(null);
        return;
      }
      // 成功接收到数据，更新 state 以触发 React 重新渲染
      setError(null);
      setSnapshot(incomingSnapshot);
    };

    // 组件卸载时清理函数，防止内存泄漏
    return () => {
      delete (window as any).loadTldrawSnapshot;
    };
  }, []); // 空依赖数组确保此 effect 只运行一次

  if (error) {
    // 如果有错误，渲染错误信息
    return (
      <div id="render-error" style={{ padding: '20px', color: 'red', fontFamily: 'monospace' }}>
        <h1>Data Injection Error</h1>
        <pre>{error}</pre>
      </div>
    );
  }

  if (snapshot) {
    // 如果有数据，渲染 Tldraw 画布
    return <TldrawRenderer snapshot={snapshot} />;
  }

  // 初始状态，等待数据注入
  return <div>Waiting for data injection...</div>;
}

export default function Home() {
  return (
    <main>
      <Suspense fallback={<div>Loading...</div>}>
        <Renderer />
      </Suspense>
    </main>
  );
}