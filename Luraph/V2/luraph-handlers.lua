local unpackValues = unpack or table.unpack

local function new(state)
    local registers = state.registers
    local constants = state.constants
    local environment = state.environment
    local handlers = {}

    handlers[0] = function(instruction)
        local key = constants[instruction.Bx].value
        registers[instruction.A] = environment[key]
    end

    handlers[1] = function(instruction)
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

    handlers[2] = function(instruction)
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

    handlers[3] = function(instruction)
        for registerIndex = 0, state.stackTop do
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

    handlers[4] = function(instruction)
        if instruction.C == 0 then
            error("Luraph's VM cannot handle this script. If you are the creator, please notify an administrator of Luraph.")
        end
        local offset = (instruction.C - 1) * 50
        local target = registers[instruction.A]
        if instruction.B == 0 then
            instruction.B = state.stackTop - instruction.A
        end
        for i = 1, instruction.B do
            target[offset + i] = registers[instruction.A + i]
        end
    end

    handlers[5] = function(instruction)
        registers[instruction.A] = constants[instruction.Bx].value
    end

    handlers[6] = function(instruction)
        registers[instruction.A] = {}
    end

    handlers[7] = function(instruction)
        state.pc = state.pc + instruction.sBx
    end

    return handlers
end

return {new = new}
