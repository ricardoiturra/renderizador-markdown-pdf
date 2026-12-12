const fs = require('fs');
const { chromium } = require('playwright-core');

async function main() {
  const [htmlPath, pdfPath, executablePath, mermaidPath, mode, timeoutArg] = process.argv.slice(2);
  if (!htmlPath || !pdfPath || !executablePath || !mermaidPath) throw new Error('Argumentos incompletos');
  const timeout = Math.max(1000, Math.min(Number(timeoutArg || 30) * 1000, 120000));
  const browser = await chromium.launch({ executablePath, headless: true, chromiumSandbox: true,
    args: ['--disable-background-networking', '--disable-component-update'] });
  try {
    const context = await browser.newContext({ offline: true, serviceWorkers: 'block', bypassCSP: true });
    // El HTML ya fue reducido a contenido pasivo; solo Mermaid local se ejecuta aqui.
    await context.route('**/*', route => /^(data:|about:|blob:)/.test(route.request().url()) ? route.continue() : route.abort());
    if (context.routeWebSocket) await context.routeWebSocket('**/*', socket => socket.close());
    const page = await context.newPage();
    page.setDefaultTimeout(timeout);
    await page.setContent(fs.readFileSync(htmlPath, 'utf8'), { waitUntil: 'load', timeout });
    const mermaids = await page.locator('.mermaid').count();
    if (mermaids) {
      await page.addScriptTag({ path: mermaidPath });
      await page.evaluate(async () => {
        window.mermaid.initialize({ startOnLoad: false, securityLevel: 'strict', theme: 'default' });
        await window.mermaid.run({ querySelector: '.mermaid' });
      });
    }
    await page.evaluate(async () => {
      if (document.fonts) await document.fonts.ready;
      await Promise.all([...document.images].map(img => img.complete ? Promise.resolve() : new Promise(resolve => {
        img.onload = resolve; img.onerror = resolve;
      })));
    });
    await page.emulateMedia({ media: 'print' });
    const options = { path: pdfPath, printBackground: true, displayHeaderFooter: false };
    if (mode === 'paged') {
      await page.pdf({ ...options, format: 'A4', margin: { top: '10mm', right: '10mm', bottom: '10mm', left: '10mm' } });
    } else {
      const height = await page.evaluate(() => Math.max(document.body.scrollHeight, document.documentElement.scrollHeight) + 80);
      if (height > 120000) throw new Error('Documento demasiado largo para modo continuo; usar --paged');
      await page.pdf({ ...options, width: '1280px', height: height + 'px', margin: { top: 0, right: 0, bottom: 0, left: 0 } });
    }
  } finally {
    await browser.close();
  }
}
main().catch(() => { console.error('Fallo de renderizado local; no se imprime contenido del documento.'); process.exit(1); });
