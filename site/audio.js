// The build appends local file entries. Only a deliberate click creates
// an audio context or requests any of the files.
const sounds = {}
const tracks = new Map()
let context
let requested = false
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
  if (!enabled || document.hidden || musicGain || !tracks.has('music')) return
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
  effect?.stop()
  effect = null
}

export function playEffect(cue, letter) {
  stopEffect()
  if (letter !== reading) {
    reading = letter
    mix()
  }
  // Never queue a sound for a movement that has already started.
  if (!enabled || document.hidden || context.state !== 'running' || !tracks.has(cue)) return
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

  async function sync() {
    try {
      if (!enabled || document.hidden) {
        stopEffect()
        await context?.suspend()
        return
      }
      context ??= new AudioContext()
      await context.resume()
      if (!enabled || document.hidden) return
      if (requested) {
        startMusic()
        return
      }
      requested = true
      // A missing file must not silence the other tracks.
      await Promise.allSettled(Object.entries(sounds).map(([cue, url]) => load(cue, url)))
      if (!tracks.size) {
        indicate(false)
        toggle.remove()
        document.removeEventListener('visibilitychange', sync)
        await context.close()
      }
    } catch {
      indicate(false)
    }
  }

  indicate(false)
  toggle.onclick = () => {
    indicate(!enabled)
    sync()
  }
  document.addEventListener('visibilitychange', sync)
  document.body.prepend(toggle)
}
