// Mantiene cargada la parcela vacía. Sólo toca RUN al arrancar una placa en pausa.
const mc = require('minecraft-protocol')
const version = '1.20.4'
const { lever, redstone_lamp: lamp } = require('minecraft-data')(version).blocksByName
const client = mc.createClient({ host: '127.0.0.1', port: 25565,
  username: 'RV32Pong', auth: 'offline', version })
const run = { x: 15106, y: 79, z: 12 }
let atPanel = false, powered, running = false, io = false, compiling = false
let started = false, changes = 0, last = 0
const command = command => client.write('chat_command', {
  command, timestamp: BigInt(Date.now()), salt: 0n, argumentSignatures: [],
  messageCount: 0, acknowledged: Buffer.alloc(3)
})
client.on('end', reason => { console.log('Fin', reason); process.exit(0) })
client.on('error', console.error)
client.on('system_chat', p => console.log(JSON.stringify(p.content).slice(0, 300)))
client.on('position', p => {
  client.write('teleport_confirm', { teleportId: p.teleportId })
  console.log('Posición', p.x, p.y, p.z)
  atPanel = Math.abs(p.x - run.x) < 1 && p.y === 79 && p.z === 9.5
  if (!atPanel && !started) setTimeout(() => command('tp 15106.5 79 9.5'), 650)
})
// Las secciones uniformes de MCHPRS incluyen un long de relleno.
// Leer el largo real de cada contenedor, incluso cuando bits = 0.
function readBlock(data, run) {
  let pos = 0
  function variable() {
    let n = 0
    for (let shift = 0; shift < 35; shift += 7) {
      const byte = data.readUInt8(pos++)
      n |= (byte & 127) << shift
      if (byte < 128) return n
    }
    throw Error('VarInt inválido')
  }
  function container(max, index) {
    const bits = data.readUInt8(pos++)
    const palette = bits > max ? null : Array.from({ length: bits ? variable() : 1 }, variable)
    const count = variable()
    const start = pos
    pos += count * 8
    if (index === undefined) return
    if (!bits) return palette[0]
    const per = Math.floor(64 / bits)
    const value = data.readBigUInt64BE(start + Math.floor(index / per) * 8)
    const id = Number((value >> BigInt(index % per * bits)) & BigInt((1 << bits) - 1))
    return palette ? palette[id] : id
  }
  for (let y = 0; y < 384; y += 16) {
    pos += 2
    if (run.y < y + 16) return container(8, ((run.y - y) << 8) + ((run.z & 15) << 4) + (run.x & 15))
    container(8)
    container(3)
  }
}
// Leer las cuatro lámparas de cada píxel del rótulo en los chunks recibidos.
const title = BigInt(require('./apertura.json')[0].pantalla)
const checked = new Set()
let errors = 0
client.on('map_chunk', p => {
  if (p.z !== 5 || checked.size === 520) return
  for (let col = 19; col < 45; col++) {
    for (let row = 0; row < 5; row++) {
      for (let k = 0; k < 4; k++) {
        const x = 15159 - 2 * col + (k & 1)
        if ((x >> 4) !== p.x) continue
        const y = 121 - 2 * row + (k >> 1)
        const state = readBlock(p.chunkData, {x, y, z: 88})
        const lit = (title >> BigInt(64 * row + col)) & 1n
        if (state !== (lit ? lamp.minStateId : lamp.maxStateId)) errors++
        checked.add(x * 384 + y)
      }
    }
  }
  if (checked.size === 520) console.log('Rótulo PONG, 520 lámparas, diferencias', errors)
})
client.on('map_chunk', p => {
  if (p.x !== (run.x >> 4) || p.z !== 0) return
  const state = readBlock(p.chunkData, run)
  if (!Number.isInteger(state) || state < lever.minStateId || state > lever.maxStateId) {
    return console.error('No se encontró RUN', state)
  }
  powered = (state - lever.minStateId) % 2 === 0
  console.log('RUN inicial', powered)
})
client.on('scoreboard_score', p => {
  console.log(p.itemName)
  if (p.itemName.includes('Running')) running = true
  if (p.itemName.includes('io only')) io = true
})
function change(x, y, z, type) {
  if (x === run.x && y === run.y && z === run.z) console.log('RUN', type)
  if (z === 88 && x >= 15032 && x <= 15160 && type >= lamp.minStateId && type <= lamp.maxStateId) {
    changes++
    if (changes === 1 || Date.now() - last > 30000) {
      console.log('Cambios de lámparas', changes, x, y, z)
      last = Date.now()
    }
  }
}
client.on('block_change', ({ location: p, type }) => change(p.x, p.y, p.z, type))
client.on('multi_block_change', ({ chunkCoordinates: c, records }) => {
  for (const r of records) change(c.x*16 + (r>>8 & 15), c.y*16 + (r & 15),
    c.z*16 + (r>>4 & 15), r>>>12)
})
const setup = setInterval(() => {
  if (!atPanel || powered === undefined) return
  if (!running && !compiling) {
    compiling = true
    command('rp compile --io-only')
  } else if (running && io) {
    clearInterval(setup)
    started = true
    command('rtps 200000')
    if (!powered) client.write('block_place', {
      hand: 0, location: run, direction: 1, cursorX: 0.5, cursorY: 0.5,
      cursorZ: 0.5, insideBlock: false, sequence: 1
    })
    // Dejar libre el balcón.
    setTimeout(() => command('tp 15081.5 79 7.5'), 900)
  }
}, 500)
