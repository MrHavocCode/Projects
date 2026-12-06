# V2 format notes

These notes are limited to the [sample](https://github.com/VTILServer/Luraph/blob/main/v2.lua). A complete decoder has not been verified.

The recovered instruction fields are represented by the readable handlers as `A`, `B`, `C`, `Bx`, and `sBx`. The dispatch table in this sample maps opcodes 0 through 7 to the names in `opcodes.lua`.

The sample's `SETLIST` replaces a zero B with `stackTop - A`, mutating the instruction. `CALL` with C equal to zero uses the sample's open-result boundary. `RETURN` closes tracked captures by comparing their current values to register values, rather than comparing their locations.

The file layout, constant encoding, and format variations need further verification before implementing a bytecode parser. Do not assume v1's format applies to v2.
