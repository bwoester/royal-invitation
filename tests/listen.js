// Observe the actual buffers played by the browser, including their source URLs.
window.played = []
window.decoded = []
const bytes = Response.prototype.arrayBuffer
Response.prototype.arrayBuffer = async function () {
  const data = await bytes.call(this)
  data.file = this.url.split('/').pop()
  return data
}
const decode = AudioContext.prototype.decodeAudioData
AudioContext.prototype.decodeAudioData = async function (data) {
  const buffer = await decode.call(this, data)
  buffer.file = data.file
  decoded.push(buffer)
  return buffer
}
const start = AudioBufferSourceNode.prototype.start
AudioBufferSourceNode.prototype.start = function (...args) {
  this.initialGain = this.output.gain.value
  start.apply(this, args)
  played.push(this)
}
const stop = AudioBufferSourceNode.prototype.stop
AudioBufferSourceNode.prototype.stop = function (...args) {
  stop.apply(this, args)
  this.stopped = true
}

// Tap the mixed signal without replacing the browser's audio destination.
const connect = AudioNode.prototype.connect
AudioNode.prototype.connect = function (destination, ...args) {
  if (destination === this.context.destination && this instanceof GainNode) {
    window.meter ??= this.context.createAnalyser()
    connect.call(this, meter)
  }
  if (this instanceof AudioBufferSourceNode) this.output = destination
  return connect.call(this, destination, ...args)
}
window.audible = () => {
  const values = new Float32Array(meter.fftSize)
  meter.getFloatTimeDomainData(values)
  return values.some(value => Math.abs(value) > 0.001)
}
