# hide.lat Deobfuscator

Statically analyzes supported hide.lat-protected Lua scripts. It extracts the
VM payload, checks its integrity, and writes decoded constants and instructions
to a JSON file without executing the protected script.

**The Forest | Developed By MrHavoc**  
Discord: https://discord.gg/nHHgJgp2zC

## Requirements

- Python 3.8 or newer
- No third-party Python packages

## Setup

Put `deobfuscator.py` in a folder with the script you want to analyze. Open a
terminal in that folder.

## Usage

```bash
python deobfuscator.py <input> <output>
```

- `input` — path to the hide.lat-protected script
- `output` — path where the JSON results should be saved

Example:

```bash
python deobfuscator.py protected.lua output.json
```

On Windows, if `python` doesn't work, try:

```bash
py deobfuscator.py protected.lua output.json
```

## Output

The output JSON contains:

- Decoded constants and strings
- Function prototypes, arguments, and upvalues
- VM instructions and their operands
- Opcode mappings and available handler snippets
- The recovered environment key

This is a **disassembly**, not a full reconstruction of the original Lua source.
The JSON is intended for analysis and is not a runnable replacement script.

## Notes

- Tested on the supplied hide.lat samples, including a file labeled Advanced.
- Support for every hide.lat version or protection tier is not guaranteed.
- Maximum's additional VM layer has not been tested.
- Unsupported or modified wrappers may fail integrity checks or parsing.
- The tool processes files locally and does not execute the input script.
- Only analyze scripts you own or have permission to inspect.
