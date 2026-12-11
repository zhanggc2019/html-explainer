/** 让环境自检与渲染器使用同一套 Chromium 解析逻辑。 */
import { createRequire } from 'node:module';
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const require = createRequire(new URL('../node/package.json', import.meta.url));

/** 解析显式路径、系统浏览器和当前 Playwright 版本的浏览器路径。 */
export function browserRuntime(explicit) {
  const { chromium } = require('playwright-core');
  const env = process.env;
  let candidates;
  if (process.platform === 'win32') {
    const roots = [env.ProgramFiles || 'C:/Program Files',
      env['ProgramFiles(x86)'] || 'C:/Program Files (x86)', env.LOCALAPPDATA].filter(Boolean);
    candidates = [
      ...roots.map((root) => path.join(root, 'Google/Chrome/Application/chrome.exe')),
      ...roots.map((root) => path.join(root, 'Microsoft/Edge/Application/msedge.exe')),
    ];
  } else if (process.platform === 'darwin') {
    candidates = ['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
      '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge',
      '/Applications/Chromium.app/Contents/MacOS/Chromium'];
  } else {
    candidates = ['/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser',
      '/usr/bin/microsoft-edge'];
  }
  const executablePath = explicit || [env.BROWSER_PATH, ...candidates, chromium.executablePath()]
    .find((file) => file && fs.existsSync(file));
  if (!executablePath) {
    throw new Error('找不到浏览器，请指定 BROWSER_PATH 或运行 scripts/setup_env.py --install。');
  }
  return { chromium, executablePath };
}

/** 实际启动浏览器，检验可执行路径、系统库和 Playwright 配对。 */
async function checkBrowser() {
  const { chromium, executablePath } = browserRuntime();
  const browser = await chromium.launch({ executablePath, timeout: 15000 });
  await browser.close();
  console.log(executablePath);
}

if (process.argv[1] && import.meta.url === pathToFileURL(path.resolve(process.argv[1])).href) {
  checkBrowser().catch((error) => {
    console.error(error.message);
    process.exitCode = 1;
  });
}
