# Luarmor Source Grabber

Grabs the real source out of Luarmor-protected scripts. Runs the loader's
live session inside the Luau_Tools envlog sandbox, catches every
`loadstring`'d chunk the VM drops, and saves them to disk.

**The Forest | Developed By MrHavoc**
Discord: https://discord.gg/nHHgJgp2zC

## Requirements

- Python 3.10+
- The Luau_Tools project (the envlog sandbox + patched luau.exe live in it)

## Setup

1. Clone this repo and the Luau_Tools repo.
2. Set the project path in `config.json`:

```json
{
  "project": "C:/path/to/Luau_Tools_Empty_Project",
  "proxy": "",
  "key": "",
  "executor": "Delta",
  "timeout": 900
}
```

`project` can also be set with the `LUAU_TOOLS_PROJECT` env var.

- `proxy` — http proxy if you need one, e.g. `http://127.0.0.1:8080`
- `key` — your Luarmor script key (only needed for keyed scripts)
- `executor` / `timeout` — what the VM thinks it is / how long to let it run
- `hwid` — optional fixed hwid, random one is generated each run if empty

## Usage

```
python grab.py <target> [options]
```

`target` can be:

- a loader URL (`https://api.luarmor.net/files/v4/loaders/<id>.lua`)
- a bare 32-char script id
- a luarmor.net loadstring page url
- a saved loader stub `.lua` file

```
python grab.py https://api.luarmor.net/files/v4/loaders/abcd....lua --key MYKEY
python grab.py abcd1234... --key MYKEY
python grab.py saved_loader.lua
```

Or double-click `grab.bat`.

### Options

| flag | what it does |
|---|---|
| `--key KEY` | script key (overrides config.json) |
| `--proxy URL` | http proxy for this run |
| `--out DIR` | output folder (default `./output`) |
| `--timeout N` | decode timeout in seconds |
| `--executor NAME` | executor name the VM sees |
| `--hwid ID` | hwid override |
| `--verbose` | print progress to stderr |

### Static probe

Analyze a captured Luarmor client file without running anything:

```
python grab.py --probe client.lua
python grab.py --probe client.lua --json
python grab.py --probe client.lua --split outdir
```

## Output

Everything lands in `output/`:

- `*.decoded.lua` — the payload chunk recovered from the live session
- `chunks/` — every `loadstring`'d chunk the VM produced
- `*.chunkNN.lua` — same, for saved stubs
- `*.requests.json` — every http request the session made
- `last_run.json` — what the last run produced

## Notes

- Keyed scripts need a valid key + matching hwid or the session soft-fails.
- Loader blobs rotate ~hourly; always grab fresh.
- Only use this on scripts you're allowed to analyze.
