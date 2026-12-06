local handlers = dofile("luraph-handlers.lua")
local opcodes = dofile("opcodes.lua")
local disassemble = dofile("disassembler.lua")
local state = {
    registers = {[0] = 10, [1] = 4},
    constants = {[0] = {value = 3}, [1] = {value = "name"}, [2] = {value = false}},
    upvalues = {},
    environment = {name = "test"},
    instructions = {},
    prototypes = {},
    varargs = {[0] = "first", [1] = "second"},
    stackTop = 1,
    pc = 1,
    varargCountMinusOne = 1,
    makeClosure = function(prototype, captures) return {prototype = prototype, captures = captures} end
}
local h = handlers.new(state)
for i = 0, 37 do assert(type(h[i]) == "function" and type(opcodes[i]) == "string") end
h[15]({A = 2, B = 0, C = 256})
assert(state.registers[2] == 13)
state.registers[258] = 9
h[15]({A = 2, B = 0, C = 258})
assert(state.registers[2] == 19)
h[14]({A = 2, Bx = 1})
assert(state.registers[2] == "test")
h[21]({sBx = 3})
assert(state.pc == 4)
h[24]({A = 3, B = 0})
assert(state.registers[3] == "first" and state.registers[4] == "second")
state.registers[0] = function(a, b) return a + b, a - b end
state.registers[1], state.registers[2] = 7, 2
h[5]({A = 0, B = 3, C = 3})
assert(state.registers[0] == 9 and state.registers[1] == 5)
state.registers[0] = {}
state.registers[1], state.registers[2] = "a", "b"
local list = {A = 0, B = 0, C = 1}
state.stackTop = 2
h[0](list)
assert(list.B == 2 and state.registers[0][1] == "a" and state.registers[0][2] == "b")
assert(not pcall(h[0], {A = 0, B = 1, C = 0}))
assert(not pcall(h[36], {}))
state.pc = 1
state.registers[1] = 42
state.prototypes[0] = {upvalues = 1}
state.instructions[1] = {opcode = 35, B = 1}
h[29]({A = 0, Bx = 0})
assert(state.registers[0].captures[0] == 42 and state.pc == 2)
state.registers[0].captures[0] = 77
assert(state.registers[1] == 77)
local text = disassemble({{opcode = 34, A = 0, Bx = 1}, {opcode = 7, A = 0, B = 2}})
assert(text:find("LOADK", 1, true) and text:find("RETURN", 1, true))
