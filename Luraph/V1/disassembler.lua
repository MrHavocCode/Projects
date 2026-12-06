local opcodes = dofile("opcodes.lua")

local function disassemble(instructions)
    local lines = {}
    for pc, instruction in ipairs(instructions) do
        local name = opcodes[instruction.opcode] or ("UNKNOWN_" .. tostring(instruction.opcode))
        local operands = {}
        for _, field in ipairs({"A", "B", "C", "Bx", "sBx"}) do
            if instruction[field] ~= nil then
                operands[#operands + 1] = field .. "=" .. tostring(instruction[field])
            end
        end
        lines[#lines + 1] = string.format("%04d  %-12s %s", pc, name, table.concat(operands, " "))
    end
    return table.concat(lines, "\n")
end

return disassemble
