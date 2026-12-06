# V3 format notes

Based on the [v3 sample](https://github.com/VTILServer/Luraph/blob/main/v3.lua). The bytecode format has not been fully verified and no raw-bytecode parser is included.

The readable interface normalizes instruction operands to `A`, `B`, `C`, and `Bx`. Register-or-constant operands above 255 address constant index `operand - 256`. Unlike the v1 sample's `and/or` expression, the v3 sample explicitly branches and preserves false or nil constant values.

The closure handler consumes following capture instructions and tracks references to registers or parent upvalues. The included rewrite requires normalized capture kinds; it does not decode their original numeric representation.

The sample dispatches ten handlers listed in `opcodes.lua`. Names describe observed operations rather than official names. Layout, constant encoding, and compatibility with other v3 files need further analysis.
