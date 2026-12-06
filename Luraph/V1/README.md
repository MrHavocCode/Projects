# Luraph v1 reference

Readable VM handlers and notes based on the [VTILServer v1 sample](https://github.com/VTILServer/Luraph/blob/main/v1.lua).

- `luraph-handlers.lua` — 38 rewritten handlers.
- `opcodes.lua` — opcode number to name.
- `bytecode-format.md` — notes from the sample's loader.
- `disassembler.lua` — formats **already-decoded** instruction tables; it does not read obfuscated Lua or raw bytecode.
- `tests.lua` — basic Lua 5.1-compatible checks.

Run the tests from this directory with `lua tests.lua`. No output means the assertions passed.

## Handler interface

`dofile("luraph-handlers.lua").new(state)` returns handlers indexed by opcode. Each handler takes a decoded instruction table containing the relevant `A`, `B`, `C`, `Bx`, or `sBx` fields. The caller controls the VM loop and advances `pc` as appropriate. `RETURN` and `TAILCALL` return `true` and possibly a results table; this mirrors the sample and is not a full execution loop.

The state needs `registers`, `constants`, `upvalues`, `environment`, `instructions`, `prototypes`, `varargs`, `pc`, `stackTop`, `varargCountMinusOne`, and `makeClosure`. Constants are tables such as `{value = 3}`. Registers, constants, upvalues, prototypes and varargs use zero-based indices where applicable; instructions are indexed from one. A prototype used by `CLOSURE` needs an `upvalues` count. Capture instructions need `opcode` and `B`. `makeClosure(prototype, captures)` is supplied by the caller.

For register-or-constant operands, values above 255 select constant index `operand - 256`; the sample's `and/or` expression falls back to the register when that constant is false or nil. Other sample quirks are kept too, including `SETLIST` changing `instruction.B`.

## Disassembler example

```lua
local disassemble = dofile("disassembler.lua")
local listing = disassemble({
    {opcode = 34, A = 0, Bx = 1},
    {opcode = 7, A = 0, B = 2}
})
```

The handler rewrite was compared against the original handlers in 298 cases, plus a closure capture check. The included Lua tests are smaller smoke tests. This is not a deobfuscator or a complete VM, and the mapping and format are not guaranteed for other v1 files.
