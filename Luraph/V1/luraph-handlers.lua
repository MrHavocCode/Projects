local unpackValues = unpack or table.unpack

local function new(state)
    local registers = state.registers
    local constants = state.constants
    local upvalues = state.upvalues
    local environment = state.environment
    local instructions = state.instructions
    local prototypes = state.prototypes
    local varargs = state.varargs
    local handlers = {}

    local function operand(index)
        return index > 255 and constants[index - 256].value or registers[index]
    end

    handlers[0] = function(instruction)
        if instruction.C == 0 then
            error("Luraph's VM cannot handle this script. (Error 1)")
        end
        local offset = (instruction.C - 1) * 50
        local target = registers[instruction.A]
        if instruction.B == 0 then
            instruction.B = state.stackTop
        end
        for i = 1, instruction.B do
            target[offset + i] = registers[instruction.A + i]
        end
    end

    handlers[1] = function(instruction)
        local key = constants[instruction.Bx].value
        environment[key] = registers[instruction.A]
    end

    handlers[2] = function(instruction)
        local result = registers[instruction.B]
        for i = instruction.B + 1, instruction.C do
            result = result .. registers[i]
        end
        registers[instruction.A] = result
    end

    handlers[3] = function(instruction)
        upvalues[instruction.B] = registers[instruction.A]
    end

    handlers[4] = function(instruction)
        registers[instruction.A] = #registers[instruction.B]
    end

    handlers[5] = function(instruction)
        local function pack(...)
            return select("#", ...), {...}
        end
        local args = {}
        local results
        local last
        if instruction.B ~= 1 then
            if instruction.B ~= 0 then
                last = instruction.A + instruction.B - 1
            else
                last = state.stackTop
            end
            local count = 0
            for i = instruction.A + 1, last do
                count = count + 1
                args[count] = registers[i]
            end
            last, results = pack(registers[instruction.A](unpackValues(args, 1, last - instruction.A)))
        else
            last, results = pack(registers[instruction.A]())
        end
        state.stackTop = instruction.A - 1
        if instruction.C ~= 1 then
            if instruction.C ~= 0 then
                last = instruction.A + instruction.C - 2
            else
                last = last + instruction.A
            end
            local count = 0
            for i = instruction.A, last do
                count = count + 1
                registers[i] = results[count]
            end
        end
    end

    handlers[6] = function(instruction)
        local left = operand(instruction.B)
        local right = operand(instruction.C)
        registers[instruction.A] = left - right
    end

    handlers[7] = function(instruction)
        local first = instruction.A
        local count = instruction.B
        if count == 1 then
            return true
        end
        local last = count == 0 and state.stackTop or first + count - 2
        local values = {}
        local size = 0
        for i = first, last do
            size = size + 1
            values[size] = registers[i]
        end
        return true, values
    end

    handlers[8] = function(instruction)
        local expected = instruction.A ~= 0
        local left = operand(instruction.B)
        local right = operand(instruction.C)
        if (left == right) ~= expected then
            state.pc = state.pc + 1
        end
    end

    handlers[9] = function(instruction)
        registers[instruction.A] = -registers[instruction.B]
    end

    handlers[10] = function(instruction)
        local left = operand(instruction.B)
        local right = operand(instruction.C)
        registers[instruction.A] = left / right
    end

    handlers[11] = function(instruction)
        local left = operand(instruction.B)
        local right = operand(instruction.C)
        registers[instruction.A] = left ^ right
    end

    handlers[12] = function(instruction)
        local results = {registers[instruction.A](registers[instruction.A + 1], registers[instruction.A + 2])}
        for i = 1, instruction.C do
            registers[instruction.A + 2 + i] = results[i]
        end
        if registers[instruction.A + 3] ~= nil then
            registers[instruction.A + 2] = registers[instruction.A + 3]
        else
            state.pc = state.pc + 1
        end
    end

    handlers[13] = function(instruction)
        local left = operand(instruction.B)
        local right = operand(instruction.C)
        registers[instruction.A] = left * right
    end

    handlers[14] = function(instruction)
        local key = constants[instruction.Bx].value
        registers[instruction.A] = environment[key]
    end

    handlers[15] = function(instruction)
        local left = operand(instruction.B)
        local right = operand(instruction.C)
        registers[instruction.A] = left + right
    end

    handlers[16] = function(instruction)
        local expected = instruction.A ~= 0
        local left = operand(instruction.B)
        local right = operand(instruction.C)
        if (left <= right) ~= expected then
            state.pc = state.pc + 1
        end
    end

    handlers[17] = function(instruction)
        local left = operand(instruction.B)
        local right = operand(instruction.C)
        registers[instruction.A] = left % right
    end

    handlers[18] = function(instruction)
        registers[instruction.A] = upvalues[instruction.B]
    end

    handlers[19] = function(instruction)
        if (not not registers[instruction.A]) == (instruction.C == 0) then
            state.pc = state.pc + 1
        end
    end

    handlers[20] = function(instruction)
        registers[instruction.A] = not registers[instruction.B]
    end

    handlers[21] = function(instruction)
        state.pc = state.pc + instruction.sBx
    end

    handlers[22] = function(instruction)
        local step = registers[instruction.A + 2]
        local index = registers[instruction.A] + step
        registers[instruction.A] = index
        if step > 0 then
            if index <= registers[instruction.A + 1] then
                state.pc = state.pc + instruction.sBx
                registers[instruction.A + 3] = index
            end
        elseif index >= registers[instruction.A + 1] then
            state.pc = state.pc + instruction.sBx
            registers[instruction.A + 3] = index
        end
    end

    handlers[23] = function(instruction)
        registers[instruction.A] = registers[instruction.A] - registers[instruction.A + 2]
        state.pc = state.pc + instruction.sBx
    end

    handlers[24] = function(instruction)
        for i = instruction.A, instruction.A + (instruction.B > 0 and instruction.B - 1 or state.varargCountMinusOne) do
            registers[i] = varargs[i - instruction.A]
        end
    end

    handlers[25] = function(instruction)
        registers[instruction.A] = {}
    end

    handlers[26] = function(instruction)
        if (not not registers[instruction.B]) == (instruction.C == 0) then
            state.pc = state.pc + 1
        else
            registers[instruction.A] = registers[instruction.B]
        end
    end

    handlers[27] = function(instruction)
        local key = operand(instruction.C)
        registers[instruction.A] = registers[instruction.B][key]
    end

    handlers[28] = function(instruction)
        for i = instruction.A, instruction.B do
            registers[i] = nil
        end
    end

    handlers[29] = function(instruction)
        local captures = {}
        local capturedValues = setmetatable({}, {
            __index = function(_, index)
                local capture = captures[index]
                return capture.values[capture.index]
            end,
            __newindex = function(_, index, value)
                local capture = captures[index]
                capture.values[capture.index] = value
            end
        })
        for i = 1, prototypes[instruction.Bx].upvalues do
            local captureInstruction = instructions[state.pc]
            if captureInstruction.opcode == 35 then
                captures[i - 1] = {values = registers, index = captureInstruction.B}
            elseif captureInstruction.opcode == 18 then
                captures[i - 1] = {values = upvalues, index = captureInstruction.B}
            end
            state.pc = state.pc + 1
        end
        registers[instruction.A] = state.makeClosure(prototypes[instruction.Bx], capturedValues)
    end

    handlers[30] = function(instruction)
        local key = operand(instruction.B)
        local value = operand(instruction.C)
        registers[instruction.A][key] = value
    end

    handlers[31] = function(instruction)
        registers[instruction.A] = instruction.B ~= 0
        if instruction.C ~= 0 then
            state.pc = state.pc + 1
        end
    end

    handlers[32] = function(instruction)
        local expected = instruction.A ~= 0
        local left = operand(instruction.B)
        local right = operand(instruction.C)
        if (left < right) ~= expected then
            state.pc = state.pc + 1
        end
    end

    handlers[33] = function(instruction)
        local key = operand(instruction.C)
        registers[instruction.A + 1] = registers[instruction.B]
        registers[instruction.A] = registers[instruction.B][key]
    end

    handlers[34] = function(instruction)
        registers[instruction.A] = constants[instruction.Bx].value
    end

    handlers[35] = function(instruction)
        registers[instruction.A] = registers[instruction.B]
    end

    handlers[36] = function(instruction)
        error("Luraph's VM is lacking an instruction your script is using. (Error 2)")
    end

    handlers[37] = function(instruction)
        local args = {}
        local results
        if instruction.B ~= 1 then
            local last = instruction.B ~= 0 and instruction.A + instruction.B - 1 or state.stackTop
            for i = instruction.A + 1, last do
                args[#args + 1] = registers[i]
            end
            results = {registers[instruction.A](unpackValues(args, 1, last - instruction.A))}
        else
            results = {registers[instruction.A]()}
        end
        return true, results
    end

    return handlers
end

return {
    new = new
}
