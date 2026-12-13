"""Copy prompt kits into the Claude skill's references folder, and build a zip for upload."""
import pathlib
import shutil

root = pathlib.Path(__file__).resolve().parent.parent
skill = root / "integrations" / "claude-skill" / "genai-assurance"
ref = skill / "references"
ref.mkdir(exist_ok=True)
for f in sorted((root / "prompt-kits").glob("0*.md")):
    shutil.copy(f, ref / f.name)
    print("copied", f.name)
for f in ("controls.yaml", "tiering_rules.yaml"):
    shutil.copy(root / "src" / "genai_assurance" / "data" / f, ref / f)
    print("copied", f)
out = shutil.make_archive(str(root / "dist" / "genai-assurance-skill"), "zip",
                          root_dir=skill.parent, base_dir=skill.name)
print("built", out)
