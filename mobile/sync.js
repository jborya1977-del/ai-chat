const fs = require('fs'), path = require('path');
const files = ['index.html', 'manifest.webmanifest', 'icon.svg', 'icon-192.png', 'icon-512.png'];
const dst = path.join(__dirname, 'www');
fs.mkdirSync(dst, { recursive: true });
for (const f of files) fs.copyFileSync(path.join(__dirname, '..', f), path.join(dst, f));
console.log('www tayyor');
