local h = dofile("luraph-handlers.lua")
local names = dofile("opcodes.lua")
local disassemble = dofile("disassembler.lua")
local state = {
    registers = {[0] = 5, [1] = 9},
    constants = {[0] = {value = false}, [1] = {value = "name"}, [2] = {value = 42}},
    environment = {name = "hello"},
    upvalues = {[0] = "outer"},
    instructions = {}, prototypes = {}, openCaptures = {},
    pc = 1, stackTop = 1,
    makeClosure = function(prototype, captures) return {prototype = prototype, captures = captures} end
}
local handlers = h.new(state)
for i = 0, 9 do assert(type(handlers[i]) == "function" and type(names[i]) == "string") end
handlers[0]({A = 2, B = 1, C = 1})
assert(state.registers[2] == true and state.pc == 2)
handlers[1]({A = 2, Bx = 2})
assert(state.registers[2] == 42)
handlers[8]({A = 2, Bx = 1})
assert(state.registers[2] == "hello")
state.registers[1] = {[false] = "found"}
handlers[4]({A = 2, B = 1, C = 256})
assert(state.registers[2] == "found")
handlers[9]({A = 1, B = 257, C = 256})
assert(state.registers[1].name == false)
state.registers[0] = function(x) return x * 2 end
state.registers[1] = 7
handlers[3]({A = 0, B = 2, C = 2})
assert(state.registers[0] == 14)
state.pc = 1
state.registers[1] = 11
state.prototypes[0] = {upvalues = 1}
state.instructions[1] = {kind = "register", B = 1}
handlers[5]({A = 0, Bx = 0})
local closure = state.registers[0]
assert(closure.captures[0] == 11 and state.pc == 2)
closure.captures[0] = 12
assert(state.registers[1] == 12)
state.stackTop = 1
local done = handlers[7]({A = 0, B = 1})
assert(done)
state.registers[1] = 99
assert(closure.captures[0] == 12)
assert(disassemble({{opcode = 1, A = 0, Bx = 2}}):find("LOADK", 1, true))
