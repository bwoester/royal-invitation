const header = new TextEncoder().encode('RIA1')

// Nothing reaches the renderer until the entire package has authenticated.
export async function loadStory(fragment) {
  if (!/^#[A-Za-z0-9_-]{42}[AEIMQUYcgkosw048]$/.test(fragment)) return null
  const encoded = fragment.slice(1).replaceAll('-', '+').replaceAll('_', '/')
  const bytes = Uint8Array.from(atob(encoded + '='), (c) => c.charCodeAt(0))
  const key = await crypto.subtle.importKey('raw', bytes, 'AES-GCM', false, ['decrypt'])
  const response = await fetch('./album.bin', { cache: 'no-store', redirect: 'error' })
  if (!response.ok) return null
  const data = new Uint8Array(await response.arrayBuffer())
  if (!header.every((b, i) => data[i] === b)) return null

  const clear = await crypto.subtle.decrypt(
    { name: 'AES-GCM', iv: data.subarray(4, 16), additionalData: header, tagLength: 128 },
    key,
    data.subarray(16),
  )
  const { scenes, images } = JSON.parse(new TextDecoder('utf-8', { fatal: true }).decode(clear))
  if (!Array.isArray(scenes) || !scenes.length) return null
  for (const scene of scenes) {
    for (const entry of [scene, ...(scene.photos ?? [])]) {
      if (!entry.image) continue
      const src = images[entry.image.file]
      if (typeof src !== 'string' || !/^data:image\/(png|jpeg|webp);base64,/.test(src)) return null
      entry.image.src = src
    }
  }
  return scenes
}
