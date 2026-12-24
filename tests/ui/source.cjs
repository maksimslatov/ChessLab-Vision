const fs = require('node:fs')
const path = require('node:path')
module.exports = ['en.js', 'i18n.js', 'panel.js']
  .map(name => fs.readFileSync(path.join(__dirname, '../../src/ui', name), 'utf8'))
  .join('\n')
