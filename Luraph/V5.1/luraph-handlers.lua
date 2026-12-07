local unpackValues = unpack or table.unpack
local nilSentinel = {}

local function new(state)
    local registers = state.registers
    local constants = state.constants
    local upvalues = state.upvalues
    local environment = state.environment
    local handlers = {}

    local function operand(index)
        if index > 255 then
            return constants[index - 256].value
        end
        return registers[index]
    end

    handlers[0] = function(instruction)
        registers[instruction.A] = upvalues[instruction.B]
    end

    handlers[1] = function(instruction)
        registers[instruction.A] = registers[instruction.B]
    end

    handlers[2] = function(instruction)
        local expected = instruction.A ~= 0
        local left = operand(instruction.B)
        local right = operand(instruction.C)
        if (left < right) ~= expected then
            state.pc = state.pc + 1
        end
    end

    handlers[3] = function(instruction)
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
            values[size] = registers[i] and registers[i] or nilSentinel
        end
        return true, values
    end

    handlers[4] = function(instruction)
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

    handlers[5] = function(instruction)
        local object = registers[instruction.B]
        local key = operand(instruction.C)
        registers[instruction.A + 1] = object
        registers[instruction.A] = object[key]
    end

    handlers[6] = function(instruction)
        registers[instruction.A] = instruction.B ~= 0
        if instruction.C ~= 0 then
            state.pc = state.pc + 1
        end
    end

    handlers[7] = function(instruction)
        state.pc = state.pc + instruction.sBx
    end

    handlers[8] = function(instruction)
        local key = operand(instruction.B)
        local value = operand(instruction.C)
        registers[instruction.A][key] = value
    end

    handlers[9] = function(instruction)
        local prototype = state.prototypes[instruction.Bx]
        local captures = {}
        local values = setmetatable({}, {
            __index = function(_, index)
                local capture = captures[index]
                return capture.values[capture.index]
            end,
            __newindex = function(_, index, value)
                local capture = captures[index]
                capture.values[capture.index] = value
            end
        })
        for i = 1, prototype.upvalues do
            local capture = state.instructions[state.pc]
            if capture.kind == "register" then
                captures[i - 1] = {values = registers, index = capture.B}
            elseif capture.kind == "upvalue" then
                captures[i - 1] = {values = state.upvalues, index = capture.B}
            end
            state.pc = state.pc + 1
        end
        state.openCaptures[#state.openCaptures + 1] = captures
        registers[instruction.A] = state.makeClosure(prototype, values)
    end

    handlers[10] = function(instruction)
        registers[instruction.A] = constants[instruction.Bx].value
    end

    handlers[11] = function(instruction)
        for registerIndex = instruction.A, state.stackTop do
            for _, captures in next, state.openCaptures do
                for key, capture in next, captures do
                    local value = capture.values[capture.index]
                    if registers[registerIndex] == value then
                        captures[key] = {values = {value}, index = 1}
                        break
                    end
                end
            end
        end
    end

    handlers[12] = function(instruction)
        local left = operand(instruction.B)
        local right = operand(instruction.C)
        registers[instruction.A] = left * right
    end

    handlers[13] = function(instruction)
        local expected = instruction.A ~= 0
        local left = operand(instruction.B)
        local right = operand(instruction.C)
        if (left == right) ~= expected then
            state.pc = state.pc + 1
        end
    end

    handlers[14] = function(instruction)
        local key = constants[instruction.Bx].value
        registers[instruction.A] = environment[key]
    end

    handlers[15] = function(instruction)
        local key = operand(instruction.C)
        registers[instruction.A] = registers[instruction.B][key]
    end

    handlers[16] = function(instruction)
        registers[instruction.A] = {}
    end

    handlers[17] = function(instruction)
        upvalues[instruction.B] = registers[instruction.A]
    end

    handlers[18] = function(instruction)
        for i = instruction.A, instruction.B do
            registers[i] = nil
        end
    end

    handlers[19] = function(instruction)
        if (not not registers[instruction.A]) == (instruction.C == 0) then
            state.pc = state.pc + 1
        end
    end

    handlers[20] = function(instruction)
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

    handlers[21] = function(instruction)
        registers[instruction.A] = not registers[instruction.B]
    end

    return handlers
end

return {new = new, nilSentinel = nilSentinel}
