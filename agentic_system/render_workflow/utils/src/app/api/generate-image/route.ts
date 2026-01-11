import { NextResponse } from 'next/server'
import { chromium } from 'playwright'
import type { TLEditorSnapshot } from 'tldraw'

export const runtime = 'nodejs'

// Extend the Window interface for TypeScript to recognize our function
declare global {
  interface Window {
    loadTldrawSnapshot: (snapshot: TLEditorSnapshot) => void;
  }
}

export async function POST(request: Request) {
  let browser = null
  try {
    const body = await request.json()
    const snapshot: TLEditorSnapshot = body
    // if (!snapshot || typeof snapshot !== 'object' || !snapshot.document) {
    //   return NextResponse.json(
    //     { error: '请求体格式错误：必须是包含 "snapshot" 键的 JSON 对象。' },
    //     { status: 400 }
    //   )
    // }

    browser = await chromium.launch()
    const context = await browser.newContext({ deviceScaleFactor: 2 })
    const page = await context.newPage()

    // --- 设置全方位的错误监听器 ---

    // 1. 监听浏览器控制台错误 (用于捕获 Tldraw 校验错误)
    const consoleErrors: string[] = [];
    page.on('console', (msg) => {
      if (msg.type() === 'error') {
        console.log(`[Browser Console Error]: ${msg.text()}`);
        consoleErrors.push(msg.text());
      }
    });

    // 2. 监听页面级的JS错误和崩溃事件
    const pageErrorPromise = new Promise((_, reject) => {
      page.on('pageerror', reject); // 未捕获的 JS 异常
      page.on('crash', () => reject(new Error('页面渲染进程崩溃。')));
    });

    await page.setViewportSize({ width: 3000, height: 1080})

    // --- 执行页面操作 ---

    // 1. 导航到页面
    const url = process.env.NEXT_PUBLIC_APP_URL || 'http://localhost:3000'
    await page.goto(url, { waitUntil: 'load' })

    // 2. 等待 React 组件挂载好我们的接收函数
    await page.waitForFunction(() => window.loadTldrawSnapshot, { timeout: 10000 });

    // 3. 注入数据
    await page.evaluate((snapshotData) => {
      window.loadTldrawSnapshot(snapshotData);
    }, snapshot);

    const successSelector = '.tl-canvas'
    const errorSelector = '#render-error'

    // 4. 等待渲染结果
    const raceWinner = await Promise.race([
      pageErrorPromise,
      page.waitForSelector(successSelector).then(() => 'success'),
      page.waitForSelector(errorSelector).then(() => 'error'),
      new Promise(resolve => setTimeout(() => resolve('timeout'), 10000))
    ]);
    
    // --- 智能诊断错误 ---
    
    if (raceWinner === 'timeout') {
      // 如果超时，优先检查是否有控制台错误
      if (consoleErrors.length > 0) {
        const combinedErrors = consoleErrors.join('; ');
        throw new Error(`数据校验失败 (来自浏览器控制台): ${combinedErrors}`);
      }
      // 如果没有，则是真正的超时
      throw new Error('渲染超时：注入数据后，页面未在15秒内渲染出画布或报告错误。');
    }

    if (raceWinner === 'error') {
        const errorMessage = await page.$eval(errorSelector, (el) => (el as HTMLElement).innerText);
        throw new Error(`客户端 React 渲染失败: ${errorMessage.replace(/\s+/g, ' ').trim()}`);
    }
    
    if (raceWinner !== 'success') {
        // 捕获由 pageErrorPromise reject 的错误
        throw raceWinner as Error;
    }

    // --- 成功流程 ---
    const canvasElement = await page.$(successSelector);
    const bbox = await canvasElement!.boundingBox();
    const imageBuffer = await page.screenshot({
        type: 'png',
        clip: { x: bbox!.x - 40, y: bbox!.y - 40, width: bbox!.width + 80, height: bbox!.height + 80 },
    });

    return new NextResponse(imageBuffer, { status: 200, headers: { 'Content-Type': 'image/png' }})

  } catch (error: any) {
    console.error('[API Final Error]:', error.message)
    const isClientError = 
      error.message.includes('客户端') || 
      error.message.includes('渲染进程崩溃') ||
      error.message.includes('数据校验失败'); // 加上这个判断
      
    return NextResponse.json({ error: error.message }, { status: isClientError ? 400 : 500 })
  } finally {
    if (browser) await browser.close()
  }
}