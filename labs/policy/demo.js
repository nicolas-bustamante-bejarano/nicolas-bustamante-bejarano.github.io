;(() => {
  const root = document.querySelector('.policy#demo')
  if (!root) return
  const find = selector => root.querySelector(selector)
  const policies = [
    {source:'A', id:101, premium:800},
    {source:'A', id:102, premium:500},
    {source:'B', id:101, premium:500}
  ]
  const claims = [
    {source:'A', id:101, paid:200},
    {source:'A', id:101, paid:175},
    {source:'B', id:101, paid:125}
  ]
  const key = row => row.source + '-' + row.id
  const money = n => '$' + n.toLocaleString('en-US')
  const sum = (rows, field) => rows.reduce((total, row) => total + row[field], 0)
  const expected = sum(policies, 'premium')
  const originalPaid = sum(claims, 'paid')
  const controls = root.querySelectorAll('[data-join]')
  function render(strategy) {
    const grouped = strategy === 'grouped'
    const payments = new Map()
    for (const claim of claims) {
      if (!payments.has(key(claim))) payments.set(key(claim), [])
      const amounts = payments.get(key(claim))
      if (grouped) amounts[0] = (amounts[0] || 0) + claim.paid
      else amounts.push(claim.paid)
    }
    // A left join keeps A-102 even though no claim has that source and ID.
    const rows = policies.flatMap(p =>
      (payments.get(key(p)) || [0]).map((paid, i) => ({...p, paid, repeated:i > 0})))
    const premium = sum(rows, 'premium')
    const paid = sum(rows, 'paid')
    const extra = rows.find(row => row.repeated)
    const many = policies.find(p => claims.filter(c => key(c) === key(p)).length > 1)
    const renderRow = (label, value, payout, repeated = false) => {
      const tr = document.createElement('tr')
      if (repeated) tr.className = 'policy-extra'
      for (const [i, text] of [label, money(value), money(payout)].entries()) {
        const cell = document.createElement(i === 0 ? 'th' : 'td')
        if (i === 0) cell.scope = 'row'
        cell.textContent = text
        tr.append(cell)
      }
      return tr
    }
    find('tbody').replaceChildren(...rows.map(r => renderRow(key(r), r.premium, r.paid, r.repeated)))
    find('tfoot').replaceChildren(renderRow('Total', premium, paid))
    find('.policy-view').dataset.joinState = strategy
    find('.policy-total').textContent = money(premium)
    find('.policy-result').textContent = premium === expected && paid === originalPaid
      ? 'Totals match' : money(premium - expected) + ' too high'
    find('.policy-reason').textContent = extra
      ? 'Policy ' + key(extra) + ' appears twice, once per claim. Its ' + money(extra.premium) + ' premium is counted twice.'
      : 'The two claims for ' + key(many) + ' now total ' + money(payments.get(key(many))[0]) +
        ' on one row. The policy with no claims still counts.'
    for (const btn of controls) btn.setAttribute('aria-pressed', String(btn.dataset.join === strategy))
  }
  for (const btn of controls) btn.addEventListener('click', () => render(btn.dataset.join))
  render('direct')
  find('.policy-controls').hidden = false
})()
