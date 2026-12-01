/**
 * 把桌面版的前端整目录拷到 mobile/www。
 * 单一事实源仍在 app/renderer —— 手机端不维护第二套 HTML/JS。
 */
const fs = require('fs');
const path = require('path');

const SRC = path.resolve(__dirname, '..', '..', 'app', 'renderer');
const DST = path.resolve(__dirname, '..', 'www');

function copyDir(from, to) {
  fs.mkdirSync(to, { recursive: true });
  for (const name of fs.readdirSync(from)) {
    const s = path.join(from, name);
    const d = path.join(to, name);
    const st = fs.statSync(s);
    if (st.isDirectory()) copyDir(s, d);
    else fs.copyFileSync(s, d);
  }
}

if (!fs.existsSync(SRC)) {
  console.error('找不到源目录：' + SRC);
  process.exit(1);
}
fs.rmSync(DST, { recursive: true, force: true });
copyDir(SRC, DST);

// 顶层多一层总大小，方便确认题库确实进去了
let files = 0;
let bytes = 0;
(function walk(dir) {
  for (const name of fs.readdirSync(dir)) {
    const p = path.join(dir, name);
    const st = fs.statSync(p);
    if (st.isDirectory()) walk(p);
    else { files++; bytes += st.size; }
  }
})(DST);

console.log('[sync-web] ' + files + ' 个文件，' + (bytes / 1048576).toFixed(2) + ' MB → ' + DST);
