# V5.1 format notes

Based on the [v5 sample](https://github.com/VTILServer/Luraph/blob/main/v5.lua), labeled v5.1. The bytecode format is not fully verified and no raw-bytecode parser is included.

The readable interface normalizes instruction fields to `A`, `B`, `C`, `Bx`, and `sBx`. Register-or-constant operands above 255 select constant index `operand - 256`. The sample uses explicit branches for these operands, preserving false and nil constants.

`CLOSURE` consumes subsequent capture instructions. The included rewrite expects normalized capture kinds and does not decode their original representation. `CLOSE` compares captured values with register values, rather than capture locations. `RETURN` puts a sentinel in the result table for both false and nil values; the outer VM converts sentinel entries to nil.

The sample dispatches 22 handlers in the order shown in `opcodes.lua`. Labels are descriptive, not official. File layout and compatibility with other v5.1 files need further analysis.
