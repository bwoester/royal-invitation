// The renderer only receives decoded scene data. A future loader may
// authenticate and decrypt a package before returning this same structure.
export async function loadStory() {
  const response = await fetch('./story.json')
  if (!response.ok) throw new Error('Album nicht verfügbar')
  const scenes = await response.json()
  if (!scenes.length || new Set(scenes.map((s) => s.id)).size !== scenes.length) {
    throw new Error('Szenen fehlen oder IDs sind doppelt')
  }
  return scenes
}
