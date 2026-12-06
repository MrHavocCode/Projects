# V4 format notes

Based on the [v4 sample](https://github.com/VTILServer/Luraph/blob/main/v4.lua). The bytecode format is not fully verified and no raw-bytecode parser is included.

The readable interface normalizes the sample's instruction fields to `A`, `B`, `C`, `Bx`, and `sBx`. For arithmetic and table operations, an operand above 255 selects constant index `operand - 256`; the sample uses an explicit branch, preserving false and nil constants.

Opcode 8 uses a separate literal `A` field for its destination and stores the B operand index. Opcode 12 converts the loop limit with `tonumber` during comparison. These are sample-specific behaviors.

The sample dispatches 23 handlers in the order shown in `opcodes.lua`. The labels are descriptive, not official. File layout and compatibility with other v4 files need further analysis.
