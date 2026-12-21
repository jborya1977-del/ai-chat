const { app, BrowserWindow, session, shell, Menu } = require('electron');
const path = require('path');

function createWindow() {
  Menu.setApplicationMenu(null);
  const win = new BrowserWindow({
    width: 1100, height: 800, minWidth: 380, minHeight: 600,
    backgroundColor: '#070d09', title: 'Mening AI',
    icon: path.join(__dirname, 'app', 'icon-512.png'),
    webPreferences: { contextIsolation: true, sandbox: true, nodeIntegration: false }
  });

  // Desktop ilovada provayder/MCP/konnektor so'rovlari CORS to'sig'isiz ishlashi uchun
  session.defaultSession.webRequest.onHeadersReceived((d, cb) => {
    const h = {};
    for (const k of Object.keys(d.responseHeaders || {})) {
      if (!/^access-control-/i.test(k)) h[k] = d.responseHeaders[k];
    }
    h['Access-Control-Allow-Origin'] = ['*'];
    h['Access-Control-Allow-Headers'] = ['*'];
    h['Access-Control-Allow-Methods'] = ['GET,POST,PUT,PATCH,DELETE,OPTIONS'];
    h['Access-Control-Expose-Headers'] = ['*'];
    const out = { responseHeaders: h };
    if (d.method === 'OPTIONS') out.statusLine = 'HTTP/1.1 200 OK';
    cb(out);
  });

  win.webContents.setWindowOpenHandler(({ url }) => { shell.openExternal(url); return { action: 'deny' }; });
  win.loadFile(path.join(__dirname, 'app', 'index.html'));
}

app.whenReady().then(() => {
  createWindow();
  app.on('activate', () => { if (BrowserWindow.getAllWindows().length === 0) createWindow(); });
});
app.on('window-all-closed', () => { if (process.platform !== 'darwin') app.quit(); });
