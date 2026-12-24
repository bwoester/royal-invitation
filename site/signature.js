export function signature(text, handwriting) {
  const name = document.createElement('p')
  name.className = 'signature'
  name.textContent = text
  if (handwriting?.text !== text) return name

  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg')
  svg.setAttribute('viewBox', '0 0 386 68')
  svg.setAttribute('aria-hidden', 'true')
  let delay = 0
  for (const d of handwriting.strokes) {
    const path = document.createElementNS(svg.namespaceURI, 'path')
    path.setAttribute('d', d)
    path.setAttribute('pathLength', '1')
    const duration = Math.max(55, path.getTotalLength() * 1.65)
    path.style.animationDelay = 'calc(var(--entrance, 0s) + 4s + ' + delay + 'ms)'
    path.style.animationDuration = duration + 'ms'
    delay += duration
    svg.append(path)
  }
  const accessible = document.createElement('span')
  accessible.textContent = text
  name.replaceChildren(accessible, svg)
  return name
}
