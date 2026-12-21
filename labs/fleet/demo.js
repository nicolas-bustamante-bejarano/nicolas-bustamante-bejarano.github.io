;(() => {
  const root = document.querySelector('.fleet#demo')
  if (!root) return
  const find = str => root.querySelector(str)
  // Rows in this tiny fixture are already normalized to New York local time.
  const january = [
    ['2026-01-08 08:30:00', 1400],
    ['2026-01-08 08:30:00', 1400],
    ['2026-01-22 17:15:00', 2000]
  ]
  const data = {
    valid: {trips: january, release: 'Mar 11', cpiTenths: 3193},
    invalid: {trips: [...january.slice(0, 2), ['2026-02-01 00:10:00', 2200]], release: 'Apr 10', cpiTenths: 3194}
  }
  // CPI observation month is fixed at January for all three example releases.
  let state = {trips: january, releases: new Map([['Feb 12', 3191]])}
  const money = cents => '$' + (cents / 100).toFixed(cents % 100 ? 2 : 0)
  function renderRows(body, pairs) {
    body.replaceChildren(...pairs.map(pair => {
      const row = document.createElement('tr')
      for (const item of pair) {
        const cell = document.createElement('td')
        cell.textContent = item
        row.append(cell)
      }
      return row
    }))
  }
  function load(batch) {
    const {trips, release, cpiTenths} = batch
    const previous = state.releases.get(release)
    const accepted = trips.length === 3 && trips.every(([time]) => time.startsWith('2026-01-'))
      && (previous === undefined || previous === cpiTenths)
    // Calculate the next state in full before replacing the current state.
    if (accepted) {
      state = {trips: trips.slice(), releases: new Map(state.releases).set(release, cpiTenths)}
      const cents = state.trips.reduce((sum, row) => sum + row[1], 0)
      find('#fleet-sum').textContent = state.trips.length + ' trips · ' + money(cents)
      find('#fleet-count').textContent = state.releases.size + ' releases'
      renderRows(find('#fleet-trips'), state.trips.map(([time, fare]) =>
        ['Jan ' + Number(time.slice(8, 10)) + ', ' + time.slice(11, 16), money(fare)]))
      renderRows(find('#fleet-history'), [...state.releases].map(([date, tenths]) =>
        [date, (tenths / 10).toFixed(1)]))
    }
    find('.fleet-results').dataset.outcome = accepted ? 'ok' : 'bad'
    find('#fleet-state').textContent = accepted ? 'Reloaded' : 'Rejected'
    find('#fleet-reason').textContent = !accepted
      ? 'A Feb 1 pickup failed the January check. Neither table changed.'
      : previous === undefined
        ? 'Both $14 trips survived. The fare total stayed at $48 and the March revision was added.'
        : 'Same inputs, same $48 total. The March release was already on file.'
  }
  for (const button of root.querySelectorAll('[data-fleet-run]')) {
    button.addEventListener('click', () => load(data[button.dataset.fleetRun]))
  }
  find('.fleet-controls').hidden = false
})()
