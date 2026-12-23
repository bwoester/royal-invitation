import { setupAudio, playEffect } from './audio.js'
import { signature } from './signature.js'
import { loadStory } from './content.js'

const main = document.querySelector('main')
let scenes
let state

function element(tag, classes, text) {
  const node = document.createElement(tag)
  node.className = classes
  if (text) node.textContent = text
  return node
}

function button(text, classes, action) {
  const node = element('button', classes, text)
  node.onclick = () => action()
  return node
}

function picture({ src, alt, focus = [50, 50] }) {
  const img = element('img', 'illustration')
  img.src = src
  img.alt = alt
  img.style.objectPosition = focus.join('% ') + '%'
  img.style.transformOrigin = img.style.objectPosition
  return img
}

function frame(content) {
  const mount = element('div', 'mount')
  mount.append(content)
  for (const corner of ['tl', 'tr', 'bl', 'br']) mount.append(element('i', corner))
  return mount
}

function hotspot({ icon, label, position }) {
  const control = button('', 'hotspot ' + icon, () => advance(icon === 'key' ? 'key' : 'page'))
  control.setAttribute('aria-label', label)
  control.style.left = position[0] + '%'
  control.style.top = position[1] + '%'
  return control
}

function advance(cue = 'page') {
  navigate({ index: (state.index + 1) % scenes.length }, cue)
}

function navigate(next, cue = 'page') {
  playEffect(cue)
  history.pushState(next, '')
  render(next)
}

function nextButton(label, action = advance) {
  return button(label, 'primary', action)
}

function memories(page, scene) {
  const index = state.photo ?? 0
  const photo = scene.photos[index]
  const last = index === scene.photos.length - 1
  const label = element('h2', '', photo.label)
  page.append(label)
  if (state.revealed || index > 0) {
    const mount = frame(picture(photo.image))
    const nextPhoto = () => navigate({ ...state, photo: index + 1 })
    if (scene.photos.length > 1) {
      let start
      mount.onpointerdown = (event) => {
        if (!event.isPrimary || event.pointerType === 'mouse') return
        start = event
        mount.setPointerCapture(event.pointerId)
      }
      mount.onpointercancel = () => {
        start = null
      }
      mount.onpointerup = (event) => {
        if (start?.pointerId !== event.pointerId) return
        const dx = event.clientX - start.clientX
        const dy = event.clientY - start.clientY
        start = null
        if (Math.abs(dx) < Math.max(40, Math.abs(dy) * 1.5)) return
        if (dx < 0 && !last) nextPhoto()
        if (dx > 0 && index > 0) history.back()
      }
    }
    page.append(
      mount,
      element('p', 'story', photo.text),
      last ? nextButton(scene.next) : nextButton(scene.more, nextPhoto),
    )
  } else {
    const reveal = button(scene.prompt, 'reverse', () =>
      navigate({ ...state, revealed: true }, 'seal'),
    )
    page.append(frame(reveal))
  }
  page.append(element('small', 'counter', index + 1 + ' / ' + scene.photos.length))
}

function map(page, scene) {
  page.append(element('p', 'riddle', scene.text))
  const map = element('span', 'landscape')
  map.append(picture(scene.image))
  if (scene.route) {
    const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg')
    svg.setAttribute('viewBox', '0 0 100 100')
    svg.setAttribute('preserveAspectRatio', 'none')
    const line = document.createElementNS(svg.namespaceURI, 'path')
    line.setAttribute('d', scene.route)
    svg.append(line)
    map.append(svg)
  }
  if (!state.open) {
    const fold = button('', 'fold', () => navigate({ ...state, open: true }))
    fold.setAttribute('aria-label', scene.fold)
    map.setAttribute('aria-hidden', 'true')
    fold.append(map, element('span', '', scene.fold))
    page.append(fold)
    return
  }
  map.classList.add('open')
  page.append(map)
  if (scene.object) {
    const target = hotspot(scene.object)
    map.append(target)
    const hint = element('div', 'hint')
    hint.setAttribute('role', 'status')
    page.append(
      button('Tipp', 'link', () => {
        hint.textContent = scene.hint
        target.classList.add('highlight')
      }),
      button(scene.next, 'link', advance),
      hint,
    )
  } else page.append(nextButton(scene.next))
}

