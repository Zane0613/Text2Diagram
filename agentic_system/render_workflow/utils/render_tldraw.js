import puppeteer from 'puppeteer';
import express from 'express';
import { readFileSync, writeFileSync } from 'fs';
import { fileURLToPath } from 'url';
import { dirname, join } from 'path';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

/**
 * 生成包含 TLDraw 的 HTML 页面
 */
function generateHTML(snapshotJson) {
  return `
<!DOCTYPE html>
<html>
<head>
  <meta charset="UTF-8">
  <style>
    body { margin: 0; padding: 0; overflow: hidden; }
    #root { width: 100vw; height: 100vh; }
  </style>
  <script type="importmap">
  {
    "imports": {
      "tldraw": "https://esm.sh/tldraw@3.9.1",
      "react": "https://esm.sh/react@18.2.0",
      "react-dom/client": "https://esm.sh/react-dom@18.2.0/client"
    }
  }
  </script>
</head>
<body>
  <div id="root"></div>
  <script type="module">
    import { createRoot } from 'react-dom/client';
    import { createElement } from 'react';
    import { Tldraw, loadSnapshot, useEditor } from 'tldraw';

    const snapshot = ${JSON.stringify(snapshotJson)};

    function App() {
      return createElement(Tldraw, {
        onMount: (editor) => {
          try {
            loadSnapshot(editor.store, snapshot);
            // 等待渲染完成
            setTimeout(() => {
              window.renderComplete = true;
            }, 1000);
          } catch (err) {
            console.error('加载快照失败:', err);
            window.renderError = err.message;
          }
        }
      });
    }

    const root = createRoot(document.getElementById('root'));
    root.render(createElement(App));
  </script>
</body>
</html>
  `;
}

/**
 * 使用 Puppeteer 渲染图像
 */
async function renderTLDrawToImage(snapshotPath, outputPath, width = 1920, height = 1080) {
  let browser;
  try {
    // 读取快照文件
    const snapshotJson = JSON.parse(readFileSync(snapshotPath, 'utf-8'));
    
    // 生成 HTML
    const html = generateHTML(snapshotJson);
    const tempHtmlPath = join(__dirname, 'temp_tldraw.html');
    writeFileSync(tempHtmlPath, html);

    // 启动浏览器
    browser = await puppeteer.launch({
      headless: true,
      args: ['--no-sandbox', '--disable-setuid-sandbox']
    });

    const page = await browser.newPage();
    await page.setViewport({ width, height });

    // 加载页面
    await page.goto(`file://${tempHtmlPath}`, {
      waitUntil: 'networkidle0',
      timeout: 30000
    });

    // 等待渲染完成
    await page.waitForFunction(
      () => window.renderComplete === true || window.renderError,
      { timeout: 10000 }
    );

    // 检查错误
    const renderError = await page.evaluate(() => window.renderError);
    if (renderError) {
      throw new Error(`渲染错误: ${renderError}`);
    }

    // 截图
    await page.screenshot({
      path: outputPath,
      fullPage: false
    });

    console.log(`✅ 图像已保存到: ${outputPath}`);
    return { success: true, output: outputPath };

  } catch (error) {
    console.error('❌ 渲染失败:', error);
    return { success: false, error: error.message };
  } finally {
    if (browser) await browser.close();
  }
}

// CLI 接口
if (process.argv[1] === __filename) {
  const args = process.argv.slice(2);
  const snapshotPath = args[0] || join(__dirname, 'snapshot.json');
  const outputPath = args[1] || join(__dirname, '../output/rendered_image.png');
  const width = parseInt(args[2]) || 1920;
  const height = parseInt(args[3]) || 1080;

  renderTLDrawToImage(snapshotPath, outputPath, width, height)
    .then(result => {
      console.log(JSON.stringify(result));
      process.exit(result.success ? 0 : 1);
    });
}

export { renderTLDrawToImage };
