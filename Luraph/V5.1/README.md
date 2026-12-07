# Luraph v5.1 reference

Readable handlers based on the [VTILServer v5 sample](https://github.com/VTILServer/Luraph/blob/main/v5.lua), whose header identifies v5.1. The 22 opcode numbers are specific to this sample, not a complete set for every v5 script.

- `luraph-handlers.lua` — readable handler rewrite.
- `opcodes.lua` — sample-specific opcode names.
- `disassembler.lua` — formats already-decoded instruction tables, not raw bytecode or obfuscated Lua.
- `tests.lua` — smoke tests. Run `lua tests.lua` from this directory; no output means they passed.
- `bytecode-format.md` — limited notes.

## Interface

`local vm = dofile("luraph-handlers.lua")` and `vm.new(state)` returns handlers indexed 0–21. Instructions use normalized fields `A`, `B`, `C`, `Bx`, and `sBx`. State needs `registers`, `constants`, `upvalues`, `environment`, `pc`, `stackTop`, `instructions`, `prototypes`, `openCaptures`, and `makeClosure`. Constants are tables like `{value = 7}`. Registers, constants, prototypes and upvalues use zero-based indices; instructions start at one. The caller manages the VM loop and program counter.

`CLOSURE` consumes normalized capture instructions `{kind = "register", B = index}` or `{kind = "upvalue", B = index}`. Prototypes need an `upvalues` count. `makeClosure(prototype, capturedValues)` is supplied by the caller. Capture groups use records `{values = table, index = key}`. `CLOSE` follows the sample's value-equality matching, including its inner-loop break.

`RETURN` signals termination with `true` and optionally a values table. The sample replaces both false and nil returned registers with a sentinel due to its `and/or` expression. The rewrite exposes that object as `vm.nilSentinel`; the sample's outer VM converts sentinel entries to nil before unpacking them. The caller must handle that step.

The rewrite has smoke tests but has not been differentially tested against the original handlers. This is not a complete VM or deobfuscator.
