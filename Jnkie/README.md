# Jnkie Source Grabber

Grabs scripts protected by JUNKIE (jnkie.com). Pulls the delivery payload,
then runs it inside the Luau_Tools envlog sandbox with `SCRIPT_KEY` planted —
every http call gets forwarded live so whatever the loader pulls from the
cdn actually comes down, and every `loadstring`'d chunk gets dumped to disk.

**The Forest | Developed By MrHavoc**
Discord: https://discord.gg/nHHgJgp2zC

## Requirements

- Python 3.10+
- The Luau_Tools project (envlog sandbox + patched luau.exe live in it)

## Setup

1. Clone this repo and the Luau_Tools repo.
2. Set the project path in `config.json`:

```json
{
  "project": "C:/path/to/Luau_Tools_Empty_Project",
  "proxy": "",
  "key": "KEYLESS",
  "executor": "Delta",
  "timeout": 600
}
```

`project` can also come from the `LUAU_TOOLS_PROJECT` env var.

- `proxy` — http proxy if you need one
- `key` — script key, `KEYLESS` for keyless scripts
- `executor` / `timeout` — vm identity and sandbox time
- `hwid` — optional fixed hwid, random one is generated each run if empty

## Usage

```
python main.py <target> [options]
```

`target` is a JUNKIE script link or the bare 64-char script id:

```
python main.py "https://api.jnkie.com/api/v1/luascripts/public/<id>/download"
python main.py <64-char-id> --key MYKEY
```

Or double-click `run.bat`.

### Options

| flag | what it does |
|---|---|
| `--key KEY` | script key (default `KEYLESS` or config.json) |
| `--proxy URL` | http proxy for this run |
| `--out DIR` | output folder (default `./output`) |
| `--timeout N` | sandbox timeout in seconds |
| `--executor NAME` | executor name the VM sees |
| `--hwid ID` | hwid override |
| `--no-sandbox` | only fetch the delivery payload, skip the live run |
| `--verbose` | print progress to stderr |

## Output

Everything lands in `output/`:

- `<id>.lua` — the delivered loader/payload from the api
- `*_keysystem.lua` — the key-system wrapper when one comes down with it
- `chunks/` — every `loadstring`'d chunk recovered from the live sandbox run
- `*.mitm.log` — tail of the sandbox trace
- `last_run.json` — what the last run produced

## Notes

- `KEYLESS` only works on scripts the owner marked keyless.
- Some public script ids are dead/banned and the api returns a notice instead
  of lua — that's jnkie's side, not the tool.
- Only use this on scripts you're allowed to analyze.
