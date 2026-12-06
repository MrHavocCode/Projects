local handlers = dofile("luraph-handlers.lua")
local opcodes = dofile("opcodes.lua")
local disassemble = dofile("disassembler.lua")
local state = {
    registers = {[0] = 3, [1] = 7},
    constants = {[0] = {value = "name"}, [1] = {value = 42}},
    environment = {name = "hello"},
    stackTop = 1,
    pc = 1,
    openCaptures = {}
}
local h = handlers.new(state)
for i = 0, 7 do assert(type(h[i]) == "function" and type(opcodes[i]) == "string") end
h[0]({A = 2, Bx = 0})
assert(state.registers[2] == "hello")
h[5]({A = 2, Bx = 1})
assert(state.registers[2] == 42)
h[6]({A = 2})
state.registers[3], state.registers[4] = "a", "b"
state.stackTop = 4
local list = {A = 2, B = 0, C = 1}
h[4](list)
assert(list.B == 2 and state.registers[2][1] == "a" and state.registers[2][2] == "b")
assert(not pcall(h[4], {A = 2, B = 1, C = 0}))
h[7]({sBx = 4})
assert(state.pc == 5)
state.registers[0] = function(x) return x * 2 end
state.registers[1] = 7
h[1]({A = 0, B = 2, C = 2})
assert(state.registers[0] == 14)
state.registers[0] = 11
state.stackTop = 0
state.openCaptures = {{{values = state.registers, index = 0}}}
local done, values = h[3]({A = 0, B = 2})
assert(done and values[1] == 11 and state.openCaptures[1][1].values ~= state.registers)
state.registers[0] = 20
assert(state.openCaptures[1][1].values[1] == 11)
assert(disassemble({{opcode = 5, A = 0, Bx = 1}}):find("LOADK", 1, true))
