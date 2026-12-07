local handlers = dofile("luraph-handlers.lua")
local names = dofile("opcodes.lua")
local disassemble = dofile("disassembler.lua")
local s = {
    registers = {[0] = 1, [1] = "4", [2] = 1},
    constants = {[0] = {value = false}, [1] = {value = "name"}, [2] = {value = 7}},
    environment = {name = "hello"}, upvalues = {}, pc = 1, stackTop = 2
}
local h = handlers.new(s)
for i = 0, 22 do assert(type(h[i]) == "function" and type(names[i]) == "string") end
h[12]({A = 0, sBx = 2})
assert(s.registers[0] == 2 and s.registers[3] == 2 and s.pc == 3)
h[9]({A = 3, Bx = 1})
assert(s.registers[3] == "hello")
h[11]({A = 3, Bx = 2})
assert(s.registers[3] == 7)
s.registers[0] = {[false] = 10}
h[20]({A = 3, B = 0, C = 256})
assert(s.registers[3] == 10)
h[5]({A = 0, B = 257, C = 256})
assert(s.registers[0].name == false)
s.registers[1] = true
h[8]({A = 9, rawA = 8, B = 1, C = 1})
assert(s.registers[8] == 1 and s.registers[9] == nil)
assert(not pcall(h[8], {A = 9, B = 1, C = 1}))
s.registers[0] = function(x) return x * 2 end
s.registers[1] = 4
h[22]({A = 0, B = 2, C = 2})
assert(s.registers[0] == 8)
local done, result = h[17]({A = 0, B = 2})
assert(done and result[1] == 8)
assert(disassemble({{opcode = 11, A = 0, Bx = 2}}):find("LOADK", 1, true))
