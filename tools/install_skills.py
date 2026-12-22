"""Install only vstack-owned skills. Bundle a portable bootstrap with vstack-init."""

import argparse
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from bootstrap import resources

MARKER = ".vstack-owned"


def install(target, uninstall=False):
    base = Path(target).expanduser().resolve()
    skills = sorted((ROOT / "skills").glob("*/SKILL.md"))
    for skill in skills:
        dest = base / skill.parent.name
        if dest.is_symlink() or dest.resolve() != dest:
            raise ValueError(f"Linked skill directory: {dest}")
        if dest.exists() and not (dest / MARKER).is_file():
            if uninstall:
                continue
            raise ValueError(f"Skill already exists outside vstack: {dest}")
    for skill in skills:
        dest = base / skill.parent.name
        if uninstall:
            if (dest / MARKER).is_file():
                shutil.rmtree(dest)
            continue
        shutil.copytree(skill.parent, dest, dirs_exist_ok=True)
        (dest / MARKER).touch()
        if dest.name == "vstack-init":
            bundle = dest / "bundle"
            bundle.mkdir(exist_ok=True)
            shutil.copyfile(ROOT / "bootstrap.py", bundle / "bootstrap.py")
            for src, rel in resources():
                out = bundle / rel if rel.parts[0] == "tools" else bundle / "templates" / rel
                out.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, out)
    print(f"{'Uninstalled' if uninstall else 'Installed'} vstack in {base}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", "--target-dir", default="~/.claude/skills")
    parser.add_argument("--uninstall", action="store_true")
    install(**vars(parser.parse_args()))
