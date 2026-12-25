// Counts a file with webcount.wasm and with the system's `wc`, and says how large the module is.
import { readFileSync } from 'node:fs'
import { gzipSync } from 'node:zlib'
import { execFileSync } from 'node:child_process'
const [wasm, file] = process.argv.slice(2), code = readFileSync(wasm), text = readFileSync(file)
const { module, instance: { exports: e } } = await WebAssembly.instantiate(code, {})
e.__wasm_call_ctors?.()
const at = e.blood_alloc(text.length, 16) >>> 0
if (!at) throw new Error('no memory')
new Uint8Array(e.memory.buffer).set(text, at)
const ours = [0, 1, 2].map((what) => e.webcount(at, text.length, what) >>> 0)
const usual = execFileSync('wc', [file], { env: { LC_ALL: 'C', PATH: '/usr/bin' } }).toString().trim().split(/\s+/).slice(0, 3).map(Number)
console.log({ ours, usual, bytes: code.length, gzip: gzipSync(code, { level: 9 }).length, imports: WebAssembly.Module.imports(module).length })
process.exit(ours.join() === usual.join() ? 0 : 1)
