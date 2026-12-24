// The build appends local file entries. setupAudio runs only after the
// album has been authenticated and opened.
const sounds = {}
const tracks = new Map()
let context
let ready = false
let pendingEffect
let musicGain
let effect
let enabled = false
let reading = false

function source(buffer, volume) {
  const node = context.createBufferSource()
  node.buffer = buffer
  const gain = context.createGain()
  gain.gain.value = volume
  node.connect(gain).connect(context.destination)
  return { node, gain }
}

async function load(cue, url) {
  const response = await fetch(url)
  if (!response.ok) return
  const buffer = await context.decodeAudioData(await response.arrayBuffer())
  tracks.set(cue, buffer)
  if (cue === 'music') startMusic()
}

function startMusic() {
  if (!ready || musicGain || !tracks.has('music')) return
  // Loop the decoded samples, including the tail mixed into the first bar.
  const { node, gain } = source(tracks.get('music'), 0)
  musicGain = gain.gain
  node.loop = true
  node.start()
  mix()
}

function mix() {
  musicGain?.setTargetAtTime(reading ? 0.13 : 0.34, context.currentTime, 0.24)
}

function stopEffect() {
  pendingEffect = null
  effect?.stop()
  effect = null
}

export function playEffect(cue, letter) {
  stopEffect()
  if (letter !== reading) {
    reading = letter
    mix()
  }
  if (!enabled || document.hidden || !tracks.has(cue)) return
  // The key or tap that unlocks audio may also turn the first page.
  // Allow for the asynchronous resume, never for a late download.
  if (!ready || context.state !== 'running') {
    pendingEffect = { cue, time: performance.now() }
    return
  }
  play(cue)
}

function play(cue) {
  effect = source(tracks.get(cue), cue === 'key' ? 0.29 : 0.21).node
  effect.start()
}

export function setupAudio() {
  if (!Object.keys(sounds).length || !window.AudioContext) return

  const toggle = document.createElement('button')
  toggle.className = 'sound'
  toggle.setAttribute('aria-label', 'Ton')
  toggle.innerHTML = `<svg aria-hidden="true" viewBox="0 0 24 24">
    <path d="M3 9h4l5-4v14l-5-4H3Z"/>
    <path class="waves" d="M15 8q4 4 0 8m3-11q7 7 0 14"/>
    <path class="quiet" d="m16 10 5 5m0-5-5 5"/>
  </svg>`

  function indicate(on) {
    enabled = on
    toggle.setAttribute('aria-pressed', String(on))
    toggle.title = on ? 'Ton ausschalten' : 'Ton einschalten'
  }

  const gestures = ['pointerdown', 'pointerup', 'touchend', 'click', 'keydown']

  function activate(event) {
    // Muting must never be treated as permission to start.
    if (!enabled || !event.isTrusted || toggle.contains(event.target)) return
    if (!ready || context.state !== 'running') sync()
  }

  async function preload() {
    // A blocked resume can stay pending indefinitely. Decode independently.
    await Promise.allSettled(Object.entries(sounds).map(([cue, url]) => load(cue, url)))
    if (tracks.size) return
    indicate(false)
    toggle.remove()
    document.removeEventListener('visibilitychange', sync)
    for (const gesture of gestures) document.removeEventListener(gesture, activate, true)
    await context.close()
  }

  async function sync() {
    if (!enabled || document.hidden) {
      ready = false
      stopEffect()
      context?.suspend().catch(() => {})
      return
    }
    try {
      if (!context) {
        context = new AudioContext()
        preload()
      }
      await context.resume()
    } catch {
      // Keep the user's preference and retry within the next native gesture.
      return
    }
    if (!enabled || document.hidden || context.state !== 'running') return
    ready = true
    startMusic()
    if (pendingEffect && performance.now() - pendingEffect.time < 100) play(pendingEffect.cue)
    pendingEffect = null
  }

  // Remember only an explicit mute, scoped to this tab, including reloads.
  const mutedKey = 'royal-invitation-muted'
  let muted = false
  try {
    muted = sessionStorage.getItem(mutedKey) === '1'
  } catch {
    // Storage is optional.
  }
  indicate(!muted)
  toggle.onclick = () => {
    indicate(!enabled)
    sync()
    try {
      if (enabled) sessionStorage.removeItem(mutedKey)
      else sessionStorage.setItem(mutedKey, '1')
    } catch {
      // In-memory controls still work with storage disabled.
    }
  }
  for (const gesture of gestures) document.addEventListener(gesture, activate, true)
  document.addEventListener('visibilitychange', sync)
  document.body.prepend(toggle)
  sync()
}
