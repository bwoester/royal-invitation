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
    path.style.animationDelay = (4000 + delay) + 'ms'
    path.style.animationDuration = duration + 'ms'
    delay += duration
    svg.append(path)
  }
  const accessible = document.createElement('span')
  accessible.textContent = text
  name.replaceChildren(accessible, svg)
  return name
}

let observer

// Count the reading pause only while the signature is in view on the active page.
export function watchSignature(page) {
  observer?.disconnect()
  observer = null
  const svg = page.querySelector('.signature svg')
  if (!svg || !window.IntersectionObserver || matchMedia('(prefers-reduced-motion: reduce)').matches) return

  const paths = svg.querySelectorAll('path')
  function pause(paused) {
    for (const path of paths) path.style.animationPlayState = paused ? 'paused' : 'running'
  }
  pause(true)
  const watcher = new IntersectionObserver((entries) => {
    if (observer !== watcher) return
    pause(entries[entries.length - 1].intersectionRatio < 0.75)
  }, { threshold: 0.75 })
  observer = watcher

  // Wait for either direction of the page turn. A cancelled turn must not
  // start writing on an old sheet or prevent the new sheet from working.
  const entrance = page.parentElement.getAnimations().map(a => a.finished)
  Promise.allSettled(entrance).then(() => {
    if (observer === watcher) watcher.observe(svg)
  })
}
