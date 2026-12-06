# Luraph v3 reference

Readable handlers based on the [VTILServer v3 sample](https://github.com/VTILServer/Luraph/blob/main/v3.lua). The ten opcode numbers are specific to that sample, not a complete set for every v3 script.

- `luraph-handlers.lua` — readable handler rewrite.
- `opcodes.lua` — sample-specific opcode names.
- `disassembler.lua` — formats already-decoded instruction tables; it does not parse bytecode or obfuscated Lua.
- `tests.lua` — basic smoke tests; run `lua tests.lua` from this directory. No output means they passed.
- `bytecode-format.md` — limited format notes.

## Interface

`dofile("luraph-handlers.lua").new(state)` returns functions indexed 0–9. Each takes an instruction table with the relevant `A`, `B`, `C`, or `Bx` fields. The caller controls the VM loop and program counter. `RETURN` signals termination by returning `true` and possibly a values table.

State needs `registers`, `constants`, `environment`, `upvalues`, `instructions`, `prototypes`, `openCaptures`, `pc`, `stackTop`, and `makeClosure`. Registers, constants, upvalues and prototypes are zero-indexed; instructions start at one. Constants have the form `{value = ...}`; prototypes need an `upvalues` count. For `CLOSURE`, supply normalized capture instructions `{kind = "register", B = index}` or `{kind = "upvalue", B = index}` and a `makeClosure(prototype, capturedValues)` function. `openCaptures` holds groups of `{values = table, index = key}` records and must start as a table.

The sample's table operations use an explicit register-or-constant check, so false constants are preserved. `RETURN` closes captures by comparing values, not locations. The rewrite has smoke tests but has not been differentially tested against the original v3 handlers. This is not a full VM or deobfuscator.
