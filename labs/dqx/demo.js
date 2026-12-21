(() => {
  const root = document.querySelector('.quality#demo')
  const options = root.querySelector('.dq-options')
  const select = current => {
    const selected = current.dataset.case
    const output = root.querySelector('template[data-result="'+selected+'"]')
    root.querySelector('.dq-view').replaceChildren(output.content.cloneNode(true))
    for (const button of options.children) button.setAttribute('aria-pressed', String(button === current))
  }
  for (const button of options.children) button.onclick = () => select(button)
  options.hidden = false
})()
