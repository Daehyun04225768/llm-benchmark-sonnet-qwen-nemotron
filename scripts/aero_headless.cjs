// Aerogravity 헤드리스 실행기: 실제 AgentSession/ToolExecutor/FileTools/TerminalTools/Provider 코드를
// vscode 스텁 위에서 실행한다 (UI·웹뷰 제외). 사용:
//   node aero_headless.js --rep <rep폴더> --model <ollama모델> [--order ollama|openrouter] [--cfg key=value ...]
// 승인 정책(수동 측정과 동일): rep 폴더 안 쓰기/명령은 자동 허용, 폴더 밖·루트 이탈 명령은 거부하고 기록.
const path = require('node:path');
const fs = require('node:fs');
const Module = require('node:module');

const args = process.argv.slice(2);
const opt = { cfg: {} };
for (let i = 0; i < args.length; i++) {
  const a = args[i];
  if (a === '--rep') opt.rep = path.resolve(args[++i]);
  else if (a === '--model') opt.model = args[++i];
  else if (a === '--order') opt.order = args[++i].split(',');
  else if (a === '--out') opt.out = args[++i]; // 컴파일된 out 디렉터리
  else if (a === '--timeout') opt.timeout = Number(args[++i]) * 1000;
  else if (a === '--cfg') { const [k, ...v] = args[++i].split('='); let val = v.join('='); try { val = JSON.parse(val); } catch {} opt.cfg[k] = val; }
}
if (!opt.rep || !opt.model) { console.error('--rep, --model 필수'); process.exit(2); }
const OUT = opt.out || path.resolve(__dirname, '../patched/aero-headless/out');
const ROOT = opt.rep;
const approvalsLog = [];

// ---------- vscode 스텁 ----------
class Uri {
  constructor(p) { this.fsPath = p; this.path = p; this.scheme = 'file'; }
  static file(p) { return new Uri(path.resolve(p)); }
  static joinPath(base, ...seg) { return new Uri(path.join(base.fsPath, ...seg)); }
  toString() { return 'file://' + this.fsPath; }
}
const FileType = { Unknown: 0, File: 1, Directory: 2, SymbolicLink: 64 };
const globToRe = (g) => {
  let re = '';
  for (let i = 0; i < g.length; i++) {
    const c = g[i];
    if (c === '*' && g[i + 1] === '*') { re += '.*'; i++; if (g[i + 1] === '/') i++; }
    else if (c === '*') re += '[^/]*';
    else if (c === '?') re += '[^/]';
    else if (c === '{') { re += '(?:'; }
    else if (c === '}') re += ')';
    else if (c === ',') re += '|';
    else if ('.+^$()|[]\\'.includes(c)) re += '\\' + c;
    else re += c;
  }
  return new RegExp('^' + re + '$');
};
function walk(dir, out = []) {
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    if (e.name === 'node_modules' || e.name === '.git') continue;
    const p = path.join(dir, e.name);
    if (e.isDirectory()) walk(p, out); else out.push(p);
  }
  return out;
}
const vscode = {
  Uri, FileType,
  workspace: {
    workspaceFolders: [{ uri: Uri.file(ROOT), name: path.basename(ROOT), index: 0 }],
    getWorkspaceFolder(uri) { const r = path.resolve(uri.fsPath); return (r === ROOT || r.startsWith(ROOT + path.sep)) ? this.workspaceFolders[0] : undefined; },
    asRelativePath(u) { const p = typeof u === 'string' ? u : u.fsPath; return path.relative(ROOT, p) || p; },
    getConfiguration(section) {
      return { get: (key, dflt) => { const full = section ? `${section}.${key}` : key; return full in opt.cfg ? opt.cfg[full] : (key in opt.cfg ? opt.cfg[key] : dflt); } };
    },
    async findFiles(glob, exclude, max) {
      const pat = typeof glob === 'string' ? glob : glob.pattern;
      const re = globToRe(pat);
      const ex = exclude ? globToRe(typeof exclude === 'string' ? exclude : exclude.pattern) : null;
      const res = [];
      for (const f of walk(ROOT)) {
        const rel = path.relative(ROOT, f);
        if ((re.test(rel) || re.test('x/' + rel) && pat.startsWith('**/')) && !(ex && ex.test(rel))) { res.push(Uri.file(f)); if (max && res.length >= max) break; }
      }
      return res;
    },
    fs: {
      async readFile(u) { return fs.readFileSync(u.fsPath); },
      async writeFile(u, b) { fs.mkdirSync(path.dirname(u.fsPath), { recursive: true }); fs.writeFileSync(u.fsPath, b); },
      async stat(u) { const s = fs.statSync(u.fsPath); return { type: s.isDirectory() ? FileType.Directory : FileType.File, size: s.size, mtime: s.mtimeMs, ctime: s.ctimeMs }; },
      async readDirectory(u) { return fs.readdirSync(u.fsPath, { withFileTypes: true }).map((e) => [e.name, e.isDirectory() ? FileType.Directory : FileType.File]); },
      async rename(a, b) { fs.renameSync(a.fsPath, b.fsPath); },
      async delete(u) { fs.rmSync(u.fsPath, { recursive: false }); },
      async createDirectory(u) { fs.mkdirSync(u.fsPath, { recursive: true }); },
    },
  },
  window: new Proxy({}, { get: () => async () => undefined }),
  commands: new Proxy({}, { get: () => async () => undefined }),
  EventEmitter: class { constructor() { this.event = () => ({ dispose() {} }); } fire() {} dispose() {} },
  Disposable: class { dispose() {} },
};
const origLoad = Module._load;
Module._load = function (request, ...rest) {
  if (request === 'vscode') return vscode;
  return origLoad.call(this, request, ...rest);
};

