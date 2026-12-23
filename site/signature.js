// Each entry is one uninterrupted pen stroke, in writing order.
const strokes = [
  'M24 13 Q20 31 12 46',
  'M6 22 C9 -1 61 2 43 29 C36 40 20 48 7 44 Q3 41 13 38',
  'M40 39 C57 34 52 24 46 30 C34 43 44 52 58 34 L60 29 Q48 59 71 30 L65 45 Q89 14 79 38 Q74 49 91 37',
  'M64 19 l1 -2',
  'M103 32 C134 19 131 -4 121 8 C112 18 115 45 97 48 C92 43 99 39 106 42 C116 45 119 48 132 34 L134 29 Q123 56 144 36 C157 29 149 24 144 31 C135 44 144 51 157 36 C185 1 169 -12 157 44 C173 17 174 47 157 44 Q167 51 180 32 C203 -3 187 -7 179 36 Q175 55 193 30 Q180 60 205 30 L200 45 Q224 13 214 39 Q210 50 224 35',
  'M137 19 l1 -2',
  'M196 20 l1 -2',
  'M238 31 C235 22 217 40 224 44 Q229 47 238 30 C232 51 223 73 219 61 C216 52 243 45 251 29 Q255 24 253 30 C241 34 263 44 241 44 Q255 49 268 27 C287 -7 269 2 265 32 Q258 76 252 58 Q251 47 266 40 L278 29 C265 52 277 47 287 30 Q278 56 299 32 Q305 25 303 32 C298 22 282 60 310 36 C338 -1 320 -10 309 45 Q333 13 322 39 Q318 51 338 29 Q342 25 340 30 C325 35 350 43 329 44 Q337 50 351 37',
  'M258 29 Q266 27 276 28',
  'M359 43 C340 20 360 12 364 30 C382 5 390 25 359 43',
]

export function signature(text) {
  const name = document.createElement('p')
  name.className = 'signature'
  name.textContent = text
  if (text !== 'Dein Lieblingsfuchs') return name

  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg')
  svg.setAttribute('viewBox', '0 0 386 68')
  svg.setAttribute('aria-hidden', 'true')
  let delay = 350
  for (const d of strokes) {
    const path = document.createElementNS(svg.namespaceURI, 'path')
    path.setAttribute('d', d)
    path.setAttribute('pathLength', '1')
    const duration = Math.max(55, path.getTotalLength() * 1.65)
    path.style.animationDelay = delay + 'ms'
    path.style.animationDuration = duration + 'ms'
    delay += duration
    svg.append(path)
  }
  const accessible = document.createElement('span')
  accessible.textContent = text
  name.replaceChildren(accessible, svg)
  return name
}
