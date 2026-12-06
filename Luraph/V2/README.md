# Luraph v2 reference

Readable handlers from the [VTILServer v2 sample](https://github.com/VTILServer/Luraph/blob/main/v2.lua). These eight opcode numbers describe this sample, not every v2 output. The sample only contains these eight dispatched handlers, so this is not a complete opcode set for all possible scripts.

- `luraph-handlers.lua` — readable handler rewrite.
- `opcodes.lua` — sample-specific opcode names.
- `disassembler.lua` — formats already-decoded instruction tables; it does not parse bytecode or obfuscated Lua.
- `tests.lua` — basic smoke tests. Run `lua tests.lua` from this directory; no output means the assertions passed.
- `bytecode-format.md` — limited notes and unresolved areas.

## Interface

`dofile("luraph-handlers.lua").new(state)` returns functions indexed from 0 to 7. Call each with an instruction table containing the appropriate `A`, `B`, `C`, `Bx`, or `sBx` fields. The caller manages the VM loop and program counter. `RETURN` signals termination by returning `true` and optionally a values table.

State needs `registers`, `constants`, `environment`, `pc`, `stackTop`, and `openCaptures`. Constants use `{value = ...}`. Registers and constants are zero-indexed. Each group in `openCaptures` contains capture records `{values = table, index = key}`. The RETURN handler follows the sample's value-equality-based capture closing behavior, which is unusual and may close captures holding equal values.

The rewrite has smoke tests, but has not yet been differentially tested against the original v2 handler bodies. It is not a complete VM or deobfuscator.
