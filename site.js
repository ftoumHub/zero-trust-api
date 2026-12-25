// Une page se lit écran par écran : un onglet, ou une partie de schéma, à la fois. Sans JavaScript, tout reste affiché à la suite.
const panels = [...document.querySelectorAll('.panel')]
const tabs = [...document.querySelectorAll('.tabs a')]
const [prev, next] = document.querySelectorAll('.pager a')
const stops = panels.flatMap((panel) => {
  const parts = [...panel.querySelectorAll('.part')]
  return parts.length ? parts : [panel]
})
const outside = prev && [prev, next].map((a) => ({ href: a.getAttribute('href'), text: a.lastElementChild.textContent }))

function name(stop) {
  const title = stop.closest('.panel').querySelector('h2').textContent
  return stop.dataset.label ? `${title}, ${stop.dataset.label.toLowerCase()}` : title
}

function show() {
  const target = document.getElementById(decodeURIComponent(location.hash.slice(1))) ?? panels[0]
  const panel = target.closest('.panel') ?? panels[0]
  const at = Math.max(0, stops.indexOf(target) >= 0 ? stops.indexOf(target) : stops.findIndex((s) => panel.contains(s)))
  panels.forEach((p) => (p.hidden = p !== panel))
  stops.forEach((s) => s.matches('.part') && (s.hidden = s !== stops[at]))
  tabs.forEach((t) => (t.hash.slice(1) === panel.id ? t.setAttribute('aria-current', 'true') : t.removeAttribute('aria-current')))
  tabs.find((t) => t.hasAttribute('aria-current'))?.scrollIntoView({ block: 'nearest', inline: 'nearest' })
  for (const [link, step, away] of [[prev, -1, outside[0]], [next, 1, outside[1]]]) {
    const stop = stops[at + step]
    link.href = stop ? `#${stop.id}` : away.href
    link.lastElementChild.textContent = stop ? name(stop) : away.text
  }
  scrollTo(0, 0)
}

if (panels.length) {
  document.documentElement.classList.add('paged')
  addEventListener('hashchange', show)
  show()
  addEventListener('keydown', (e) => {
    if (e.altKey || e.ctrlKey || e.metaKey || e.shiftKey || e.target.closest('pre, .table, .tabs')) return
    if (e.key === 'ArrowLeft') prev.click()
    if (e.key === 'ArrowRight') next.click()
  })
}

const menu = document.querySelector('.menu')
addEventListener('click', (e) => menu.contains(e.target) || (menu.open = false))
addEventListener('keydown', (e) => e.key === 'Escape' && (menu.open = false))
