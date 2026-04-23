"""Skills system - load and run Claw skills from workspace/Skills/"""
import os, json, importlib.util, importlib
from typing import Dict, Any

class Skill:
    def __init__(self, name: str, description: str, code: str, enabled: bool = True):
        self.name = name
        self.description = description
        self.code = code
        self.enabled = enabled

def load_skills(skills_dir: str = None) -> Dict[str, Skill]:
    """Load all skills from directory."""
    skills = {}
    if not skills_dir:
        ws = os.environ.get("CLAW_WORKSPACE", os.path.expanduser("~/claw_workspace"))
        skills_dir = os.path.join(ws, "Skills")
    if not os.path.exists(skills_dir):
        return skills
    for fname in os.listdir(skills_dir):
        fpath = os.path.join(skills_dir, fname)
        if os.path.isdir(fpath):
            skill_md = os.path.join(fpath, "SKILL.md")
            if os.path.exists(skill_md):
                with open(skill_md, "r") as f: content = f.read()
                # parse frontmatter
                if content.startswith("---"):
                    end = content.find("---", 3)
                    if end > 0:
                        fm = content[3:end].strip()
                        name = fname.replace("-", " ").title()
                        desc = ""
                        for line in fm.split("\n"):
                            if line.startswith("description:"): desc = line.split(":",1)[1].strip()
                        skills[fname] = Skill(name, desc, content)
    return skills

def run_skill(skill_name: str, args: Dict, skills_dir: str = None) -> str:
    skills = load_skills(skills_dir)
    if skill_name not in skills:
        return f"Skill not found: {skill_name}"
    skill = skills[skill_name]
    return f"Skill '{skill.name}': {skill.description}"
