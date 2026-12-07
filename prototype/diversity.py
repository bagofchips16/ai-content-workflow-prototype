"""
Diversity Engine for the AI Content Generation Workflow.

This module makes sure repeated runs do not all sound or look the same.
It reads recent runs from history.json and rotates:
  1. Content format/style (guide, article, opinion, trend_analysis)
  2. Writing angle (how the topic is framed)
  3. Visual theme & color palette (how the generated image looks)
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Dict, List


CONTENT_STYLES: Dict[str, Dict[str, str]] = {
    "guide": {
        "id": "guide",
        "label": "Practical Guide",
        "description": "Step-by-step actionable playbook with clear checklists and next steps.",
    },
    "article": {
        "id": "article",
        "label": "Feature Article",
        "description": "Informative, well-rounded explainer combining context, examples, and takeaways.",
    },
    "opinion": {
        "id": "opinion",
        "label": "Opinion / Point of View",
        "description": "Clear, thoughtful editorial perspective that challenges common assumptions.",
    },
    "trend_analysis": {
        "id": "trend_analysis",
        "label": "Trend Analysis",
        "description": "Data-minded look at emerging shifts, key drivers, risks, and what comes next.",
    },
}


WRITING_ANGLES: List[Dict[str, str]] = [
    {
        "id": "practical_playbook",
        "label": "Practical Playbook",
        "guidance": "Focus on concrete habits, simple frameworks, and actions a reader can try this week.",
    },
    {
        "id": "myth_vs_reality",
        "label": "Myth vs. Reality",
        "guidance": "Contrast popular misconceptions with what actually works in real-world practice.",
    },
    {
        "id": "executive_brief",
        "label": "Strategic Overview",
        "guidance": "Highlight trade-offs, decision criteria, and measurable outcomes for busy leaders.",
    },
    {
        "id": "human_centered",
        "label": "Human-Centered Lens",
        "guidance": "Emphasize day-to-day human impact, team experience, and sustainable adoption.",
    },
    {
        "id": "future_ready",
        "label": "Future-Ready Outlook",
        "guidance": "Connect today's early signals to what teams should prepare for over the next 12 to 24 months.",
    },
]


VISUAL_THEMES: List[Dict[str, Any]] = [
    {
        "id": "editorial_ocean",
        "label": "Clean Editorial Illustration (Ocean & Coral)",
        "motif": "editorial_cards",
        "prompt_style": (
            "clean modern editorial vector illustration, calm slate blue and deep navy tones "
            "with warm coral accents, crisp geometric shapes, generous negative space, landscape 16:9"
        ),
        "colors": {
            "bg_start": "#0F172A",
            "bg_end": "#1E3A5F",
            "surface": "#1E293B",
            "primary": "#38BDF8",
            "accent": "#FB7185",
            "muted": "#94A3B8",
            "text": "#F8FAFC",
        },
    },
    {
        "id": "warm_isometric",
        "label": "Warm Geometric Isometric (Terracotta & Cream)",
        "motif": "isometric_blocks",
        "prompt_style": (
            "warm minimalist geometric isometric illustration, cream paper background, "
            "terracotta orange, deep teal, and soft sand accents, flat modern print aesthetic, landscape 16:9"
        ),
        "colors": {
            "bg_start": "#FFFBEB",
            "bg_end": "#FEF3C7",
            "surface": "#FFFFFF",
            "primary": "#D97706",
            "accent": "#0F766E",
            "muted": "#78716C",
            "text": "#1C1917",
        },
    },
    {
        "id": "forest_swiss",
        "label": "Minimalist Swiss Poster (Forest & Mint)",
        "motif": "trend_waves",
        "prompt_style": (
            "bold Swiss editorial graphic design, deep forest green background, fresh mint "
            "and soft gold geometric curves, clean typographic rhythm without text clutter, landscape 16:9"
        ),
        "colors": {
            "bg_start": "#064E3B",
            "bg_end": "#065F46",
            "surface": "#047857",
            "primary": "#34D399",
            "accent": "#FBBF24",
            "muted": "#A7F3D0",
            "text": "#ECFDF5",
        },
    },
    {
        "id": "indigo_collage",
        "label": "Modern Perspective Collage (Indigo & Amber)",
        "motif": "balance_split",
        "prompt_style": (
            "contemporary editorial collage art, deep indigo and violet gradient, glowing amber "
            "highlights, clean architectural lines and abstract symbolic forms, landscape 16:9"
        ),
        "colors": {
            "bg_start": "#1E1B4B",
            "bg_end": "#312E81",
            "surface": "#3730A3",
            "primary": "#A78BFA",
            "accent": "#F59E0B",
            "muted": "#C7D2FE",
            "text": "#EEF2FF",
        },
    },
]


class DiversityManager:
    """Tracks past runs and chooses fresh combinations of style, angle, and visual theme."""

    def __init__(self, history_path: Path):
        self.history_path = history_path

    def load_history(self) -> List[Dict[str, Any]]:
        if not self.history_path.exists():
            return []
        try:
            data = json.loads(self.history_path.read_text(encoding="utf-8"))
            return data if isinstance(data, list) else []
        except (json.JSONDecodeError, OSError):
            return []

    def record_run(self, entry: Dict[str, Any]) -> None:
        history = self.load_history()
        history.append(entry)
        # Keep the 50 most recent runs so the history file stays compact.
        history = history[-50:]
        self.history_path.parent.mkdir(parents=True, exist_ok=True)
        self.history_path.write_text(json.dumps(history, indent=2), encoding="utf-8")

    def select_profile(self, topic: str, requested_style: str = "auto") -> Dict[str, Any]:
        """Choose content style, writing angle, and visual theme while avoiding recent repeats."""
        history = self.load_history()
        normalized_topic = topic.strip().lower()
        topic_hash = int(hashlib.sha256(normalized_topic.encode("utf-8")).hexdigest()[:8], 16)

        recent_styles = [row.get("style") for row in history[-3:]]
        recent_angles = [row.get("angle") for row in history[-3:]]
        recent_themes = [row.get("visual_theme_id") for row in history[-3:]]

        # Also check runs for the exact same topic so re-running a topic yields fresh variety.
        same_topic_runs = [
            row for row in history if str(row.get("topic", "")).strip().lower() == normalized_topic
        ]
        same_topic_styles = {row.get("style") for row in same_topic_runs}
        same_topic_angles = {row.get("angle") for row in same_topic_runs}
        same_topic_themes = {row.get("visual_theme_id") for row in same_topic_runs}

        # 1. Pick content style
        requested = (requested_style or "auto").strip().lower()
        if requested in CONTENT_STYLES:
            selected_style = CONTENT_STYLES[requested]
            style_reason = f"User explicitly chose '{selected_style['label']}'."
        else:
            style_ids = list(CONTENT_STYLES.keys())
            candidates = [
                sid for sid in style_ids if sid not in recent_styles[-2:] and sid not in same_topic_styles
            ]
            if not candidates:
                candidates = [sid for sid in style_ids if sid not in recent_styles[-1:]] or style_ids
            chosen_id = candidates[(topic_hash + len(history)) % len(candidates)]
            selected_style = CONTENT_STYLES[chosen_id]
            style_reason = (
                f"Auto-rotated to '{selected_style['label']}' to stay diverse from recent runs."
            )

        # 2. Pick writing angle
        angle_candidates = [
            a for a in WRITING_ANGLES if a["id"] not in recent_angles[-2:] and a["id"] not in same_topic_angles
        ]
        if not angle_candidates:
            angle_candidates = [a for a in WRITING_ANGLES if a["id"] not in recent_angles[-1:]] or WRITING_ANGLES
        selected_angle = angle_candidates[(topic_hash + len(history) * 3) % len(angle_candidates)]

        # 3. Pick visual theme
        theme_candidates = [
            t
            for t in VISUAL_THEMES
            if t["id"] not in recent_themes[-2:] and t["id"] not in same_topic_themes
        ]
        if not theme_candidates:
            theme_candidates = [
                t for t in VISUAL_THEMES if t["id"] not in recent_themes[-1:]
            ] or VISUAL_THEMES
        selected_theme = theme_candidates[(topic_hash + len(history) * 5) % len(theme_candidates)]

        return {
            "style": selected_style,
            "angle": selected_angle,
            "visual_theme": selected_theme,
            "diversity_note": (
                f"{style_reason} Paired with angle '{selected_angle['label']}' "
                f"and visual style '{selected_theme['label']}'."
            ),
            "prior_runs_checked": len(history),
        }
