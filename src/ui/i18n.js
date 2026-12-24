'use strict'
// Turkish source strings double as fallback keys. Keep dynamic values separate
// so switching the interface never needs to restart a search or a timer.
let language = window.initialLanguage === 'en' ? 'en' : 'tr'
const msg = (key, ...args) => ({key, args})
function translate(value) {
  if (Array.isArray(value)) return value.map(translate).join('')
  if (typeof value === 'function') return value()
  if (value && typeof value === 'object') {
    return translate(value.key).replace(/\{(\d+)\}/g, (_, i) => translate(value.args[i]))
  }
  if (language !== 'en' || typeof value !== 'string') return String(value ?? '')
  if (Object.hasOwn(english, value)) return english[value]
  // Native failures may include an OS error description or a FEN suffix.
  for (const prefix of ['Ekran seçici açılamadı. ', 'Paylaşım başlamadı. ', 'Görüntü doğrulanamadı. Maç skora eklenmedi. ']) {
    if (value.startsWith(prefix)) return english[prefix.trim()] + ' ' + value.slice(prefix.length)
  }
  return value
}
const languageListeners = []
const staticLabels = []
function setLanguage(code) {
  if (!['tr','en'].includes(code)) return
  language = code
  if (document.documentElement) {
    document.documentElement.lang = code
    document.getElementById('language').value = code
  }
  for (const render of staticLabels) render()
  for (const render of languageListeners) render()
}
if (document.body) {
  const select = document.getElementById('language')
  const bridge = window.webkit?.messageHandlers?.language
  const nodes = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT)
  for (let node = nodes.nextNode(); node; node = nodes.nextNode()) {
    const source = node.nodeValue
    const label = source.trim()
    if (Object.hasOwn(english,label)) staticLabels.push(() => {
      if (node.isConnected) node.nodeValue = source.replace(label, translate(label))
    })
  }
  for (const element of document.querySelectorAll('[title],[aria-label]')) {
    for (const key of ['title','aria-label']) {
      const label = element.getAttribute(key)
      if (label) staticLabels.push(() => element.setAttribute(key,translate(label)))
    }
  }
  select.onchange = () => {
    setLanguage(select.value)
    bridge?.postMessage(select.value)
  }
  setLanguage(language)
  bridge?.postMessage('ready')
}