function tickets(page, scene) {
  page.append(picture(scene.image))
  const pair = element('div', 'pair')
  for (let i = 0; i < 2; i++) {
    const ticket = element('div', 'ticket')
    ticket.append(
      element('strong', '', scene.show),
      element('span', '', scene.genre),
      element('span', '', scene.place),
      element('span', '', scene.day),
    )
    pair.append(ticket)
  }
  if (scene.object) {
    // Anchor to the gap even if the two tickets wrap to different heights.
    const gap = element('div', 'gap')
    gap.append(hotspot(scene.object))
    pair.firstChild.after(gap)
  }
  page.append(pair, element('p', 'caption', scene.text))
  if (!scene.object) page.append(nextButton(scene.next))
}

async function share() {
  const url = location.href
  if (navigator.share) {
    try {
      await navigator.share({ title: document.title, url })
      return
    } catch (error) {
      if (error.name === 'AbortError') return
    }
  }
  const status = main.querySelector('[role=status]')
  try {
    await navigator.clipboard.writeText(url)
    status.textContent = 'Link kopiert!'
  } catch {
    const input = element('input', '')
    input.readOnly = true
    input.autocomplete = 'off'
    input.value = url
    input.setAttribute('aria-label', 'Link zum Kopieren')
    status.replaceChildren('Link zum Kopieren', input)
    input.select()
  }
}

const layouts = {
  memories,
  map,
  tickets,
  cover(page, scene) {
    const photo = element('div', 'photo-slot')
    photo.append(frame(picture(scene.image)))
    page.append(
      element('h2', '', scene.subtitle),
      element('div', 'panorama'),
      photo,
      element('p', 'caption', scene.caption),
      nextButton(scene.next),
    )
  },
  letter(page, scene) {
    page.append(
      element('p', 'story', scene.text),
      signature(scene.signature, scene.handwriting),
      nextButton(scene.next),
    )
  },
  photo(page, scene) {
    page.append(
      frame(picture(scene.image)),
      element('p', 'caption', scene.caption),
      element('p', 'story', scene.text),
      nextButton(scene.next),
    )
  },
  end(page, scene) {
    const list = element('ul', '')
    for (const stop of scene.plan) list.append(element('li', '', stop))
    const status = element('div', 'hint')
    status.setAttribute('role', 'status')
    page.append(
      list,
      frame(element('div', 'empty', scene.caption)),
      element('p', 'story', scene.text),
      element(
        'p',
        'notice',
        'Jeder mit dem vollständigen Link kann dieses Album öffnen. Teile ihn nur mit vertrauten Personen.',
      ),
      button('Album teilen', 'primary share', share),
      status,
      button(scene.next, 'link', advance),
    )
  },
}

function render(next) {
  state = next
  const scene = scenes[state.index]
  const page = element('article', scene.type)
  if (state.index || state.open || state.revealed || state.photo) {
    const back = button('‹', 'back', () => history.back())
    back.setAttribute('aria-label', 'Zurück')
    page.append(back)
  }
  const title = element('h1', '', scene.title)
  title.tabIndex = -1
  page.append(element('div', 'crest'), title)
  if (scene.image && !['map', 'cover', 'photo', 'tickets'].includes(scene.type)) {
    page.append(frame(picture(scene.image)))
  }
  layouts[scene.type](page, scene)
  const progress = element('div', 'progress')
  progress.setAttribute('role', 'img')
  progress.setAttribute('aria-label', 'Seite ' + (state.index + 1) + ' von ' + scenes.length)
  scenes.forEach((s, i) => progress.append(element('i', i === state.index ? 'current' : '')))
  page.append(progress)
  main.replaceChildren(page)
  title.focus({ preventScroll: true })
  window.scrollTo(0, 0)
}

const fragment = location.hash
window.addEventListener('hashchange', () => location.reload())

async function startAlbum() {
  scenes = await loadStory(fragment)
  if (location.hash !== fragment || !scenes) return

  history.scrollRestoration = 'manual'
  const start = history.state && scenes[history.state.index] ? history.state : { index: 0 }
  history.replaceState(start, '')
  render(start)
  setupAudio()
  window.onpopstate = (event) => {
    if (location.hash !== fragment) return
    playEffect('page')
    render(event.state ?? { index: 0 })
  }
  window.onkeydown = (event) => {
    if (event.altKey || event.ctrlKey || event.metaKey || event.target.matches('input')) return
    if (event.key === 'ArrowLeft') main.querySelector('.back')?.click()
    if (event.key === 'ArrowRight')
      main.querySelector('.primary:not(.share),.reverse,.fold,.hotspot')?.click()
  }
}

// Keep the neutral cover on any error, without logging sensitive details.
await startAlbum().catch(() => {})
