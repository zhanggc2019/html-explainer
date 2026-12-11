# html-explainer

[中文](README.md) · [Changelog](CHANGELOG.md) · [MIT license](LICENSE)

**Turn a topic, article, or finished script into an explainer video you can keep editing.** The agent follows [SKILL.md](SKILL.md) to plan scenes, voiceover, and deliverables. The scripts build the timeline, align captions, render frames, and check the final video. Each scene is a local HTML/CSS/GSAP file you can inspect at a specific point in time.

| What you want to do | What the skill can deliver |
|---|---|
| Make an explainer from a topic or script | MP4, burned-in captions aligned to word timestamps, SRT/VTT, and any requested covers |
| Make a cover for an existing video | Separate layouts for 16:9, 3:4, or 9:16 |
| Fix an existing project | Find the HTML scene for a timestamp and revise its visuals, captions, or sync |

## Install

### 1. Choose the skill directory

Install to `~/.agents/skills/html-explainer` for Codex discovery across projects, or use `.agents/skills/html-explainer` inside a single project. To try the checkout as-is, ask your agent to read the root `SKILL.md` or run the scripts from a terminal. [Official Codex documentation](https://learn.chatgpt.com/docs/build-skills#where-codex-loads-local-skills)

- **Git** installations use the maintained repository, `zhanggc2019/html-explainer`. Use version 2.0.11 or later, which includes `scripts/setup_env.py`.
- **Existing checkout or ZIP** users can point directly to the extracted `html-explainer` directory containing `SKILL.md` and `scripts/`. For discovery by another agent, place that entire directory in the location it uses for local skills.

If the remote branch does not yet contain `scripts/setup_env.py`, use a local checkout that includes it or build the ZIP from that checkout.

### 2. Set up the runtime

| Dependency | Requirement |
|---|---|
| Python | 3.9 or later. The Windows offline regression suite has run on 3.12 and 3.13. You can reuse an existing virtual environment |
| Node.js | 20 or later, with npm for dependency installation |
| Chromium browser | Local Chrome or Edge. The setup script can install Playwright Chromium if needed |
| FFmpeg | Use a working local executable or the binary provided by the `imageio-ffmpeg` Python package |

**Windows PowerShell**

This example installs from Git. If you already have a checkout or an extracted ZIP, set `$skill` to its directory and continue with the environment check. For a Skill already installed in WorkBuddy, use the existing directory under `$env:USERPROFILE/.workbuddy/skills/html-explainer`. The check uses `PY` or the active virtual environment first and can reuse WorkBuddy's managed Python.

```powershell
$skill = Join-Path $env:USERPROFILE '.agents/skills/html-explainer'
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $skill) | Out-Null
git clone https://github.com/zhanggc2019/html-explainer.git "$skill"

$workBuddyPython = Join-Path $env:USERPROFILE '.workbuddy/binaries/python/envs/default/Scripts/python.exe'
if (-not $env:PY) {
    $env:PY = if ($env:VIRTUAL_ENV -or -not (Test-Path -LiteralPath $workBuddyPython -PathType Leaf)) {
        (Get-Command python).Source
    } else {
        $workBuddyPython
    }
}
$env:PYTHONUTF8 = '1'
& $env:PY "$skill/scripts/setup_env.py"
```

**macOS and Linux (Bash)**

```bash
skill="$HOME/.agents/skills/html-explainer"
mkdir -p "$(dirname "$skill")"
git clone https://github.com/zhanggc2019/html-explainer.git "$skill"

bash "$skill/setup_env.sh"
```

The check launches Chromium. You can use the Skill when it prints `环境就绪`. If it reports missing dependencies, rerun with the same interpreter and add `--install`. To isolate the Skill's dependencies, create a virtual environment with `python -m venv` and point `PY` to it.

Setup checks and installs the shared dependencies by default. For Edge voiceover, use `setup_env.py --install --provider edge` to install its Python package. For Volcano Engine, use `tts_setup.py --provider volcano` to configure the engine and voice, and store its API key in the local `tts.env`. [Volcano TTS setup (Chinese)](references/volcano-tts.md)

Rendering uses local fonts, scripts, and assets. Voiceover generation connects to the selected speech service.

## First run

### Try an offline preview

This PowerShell command renders a synthetic scene to verify the browser and FFmpeg. The script prints the actual project location, and the preview is written to `out/draft.mp4` in that directory. The preview runs without a speech service.

```powershell
$sample = Join-Path ([IO.Path]::GetTempPath()) 'html-explainer-smoke'
& $env:PY "$skill/scripts/bench_render.py" --out "$sample" --configs draft --scenes 1 --sec 0.5 --preview 0.5 --width 640 --height 360
```

### Ask your agent for an explainer

Select the installed `html-explainer` skill or ask your agent to read the local `SKILL.md`. Provide a topic, audience, duration, aspect ratio, and output directory. You can include a finished script or any voice and cover choices you have already made. If the agent runs in a different terminal, give it the path to the Python interpreter you configured.

> Use html-explainer to make a 60-second landscape video for beginners about why the Moon is sometimes visible in daylight. Deliver an MP4, an SRT file, and one 16:9 cover. Start with the narration and a 10-second preview.

The files you deliver are under `out/` in the **video project**.

| File | Purpose |
|---|---|
| `preview.mp4` | Preview |
| `<slug>.mp4`, `<slug>.srt`, `<slug>.vtt` | Final video and subtitle sidecars |
| `cover_169.png`, `cover_34.png`, `cover_916.png` | Requested covers |
| `qc_report.md`, `qc_sheet.jpg` | Quality report and frame contact sheet |

To work from the terminal, create a project with `new_project.py`, fill in `narration.json` and `project.json`, and build your scenes in `frames/`. The commands from project setup through delivery are in the [PowerShell workflow (Chinese)](SKILL.md#powershell-流水线).

## Upgrading existing projects

- Update the skill directory from the maintained repository and run the environment check again. Keep each existing video project in its own directory.
- The renderer reads the confirmed `render_channel` from the project's `consent.json`. If an older project lacks this record, use `gate_check.py --init` to create the template and enter the chosen channel, for example `{"render_channel":{"choice":"png-fast","decided_by":"user"}}`.
- Run one complete render to create the new cache record for an older project. After that, use `--resume` with the same inputs and settings, or use `--only` to rerender selected scenes if the timeline and shared assets still match. Previews and final renders use separate caches.

See the [workflow guide (Chinese)](references/workflow-guide.md#修订现有项目) for edits and the [render profiles (Chinese)](references/render-profiles.md) for quality, frame rate, and channel choices.

## Troubleshooting

| Symptom | What to check |
|---|---|
| The skill is missing in Codex | Check for `SKILL.md` under `~/.agents/skills/html-explainer/` or the equivalent path in the project. Restart Codex if the update does not appear |
| Chromium fails to launch | Check the local Chrome or Edge installation. For a custom location, set `BROWSER_PATH` to the executable |
| pip reports `IncompleteRead` | The download ended early. Check an existing Python environment first, then install only if dependencies are missing |
| The renderer reports missing consent or a channel mismatch | Run `gate_check.py --project <video-project> --show` and record the chosen channel, or let the render command use the existing record |
| TTS returns `NEXT_ACTION=fill_env` | Fill in the local `tts.env` and rerun with the selected provider and voice |

## Packaging

From the **source checkout**, run `python package_skill.py` to create a ZIP under `dist/`. Add `--with-deps` to bundle the installed `playwright-core`. The target machine still needs Python, Node.js, a browser, and FFmpeg. The archive includes the dependency lockfile, license, and third-party notices.

## Credits and license

This repository is based on Moh's [upstream html-explainer](https://github.com/OneMoh/html-explainer). It retains the original copyright and MIT license. [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) records the sources and terms for the style catalog, GSAP, and other third-party material.
