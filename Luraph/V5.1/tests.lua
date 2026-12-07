local module = dofile("luraph-handlers.lua")
local names = dofile("opcodes.lua")
local disassemble = dofile("disassembler.lua")
local s = {
    registers = {[0] = 1, [1] = 2},
    constants = {[0] = {value = false}, [1] = {value = "name"}, [2] = {value = 7}},
    environment = {name = "hello"}, upvalues = {[0] = "up"},
    prototypes = {}, instructions = {}, openCaptures = {}, pc = 1, stackTop = 2,
    makeClosure = function(prototype, captures) return {prototype = prototype, captures = captures} end
}
local h = module.new(s)
for i = 0, 21 do assert(type(h[i]) == "function" and type(names[i]) == "string") end
h[0]({A = 2, B = 0})
assert(s.registers[2] == "up")
h[10]({A = 2, Bx = 2})
assert(s.registers[2] == 7)
h[14]({A = 2, Bx = 1})
assert(s.registers[2] == "hello")
s.registers[0] = {[false] = 10}
h[15]({A = 2, B = 0, C = 256})
assert(s.registers[2] == 10)
h[8]({A = 0, B = 257, C = 256})
assert(s.registers[0].name == false)
s.registers[0] = function(x) return x * 2 end
s.registers[1] = 4
h[20]({A = 0, B = 2, C = 2})
assert(s.registers[0] == 8)
s.registers[0], s.registers[1] = false, nil
local done, values = h[3]({A = 0, B = 3})
assert(done and values[1] == module.nilSentinel and values[2] == module.nilSentinel)
s.registers[1] = 11
s.pc = 1
s.prototypes[0] = {upvalues = 1}
s.instructions[1] = {kind = "register", B = 1}
h[9]({A = 0, Bx = 0})
local closure = s.registers[0]
assert(closure.captures[0] == 11 and s.pc == 2)
s.stackTop = 1
h[11]({A = 1})
s.registers[1] = 12
assert(closure.captures[0] == 11)
assert(disassemble({{opcode = 10, A = 0, Bx = 2}}):find("LOADK", 1, true))
