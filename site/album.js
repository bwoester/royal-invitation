import { setupAudio, playEffect } from './audio.js'
import { signature } from './signature.js'
import { loadStory } from './content.js'

const main = document.querySelector('main')
let scenes
let state
const reduced = matchMedia('(prefers-reduced-motion: reduce)')

function element(tag, classes, text) {
  const node = document.createElement(tag)
  node.className = classes
  if (text) node.textContent = text
  return node
}

function button(text, classes, action) {
  const node = element('button', classes, text)
  node.onclick = () => {
    if (node.isConnected && !node.closest('[inert]')) action()
  }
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
  const control = button('', 'hotspot ' + icon, () => advance(icon === 'key' ? 'key' : undefined))
  control.setAttribute('aria-label', label)
  control.style.left = position[0] + '%'
  control.style.top = position[1] + '%'
  return control
}

function advance(cue) {
  navigate({ index: (state.index + 1) % scenes.length }, cue)
}

function navigate(next, cue) {
  next.step = (state.step ?? 0) + 1
  history.pushState(next, '')
  render(next, cue)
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
    const envelope = element('div', 'envelope')
    const reveal = element('button', 'reverse')
    reveal.setAttribute('aria-label', scene.prompt)
    // Mobile browsers can redirect a near miss to the closest button. Test
    // the original pointer location, before click coordinates are adjusted.
    let onWax = true
    reveal.onpointerdown = ({ clientX, clientY }) => {
      onWax = document.elementFromPoint(clientX, clientY) === reveal
    }
    reveal.onclick = (event) => {
      if (state.revealed || !reveal.isConnected || (event.detail && !onWax)) return
      navigate({ ...state, revealed: true })
    }
    envelope.append(element('div', 'flap'), reveal, element('span', 'prompt', scene.prompt))
    page.append(frame(envelope))
  }
  page.append(element('small', 'counter', index + 1 + ' / ' + scene.photos.length))
}

function route(path) {
  function svg(tag, attributes = {}) {
    const node = document.createElementNS('http://www.w3.org/2000/svg', tag)
    for (const [name, value] of Object.entries(attributes)) node.setAttribute(name, value)
    return node
  }

  // Draw the mask along the exact same curve, leaving the painted dots intact.
  const drawing = svg('svg', {
    viewBox: '0 0 100 100',
    preserveAspectRatio: 'none',
    'aria-hidden': true,
  })
  const id = 'trail-' + state.step
  const mask = svg('mask', { id, maskUnits: 'userSpaceOnUse', x: 0, y: 0, width: 100, height: 100 })
  mask.append(svg('path', { d: path, pathLength: 1, class: 'pen' }))
  drawing.append(mask, svg('path', { d: path, mask: 'url(#' + id + ')' }))
  return drawing
}

function map(page, scene) {
  page.append(element('p', 'riddle', scene.text))
  const map = element('span', 'landscape')
  map.append(picture(scene.image))
  for (const side of ['left', 'middle', 'right']) {
    const panel = element('span', 'panel ' + side)
    panel.setAttribute('aria-hidden', 'true')
    panel.append(picture(scene.image))
    map.append(panel)
  }
  map.append(element('span', 'ribbon'))
  if (!state.open) {
    const fold = button('', 'fold', () => navigate({ ...state, open: true }))
    fold.setAttribute('aria-label', scene.fold)
    map.setAttribute('aria-hidden', 'true')
    fold.append(map, element('span', '', scene.fold))
    page.append(fold)
    return
  }
  if (scene.route) map.append(route(scene.route))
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

// Only the new sheet participates in navigation. Old paper is purely visual,
// and can be discarded immediately on another action or a motion preference change.
function discardAfter(node, animationName) {
  node.inert = true
  const animation = node.getAnimations().find((a) => a.animationName === animationName)
  if (animation)
    animation.finished.then(
      () => node.remove(),
      () => node.remove(),
    )
  else node.remove()
}

function showPage(page, previous, next) {
  const sheet = element('div', 'sheet')
  sheet.append(page)
  const old = main.firstElementChild
  const animate = previous && !reduced.matches
  const turn = animate && previous.index !== next.index
  const opening = animate && !turn && next.revealed && !previous.revealed

  if (animate) main.querySelector('.previous')?.remove()
  if (opening) {
    // Animate the original wax and flap. The photograph is already mounted
    // underneath, so finishing or interrupting the opening needs no callback.
    page.classList.add('revealing')
    main.prepend(sheet)
    old.className = 'sheet previous unsealing'
    discardAfter(old, 'release')
    return
  }

  if (turn) {
    const back = (next.step ?? 0) < (previous.step ?? 0)
    // Keep the outgoing page at its current reading position when returning to the top.
    const scroll = window.scrollY
    old.className = 'sheet'
    // Flush the old animation before a rapid reversal reuses its name.
    old.getAnimations()
    old.style.top = -scroll + 'px'
    main.prepend(sheet)
    sheet.style.setProperty('--entrance', 'var(--turn-time)')
    sheet.classList.add(back ? 'returning' : 'underneath')
    old.classList.add('previous', back ? 'underneath' : 'leaving')
    discardAfter(old, back ? 'shade' : 'turn')
  } else {
    if (animate && next.open && !previous.open) page.classList.add('unfolding')
    const changingPhoto =
      animate && next.revealed && previous.revealed && next.photo !== previous.photo
    const print = changingPhoto && old.querySelector('.mount:not(.departing)')
    if (print) {
      // Keep paper under the print throughout the swap, even for unlike aspect ratios.
      print.style.top = print.offsetTop - window.scrollY + 'px'
      print.classList.add('departing')
      page.append(print)
      page.classList.add(
        (next.photo ?? 0) > (previous.photo ?? 0) ? 'next-photo' : 'previous-photo',
      )
    }
    main.replaceChildren(sheet)
    if (print) discardAfter(print, 'slide-away')
  }
}

function render(next, cue) {
  const previous = state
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
  showPage(page, previous, next)
  // History, gestures and keyboard all pass through this transition.
  if (previous) {
    if (previous.index !== next.index) cue ??= 'page'
    else if (next.revealed && !previous.revealed) cue = 'seal'
    else if (next.open && !previous.open) cue = 'fold'
  }
  playEffect(cue, scene.type === 'letter')
  title.focus({ preventScroll: true })
  const openingInPlace =
    previous?.index === next.index &&
    ((next.open && !previous.open) || (next.revealed && !previous.revealed))
  if (!openingInPlace) window.scrollTo(0, 0)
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
    render(event.state ?? { index: 0 })
  }
  window.onkeydown = (event) => {
    if (event.altKey || event.ctrlKey || event.metaKey || event.target.matches('input')) return
    if (event.repeat) return
    const active = main.firstElementChild
    if (event.key === 'ArrowLeft') active.querySelector('.back')?.click()
    if (event.key === 'ArrowRight')
      active.querySelector('.primary:not(.share),.reverse,.fold,.hotspot')?.click()
  }
}

// Keep the neutral cover on any error, without logging sensitive details.
await startAlbum().catch(() => {})
