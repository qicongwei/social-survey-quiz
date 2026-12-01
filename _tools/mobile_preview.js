const { app, BrowserWindow } = require('electron');
const path = require('path');
// 本脚本放在 _tools/，应用目录是 ../app
const os = require('os');
const fs = require('fs');
const { pathToFileURL } = require('url');

app.disableHardwareAcceleration();
app.setPath('userData', path.join(os.tmpdir(), 'ssq-mob-' + Date.now()));
const sleep = ms => new Promise(r => setTimeout(r, ms));

// 常见的安卓平板竖屏 / 手机竖屏尺寸（CSS 像素）
// 用法：node_modules/.bin/electron ../../_tools/mobile_preview.js
//      SSQ_SIZE=tablet 可切到 800x1280
const SIZES = {
  phone: { w: 390, h: 844 },
  tablet: { w: 800, h: 1280 }
};
const ONLY = process.env.SSQ_SIZE || 'phone';

setTimeout(() => { console.log('TIMEOUT-EXIT'); process.exit(3); }, 60000);

app.whenReady().then(async () => {
  const shots = path.join(__dirname, '..', 'app', '_shots', 'mobile');
  fs.mkdirSync(shots, { recursive: true });

  for (const [tag, sz] of Object.entries(SIZES)) {
    if (tag !== ONLY) continue;
    const win = new BrowserWindow({
      width: sz.w, height: sz.h, show: false, useContentSize: true,
      webPreferences: {
        preload: path.join(__dirname, '..', 'app', 'preload.js'),
        contextIsolation: true, nodeIntegration: false, offscreen: true
      }
    });
    await win.loadURL(pathToFileURL(path.join(__dirname, '..', 'app', 'renderer', 'index.html')).href);
    await sleep(800);

    const run = js => win.webContents.executeJavaScript(js).catch(e => ({ err: String(e.message) }));

    const views = ['practice', 'recite', 'browse', 'stats', 'settings'];
    for (const v of views) {
      await run(`document.querySelector('[data-view="${v}"]').click()`);
      await sleep(400);
      const img = await win.capturePage();
      fs.writeFileSync(path.join(shots, tag + '-' + v + '.png'), img.toPNG());
    }

    // 填空答题态
    await run(`document.querySelector('[data-view="practice"]').click()`);
    await sleep(300);
    await run(`(function(){
      var tab = Array.prototype.slice.call(document.querySelectorAll('[data-type]'))
        .find(function(b){ return b.dataset.type === 'blank'; });
      if (tab) tab.click();
      return !!tab;
    })()`);
    await sleep(500);
    const img2 = await win.capturePage();
    fs.writeFileSync(path.join(shots, tag + '-blank.png'), img2.toPNG());

    // 溢出检查：横向是否出现滚动条
    const over = await run(`(function(){
      var d = document.documentElement;
      var wide = [];
      Array.prototype.slice.call(document.querySelectorAll('.main *, .topbar *')).forEach(function(el){
        if (el.getBoundingClientRect().right > d.clientWidth + 1) wide.push(el.className || el.tagName);
      });
      return { clientW: d.clientWidth, scrollW: d.scrollWidth, overflowCount: wide.length, sample: wide.slice(0, 6) };
    })()`);
    console.log(tag + ' ' + sz.w + 'x' + sz.h + ' → ' + JSON.stringify(over));

    win.destroy();
    await sleep(600);
  }
  console.log('MOBILE_SHOTS_DONE');
  app.exit(0);
});