// ---------- 앱 코드 로드 ----------
const { AgentSession } = require(path.join(OUT, 'agent/AgentSession.js'));
const { ToolExecutor } = require(path.join(OUT, 'agent/ToolExecutor.js'));
const { shouldOfferTools } = require(path.join(OUT, 'agent/ToolSpec.js'));
const { ProviderRegistry } = require(path.join(OUT, 'providers/ProviderRegistry.js'));
const { OllamaProvider } = require(path.join(OUT, 'providers/ollamaProvider.js'));
const { OpenRouterProvider } = require(path.join(OUT, 'providers/openrouterProvider.js'));
const { ApprovalManager } = require(path.join(OUT, 'toolkit/ApprovalManager.js'));
const { FileTools } = require(path.join(OUT, 'toolkit/FileTools.js'));
const { TerminalTools } = require(path.join(OUT, 'toolkit/TerminalTools.js'));

(async () => {
  const cfgGet = (k, d) => (k in opt.cfg ? opt.cfg[k] : d);
  const approvals = new ApprovalManager();
  approvals.setUI({
    async requestApproval(req) {
      const text = `${req.summary}\n${req.detail}`;
      const deny = /벗어날|워크스페이스 밖|outside/i.test(req.summary);
      approvalsLog.push({ summary: req.summary, approved: !deny, detail: req.detail.slice(0, 300) });
      return { approved: !deny };
    },
  });
  const fileTools = new FileTools(approvals, {
    outsideFolderPolicy: cfgGet('permissions.outsideFolderFileAccess', 'deny'),
    largeWritePolicy: cfgGet('permissions.largeFileWriteApproval', 'alwaysAsk'),
  });
  const terminalTools = new TerminalTools(approvals, { autoExecutionPolicy: cfgGet('permissions.terminalAutoExecution', 'requireReview') });
  const executor = new ToolExecutor(fileTools, terminalTools);

  const registry = new ProviderRegistry();
  registry.register(new OllamaProvider(cfgGet('ollama.baseUrl', 'http://localhost:11434')));
  registry.register(new OpenRouterProvider(async () => process.env.OPENROUTER_API_KEY || ''));

  const prompt = fs.readFileSync(path.join(ROOT, 'prompt.md'), 'utf-8');
  const fallbackOrder = opt.order || ['ollama'];
  const isOr = fallbackOrder[0] === 'openrouter';
  const model = opt.model;
  const routing = { mode: 'manual', manualModel: model, complexityCharThreshold: 4000, fastModel: model, qualityModel: model };
  const numCtx = cfgGet('ollama.numCtx', 12288);
  const sticky = shouldOfferTools(prompt);
  const extra = [];
  if (sticky) {
    const rule = await executor.getRuleFileContext();
    if (rule) extra.push({ role: 'system', content: rule });
  }
  const skills = await executor.getSkillsContext();
  if (skills) extra.push({ role: 'system', content: skills });
  const messages = [...extra, { role: 'user', content: prompt }];

  const session = new AgentSession(registry, executor);
  const ac = new AbortController();
  const timer = setTimeout(() => ac.abort(), opt.timeout || 20 * 60 * 1000);
  const turnHistory = [], usages = [], events = [];
  const t0 = Date.now();
  let finalAnswer = '', error = null;
  try {
    for await (const ev of session.run(
      fallbackOrder, routing, isOr ? model : cfgGet('openrouter.defaultModel', 'anthropic/claude-sonnet-5.5'),
      messages, numCtx, ac.signal, sticky || Boolean(skills), cfgGet('markdown.autoFrontMatter', true),
      turnHistory, usages, cfgGet('ollama.firstTokenTimeoutMs', 90000), false,
      (() => { const r = cfgGet('openrouter.reasoningEffort', 'medium'); return r === 'off' ? undefined : r; })(),
      cfgGet('openrouter.maxOutputTokens', 32000) || undefined
    )) {
      if (ev.kind === 'finalAnswer') { finalAnswer = ev.deltaText; continue; }
      events.push({ t: Math.round((Date.now() - t0) / 1000), kind: ev.kind, text: String(ev.deltaText || '').slice(0, 400) });
    }
  } catch (e) { error = String(e && e.message || e); }
  clearTimeout(timer);
  const kinds = {};
  for (const e of events) kinds[e.kind] = (kinds[e.kind] || 0) + 1;
  fs.writeFileSync(path.join(ROOT, 'headless_trace.json'), JSON.stringify({
    model, order: fallbackOrder, cfg: opt.cfg, wall_s: Math.round((Date.now() - t0) / 100) / 10, aborted: ac.signal.aborted,
    error, final_answer: finalAnswer.slice(0, 2000), event_kinds: kinds, approvals: approvalsLog, usages, events,
  }, null, 1));
  console.log(JSON.stringify({ wall_s: Math.round((Date.now() - t0) / 100) / 10, aborted: ac.signal.aborted, error, kinds, approvals: approvalsLog.length, denied: approvalsLog.filter((a) => !a.approved).length }));
  process.exit(0);
})();
