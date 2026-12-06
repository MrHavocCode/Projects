# V1 format notes

These notes describe the loader in the [v1 sample](https://github.com/VTILServer/Luraph/blob/main/v1.lua), not every Luraph file.

- The loader checks the first four bytes for `\27LPH` and the following little-endian 32-bit version for `1`. The reader starts at position zero, so the five-position substring used for the header returns those four bytes and advances the cursor to position five.
- A little-endian 32-bit value supplies the string scaling factor.
- A prototype contains instructions, constants, child prototypes, and an upvalue count, in that order.
- Instruction count is stored as a 32-bit integer minus 133707. Each instruction contains an opcode, an encoded format string, and A. Depending on the format, it then reads B and C, Bx, or sBx. Stored sBx is biased by 131071.
- Constant count is stored as a 32-bit integer minus 133783. Tags observed in the loader: 1 = boolean (32-bit integer), 3 = number (two 32-bit words), 4 = encoded string. Other tags are not fully characterized here.
- Encoded strings have a 32-bit element count, followed by 32-bit values divided by the scaling factor to recover bytes; the loader removes the final byte.
- Child prototype count and upvalue count are 32-bit integers. Child prototypes are recursive and indexed from zero; instructions are indexed from one and constants from zero.

The sample's number reader uses a custom IEEE-like expression; its behavior for special values has not been verified. Format strings and opcode assignments may differ in other files. These notes are not a complete parser specification.
