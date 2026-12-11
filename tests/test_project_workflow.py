"""覆盖 Agent 实际调用的离线项目流程。"""

import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
ENV = {**os.environ, "PYTHONUTF8": "1", "PY": sys.executable}
sys.path.insert(0, str(SCRIPTS))
from qc_check import count_video_frames, ffmpeg_exe
import setup_env


def run(*args):
    """无交互执行 CLI，保留退出码和诊断。"""
    return subprocess.run(args, cwd=ROOT, input="", capture_output=True, encoding="utf-8",
                          env=ENV, timeout=120)


def write_json(path, data):
    """写入测试项目配置。"""
    path.write_text(json.dumps(data), encoding="utf-8")


class ProjectWorkflow(unittest.TestCase):
    def setUp(self):
        """为每项测试隔离项目和输出。"""
        tmp = tempfile.TemporaryDirectory(prefix="html-explainer-test-")
        self.addCleanup(tmp.cleanup)
        self.project = Path(tmp.name)

    def check_ok(self, result):
        """在失败时显示 CLI 的输出。"""
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_stage_checks(self):
        """场景制作无需渲染通道，实际渲染需要合法选择。"""
        def check(phase):
            """运行指定阶段的确认检查。"""
            return run(sys.executable, SCRIPTS / "gate_check.py",
                       "--project", self.project, "--phase", phase)

        write_json(self.project / "consent.json", {
            key: {"choice": "fixture", "decided_by": "user"}
            for key in ("theme", "style", "form", "voice", "duration_sec", "cover")
        })
        self.check_ok(check("scenes"))
        self.assertNotEqual(check("render").returncode, 0)
        for value in (None, "svg", "jpeg q0"):
            with self.subTest(value=value):
                write_json(self.project / "consent.json", {
                    "_override": "user-said-you-decide",
                    "render_channel": {"choice": value, "decided_by": "user"},
                })
                self.assertNotEqual(check("render").returncode, 0)

    def test_agent_tts_preserves_english_voice(self):
        """缺少明确音色时停止配置，并保留项目原音色。"""
        project_file = self.project / "project.json"
        original = {"lang": "en", "provider": "edge", "voice": "en-US-GuyNeural"}
        write_json(project_file, original)
        result = run(sys.executable, SCRIPTS / "tts_setup.py",
                     "--project", self.project, "--provider", "edge")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("NEXT_ACTION=ask_user_voice", result.stdout)
        self.assertEqual(json.loads(project_file.read_text(encoding="utf-8")), original)
        self.check_ok(run(sys.executable, SCRIPTS / "tts_setup.py", "--project", self.project,
                          "--provider", "edge", "--voice", "en-US-AriaNeural"))
        self.assertEqual(json.loads(project_file.read_text(encoding="utf-8"))["voice"], "en-US-AriaNeural")

    def test_setup_installs_edge_only_when_selected(self):
        """检查安装命令，确认下载的依赖与明确选择的引擎一致。"""
        cases = (([], False), (["--provider", "volcano"], False), (["--provider", "edge"], True))
        for flags, needs_edge in cases:
            with self.subTest(flags=flags):
                with patch.object(sys, "argv", ["setup_env.py", "--install", *flags]), \
                        patch.object(setup_env, "command", return_value=(False, "")) as probe, \
                        patch.object(setup_env, "find_node", return_value=None), \
                        patch.object(setup_env, "install") as install, \
                        patch("builtins.print"):
                    setup_env.main()
                pip_args = install.call_args.args[0]
                self.assertEqual(any(str(arg).startswith("edge-tts==") for arg in pip_args), needs_edge)
                self.assertEqual("import edge_tts" in probe.call_args_list[0].args[0][-1], needs_edge)

    def test_volcano_build_starts_without_edge(self):
        """关闭第三方包加载，验证火山入口及 Edge 的缺依赖提示。"""
        write_json(self.project / "project.json", {"provider": "volcano"})
        write_json(self.project / "narration.json", [])
        args = (sys.executable, "-S", SCRIPTS / "tts_build.py", "--project", self.project)
        self.check_ok(run(*args, "--provider", "volcano", "--voice", "zh_male_m191_uranus_bigtts"))
        manifest = self.project / "audio-manifest.json"
        self.assertEqual(json.loads(manifest.read_text(encoding="utf-8"))["provider"], "volcano")
        edge = run(*args, "--provider", "edge", "--voice", "zh-CN-YunxiNeural")
        self.assertNotEqual(edge.returncode, 0)
        self.assertIn("setup_env.py --install --provider edge", edge.stderr)

    def test_new_project_waits_for_voice_confirmation(self):
        """建项后验证未选、未确认、不匹配及已确认的火山音色。"""
        self.check_ok(run(sys.executable, SCRIPTS / "new_project.py", self.project, "voice-fixture"))
        write_json(self.project / "narration.json", [])
        cfg = json.loads((self.project / "project.json").read_text(encoding="utf-8"))
        self.assertFalse(cfg.get("voice"))
        consent_path = self.project / "consent.json"
        self.assertFalse(json.loads(consent_path.read_text(encoding="utf-8"))["voice"]["choice"])
        args = (sys.executable, "-S", SCRIPTS / "tts_build.py", "--project", self.project)
        voice = "zh_male_m191_uranus_bigtts"
        for options in (("--provider", "volcano"), ("--provider", "volcano", "--voice", voice)):
            rejected = run(*args, *options)
            self.assertNotEqual(rejected.returncode, 0)
            self.assertIn("NEXT_ACTION=ask_user_voice", rejected.stdout)
        self.assertFalse((self.project / "audio-manifest.json").is_file())

        choice = {"provider": "volcano", "voice": voice}
        write_json(consent_path, {"voice": {"choice": choice, "decided_by": "user"}})
        mismatch = run(sys.executable, SCRIPTS / "tts_setup.py", "--project", self.project,
                       "--provider", "edge", "--voice", "zh-CN-YunxiNeural")
        self.assertNotEqual(mismatch.returncode, 0)
        self.assertIn("NEXT_ACTION=ask_user_voice", mismatch.stdout)
        mismatch = run(*args, "--provider", "volcano", "--voice", "unconfirmed-voice")
        self.assertNotEqual(mismatch.returncode, 0)
        self.assertIn("NEXT_ACTION=ask_user_voice", mismatch.stdout)
        self.check_ok(run(*args, "--provider", "volcano", "--voice", voice))
        manifest = json.loads((self.project / "audio-manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["voice"], voice)

    def test_packaging_excludes_local_projects(self):
        """发布包只包含 Skill 交付物，并保留依赖锁。"""
        for filename in ("package_skill.py", "SKILL.md", "node/package.json", "node/package-lock.json"):
            dest = self.project / filename
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / filename, dest)
        for filename in (".scratch/demo/project.json", ".venv/pyvenv.cfg", "demo/credential-fixture.json"):
            dest = self.project / filename
            dest.parent.mkdir(parents=True, exist_ok=True)
            write_json(dest, {"fixture": True})
        archive = self.project / "bundle.zip"
        self.check_ok(run(sys.executable, self.project / "package_skill.py", "--out", archive))
        with ZipFile(archive) as bundle:
            self.assertEqual(set(bundle.namelist()), {
                "html-explainer/SKILL.md", "html-explainer/node/package.json",
                "html-explainer/node/package-lock.json",
            })

    @unittest.skipUnless(os.environ.get("HX_TEST_RENDER"), "设置 HX_TEST_RENDER=1 运行浏览器实测")
    def test_render_rate_and_cache(self):
        """用实际浏览器与 FFmpeg 验证帧率、确认、续渲及预览隔离。"""
        frames = self.project / "frames"
        frames.mkdir()
        shutil.copyfile(ROOT / "assets" / "gsap.min.js", frames / "gsap.min.js")
        html = frames / "intro.html"
        html.write_text(
            '<p>Fixture</p><script src="gsap.min.js"></script>'
            '<script>window.__tl=gsap.timeline({paused:true}).to("p",{x:30,duration:1});</script>',
            encoding="utf-8",
        )
        write_json(self.project / "project.json", {
            "slug": "sample", "order": ["intro"], "width": 160, "height": 90, "fps": 30,
        })
        write_json(self.project / "layout.json", {
            "intro": {"duration_sec": 1}, "_total": {"fps": 30, "total_frames": 30},
        })

        def render(*args):
            """调用 Skill 渲染器，固定小画布与单 worker。"""
            return run("node", SCRIPTS / "render_video.mjs", self.project, "--shutter", "0",
                       "--workers", "1", *args)

        denied = render("--fps", "60")
        self.assertNotEqual(denied.returncode, 0)
        self.assertIn("consent.json", denied.stderr)
        write_json(self.project / "consent.json", {
            "render_channel": {"choice": "png-fast", "decided_by": "user"},
        })
        self.assertNotEqual(render("--jpeg", "--jpeg-quality", "95").returncode, 0)
        self.check_ok(render("--profile", "final", "--scale", "1"))
        video = self.project / "out" / "sample.mp4"
        ffmpeg = ffmpeg_exe()
        info = run(ffmpeg, "-hide_banner", "-i", video).stderr
        self.assertRegex(info, r"Video: .*\b60 fps\b")
        duration = re.search(r"Duration: 00:00:(\d+\.\d+)", info)
        self.assertIsNotNone(duration, info)
        self.assertAlmostEqual(float(duration[1]), 1.0)
        self.assertEqual(count_video_frames(ffmpeg, video), 60)
        frame = self.project / "render" / "frames" / "f_000060.png"
        saved_frame = frame.read_bytes()
        self.check_ok(render("--preview", "0.1", "--scale", "2"))
        preview = self.project / "out" / "preview.mp4"
        preview_info = run(ffmpeg, "-hide_banner", "-i", preview).stderr
        self.assertRegex(preview_info, r"Video: .*\b320x180\b")
        self.assertEqual(frame.read_bytes(), saved_frame)
        self.check_ok(render("--fps", "60", "--resume"))
        self.check_ok(render("--fps", "60", "--mux-only"))
        html.write_text(html.read_text(encoding="utf-8").replace("Fixture", "Edited"), encoding="utf-8")
        self.assertNotEqual(render("--fps", "60", "--resume").returncode, 0)
        self.check_ok(render("--fps", "60", "--only", "intro"))


if __name__ == "__main__":
    unittest.main()
