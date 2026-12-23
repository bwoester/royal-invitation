// The build appends local file entries to this module. No source is loaded
// until the listener explicitly opts in.
const sounds = {}
const tracks = new Map()
let enabled = false

function play(track) {
  track.currentTime = 0
  track.play().catch(() => {
    // A media failure must never interrupt reading or navigation.
  })
}

export function playEffect(cue) {
  if (enabled && tracks.has(cue)) play(tracks.get(cue))
}

export function setupAudio() {
  if (!Object.keys(sounds).length) return

  const toggle = document.createElement('button')
  toggle.className = 'sound'
  toggle.setAttribute('aria-label', 'Ton')
  toggle.setAttribute('aria-pressed', 'false')
  toggle.textContent = '♫'
  toggle.onclick = () => {
    enabled = !enabled
    toggle.setAttribute('aria-pressed', String(enabled))
    if (!enabled) {
      for (const track of tracks.values()) track.pause()
      return
    }

    if (!tracks.size) {
      for (const [cue, url] of Object.entries(sounds)) {
        const track = new Audio(url)
        track.loop = cue === 'music'
        track.volume = track.loop ? 0.3 : 0.6
        track.onerror = () => {
          tracks.delete(cue)
          if (!tracks.size) toggle.remove()
        }
        tracks.set(cue, track)
      }
    }
    const music = tracks.get('music')
    if (music) music.play().catch(() => {})
  }
  document.body.prepend(toggle)
}
