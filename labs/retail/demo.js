(() => {
  'use strict'
  const lab = document.querySelector('#demo.retail')
  if (!lab) return
  const get = selector => lab.querySelector(selector)
  const transfer = get('#rt-transfer')
  const dollars = new Intl.NumberFormat('en-CA', {style:'currency', currency:'CAD', maximumFractionDigits:0})
  const units = new Intl.NumberFormat('en-CA')
  const volume = 1000, originalMargin = 6, newMargin = 8
  const before = volume * originalMargin
  const threshold = before / newMargin
  lab.style.setProperty('--rt-threshold', (threshold / volume * 100) + '%')
  get('#rt-before').textContent = dollars.format(before)

  function render() {
    const percent = Number(transfer.value)
    const kept = volume * percent / 100
    const after = kept * newMargin
    const delta = after - before
    const difference = dollars.format(Math.abs(delta))
    const count = units.format(kept)
    const result = get('#rt-verdict')
    get('#rt-percent').textContent = percent + '%'
    transfer.setAttribute('aria-valuetext', percent + ' percent, ' + count + ' bottles')
    lab.style.setProperty('--rt-progress', percent + '%')
    get('#rt-after').textContent = dollars.format(after)

    if (delta === 0) {
      result.textContent = 'At ' + count + ' bottles, both options earn the same gross profit. Any switching cost would make the swap a loss.'
    } else if (delta > 0) {
      result.textContent = 'At ' + count + ' bottles, the switch adds ' + difference + ' a month. A monthly cost above that would erase the gain.'
    } else {
      result.textContent = 'At ' + count + ' bottles, the switch costs ' + difference + ' in monthly gross profit. The store needs ' + units.format(threshold - kept) + ' more ' + (threshold - kept === 1 ? 'sale' : 'sales') + ' to break even.'
    }
  }

  transfer.addEventListener('input', render)
  render()
  lab.hidden = false
})()
