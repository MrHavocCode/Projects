# Luraph v4 reference

Readable handlers based on the [VTILServer v4 sample](https://github.com/VTILServer/Luraph/blob/main/v4.lua). These 23 opcode numbers are specific to this sample, not a complete set for every v4 script.

- `luraph-handlers.lua` — readable handler rewrite.
- `opcodes.lua` — sample-specific opcode names.
- `disassembler.lua` — formats already-decoded instruction tables, not raw bytecode or obfuscated Lua.
- `tests.lua` — smoke tests. Run `lua tests.lua` from this directory; no output means they passed.
- `bytecode-format.md` — limited notes.

## Interface

`dofile("luraph-handlers.lua").new(state)` returns handlers indexed 0–22. Instructions use normalized fields `A`, `B`, `C`, `Bx`, and `sBx`. State needs `registers`, `constants`, `upvalues`, `environment`, `pc`, and `stackTop`. Constants are tables like `{value = 7}`. Registers, constants and upvalues are zero-indexed. The caller handles the VM loop and program counter. `RETURN` signals termination with `true` and optionally a values table.

Opcode 8 is unusual: the original reads its destination from the literal field `instruction.A`, rather than the obfuscated field normalized here as `A`, and writes the B index rather than the value in register B. This rewrite calls that separate original field `rawA`. If absent, the assignment errors when that branch runs, as the original would for a missing field.

The rewrite has smoke tests but has not been differentially tested against the original handlers. This is not a complete VM or deobfuscator.
