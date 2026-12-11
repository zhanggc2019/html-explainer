/** 管理正式渲染与预览各自的帧缓存。 */
import { createHash } from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';

/** 读取缓存输入文件，按路径排序后纳入内容哈希。 */
function inputFiles(dir) {
  if (!fs.existsSync(dir)) return [];
  return fs.readdirSync(dir, { withFileTypes: true }).flatMap((entry) => {
    const file = path.join(dir, entry.name);
    if (entry.isDirectory()) return inputFiles(file);
    return entry.isFile() ? [file] : [];
  }).sort();
}

/** 对配置和文件内容生成可复核的缓存签名。 */
function fingerprint(project, values, files) {
  const hash = createHash('sha256').update(JSON.stringify(values));
  for (const file of files) {
    const relative = path.relative(project, file).split(path.sep).join('/');
    hash.update(JSON.stringify(relative)).update(createHash('sha256').update(fs.readFileSync(file)).digest());
  }
  return hash.digest('hex');
}

/** 只移除渲染器生成的编号帧或未完成的截图。 */
export function clearFrames(dir, selected = null) {
  if (!fs.existsSync(dir)) return;
  for (const file of fs.readdirSync(dir, { withFileTypes: true })) {
    const match = /^f_(\d+)\.(?:png|jpg)(?:\.part)?$/.exec(file.name);
    if (match && file.isFile() && (!selected || selected.has(Number(match[1])))) {
      fs.unlinkSync(path.join(dir, file.name));
    }
  }
}

/** 同一缓存只允许一个渲染器写入，进程退出时释放锁。 */
function lockCache(dir) {
  const lock = path.join(dir, '.render.lock');
  try {
    fs.writeFileSync(lock, String(process.pid), { flag: 'wx' });
  } catch (error) {
    if (error.code !== 'EEXIST') throw error;
    throw new Error(`缓存正在使用：${lock}。若上次被强制终止，请确认记录的进程已退出再清除锁。`);
  }
  process.once('exit', () => {
    try { fs.unlinkSync(lock); } catch { /* 已移除 */ }
  });
}

/** 校验续渲输入，开始一次清理范围明确的渲染。 */
export function prepareCache({ project, renderDir, settings, scenes, allIds, blocks, args }) {
  fs.mkdirSync(renderDir, { recursive: true });
  lockCache(renderDir);
  const framesDir = path.join(renderDir, 'frames');
  const shutterDir = path.join(renderDir, 'shutter');
  const statePath = path.join(renderDir, 'frame-cache.json');
  const sourceDir = path.join(project, 'frames');
  const sceneSources = (id) => [`${id}.html`, `${id}.beats.js`].map((file) => path.join(sourceDir, file));
  const localSources = new Set(allIds.flatMap(sceneSources));
  const sharedSources = [
    path.join(project, 'theme.css'),
    ...inputFiles(path.join(project, 'assets')),
    ...inputFiles(sourceDir).filter((file) => !localSources.has(file)
      && !/^(?:_template|cover_(?:169|34|916))\./.test(path.basename(file))),
  ].filter((file) => fs.existsSync(file));
  const state = {
    shared: fingerprint(project, [1, settings, scenes], sharedSources),
    scenes: Object.fromEntries(scenes.map(({ id }) => [
      id, fingerprint(project, blocks.get(id) || [], sceneSources(id).filter((file) => fs.existsSync(file))),
    ])),
  };

  const only = args.only || [];
  const selected = new Set(only);
  const reuse = args.resume || args.muxOnly || only.length;
  if (reuse) {
    if (!fs.existsSync(statePath)) throw new Error('没有可校验的帧缓存，请先完整渲染一次。');
    const saved = JSON.parse(fs.readFileSync(statePath, 'utf8'));
    if (saved.shared !== state.shared) throw new Error('渲染设置、时间轴或共用资产已变化，请重新完整渲染。');
    const changed = scenes.filter(({ id }) => saved.scenes[id] !== state.scenes[id] && !selected.has(id));
    if (changed.length) throw new Error(`场景已变化：${changed.map(({ id }) => id).join(', ')}。请完整渲染或用 --only 指定所有改动场景。`);
  }
  if (args.muxOnly) return;

  fs.mkdirSync(framesDir, { recursive: true });
  if (!args.resume) {
    if (only.length) {
      const changedFrames = new Set();
      for (const { id, gf, n } of scenes) {
        if (!selected.has(id)) continue;
        for (let i = 1; i <= n; ++i) changedFrames.add(gf + i);
      }
      clearFrames(framesDir, changedFrames);
    } else {
      clearFrames(framesDir);
    }
  }
  // 中断时可能只写出一部分曝光样本。成品帧可以续用，样本重新采集。
  if (fs.existsSync(shutterDir)) {
    for (const entry of fs.readdirSync(shutterDir, { withFileTypes: true })) {
      if (entry.isDirectory() && /^f_\d+$/.test(entry.name)) {
        fs.rmSync(path.join(shutterDir, entry.name), { recursive: true, force: true });
      }
    }
  }
  fs.writeFileSync(statePath + '.part', JSON.stringify(state));
  fs.renameSync(statePath + '.part', statePath);
}
