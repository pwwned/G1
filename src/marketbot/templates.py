from __future__ import annotations

from pathlib import Path

import yaml
import jinja2


class TemplateEngine:
    """Load and render content templates from YAML files."""

    def __init__(self, templates_dir: str = "templates"):
        self.templates_dir = Path(templates_dir)

    def list_templates(self) -> list[str]:
        if not self.templates_dir.exists():
            return []
        return [f.stem for f in self.templates_dir.glob("*.yaml")]

    def load(self, name: str) -> dict:
        path = self.templates_dir / f"{name}.yaml"
        if not path.exists():
            raise FileNotFoundError(f"Template '{name}' not found at {path}")
        with open(path) as f:
            return yaml.safe_load(f)

    def render(self, name: str, **variables) -> str:
        template_data = self.load(name)
        text_template = template_data.get("text", "")

        # Merge default variables with provided ones
        defaults = template_data.get("variables", {})
        merged = {**defaults, **variables}

        env = jinja2.Environment(autoescape=False)
        tmpl = env.from_string(text_template)
        return tmpl.render(**merged)
