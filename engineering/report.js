'use strict'
for (const section of document.querySelectorAll('[data-switch]')) {
  const controls = [...section.querySelectorAll('button[data-choice]')]
  const views = [...section.querySelectorAll('[data-plot]')]
  for (const active of controls) {
    active.addEventListener('click', () => {
      for (const button of controls) button.setAttribute('aria-pressed', String(button === active))
      for (const view of views) view.hidden = view.dataset.plot !== active.dataset.choice
    })
  }
}
