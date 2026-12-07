"""
Core AI Content Generation Workflow Pipeline.

6 modular stages:
  Stage 1: Input Validation
  Stage 2: Diversity Selection (style, angle, visual theme)
  Stage 3: Written Content Generation (with automatic retry & backoff)
  Stage 4: Quality & Word-Count Verification (500-800 words)
  Stage 5: Visual Asset Generation (with retry + safe fallback)
  Stage 6: Output Packaging & History Recording

Can be imported by server.py OR run directly from the command line:
    python workflow.py "Smart home energy savings" --style auto
"""

from __future__ import annotations

import argparse
import json
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from ai_providers import (
    DemoProvider,
    OpenAIProvider,
    TemporaryProviderError,
    build_svg_visual,
    count_words,
)
from diversity import CONTENT_STYLES, DiversityManager


BASE_DIR = Path(__file__).resolve().parent
DEFAULT_OUTPUT_DIR = BASE_DIR / "outputs"
DEFAULT_HISTORY_PATH = BASE_DIR / "history.json"
MIN_WORDS = 500
MAX_WORDS = 800
SLA_SECONDS = 300  # 5-minute end-to-end requirement


def load_dotenv(env_path: Path) -> None:
    """Read simple KEY=VALUE lines from .env without requiring external libraries."""
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", text.lower()).strip("-")
    return slug[:48] or "topic"


def validate_topic(topic: str) -> str:
    cleaned = " ".join((topic or "").split()).strip()
    if len(cleaned) < 3:
        raise ValueError("Please enter a topic with at least 3 characters.")
    if len(cleaned) > 200:
        raise ValueError("Please keep the topic under 200 characters.")
    return cleaned


def run_with_retry(
    step_name: str,
    fn: Callable[[], Any],
    log: List[Dict[str, Any]],
    max_attempts: int = 3,
    base_delay_sec: float = 0.6,
) -> Tuple[Any, int]:
    """Execute a step with exponential backoff on temporary errors."""
    last_error: Optional[Exception] = None
    for attempt in range(1, max_attempts + 1):
        try:
            result = fn()
            if attempt > 1:
                log.append(
                    {
                        "stage": step_name,
                        "status": "recovered",
                        "message": f"Succeeded on attempt {attempt} of {max_attempts}.",
                    }
                )
            return result, attempt - 1
        except TemporaryProviderError as exc:
            last_error = exc
            if attempt < max_attempts:
                delay = round(base_delay_sec * (2 ** (attempt - 1)), 2)
                log.append(
                    {
                        "stage": step_name,
                        "status": "retrying",
                        "message": (
                            f"Attempt {attempt} failed ({exc}). "
                            f"Waiting {delay}s before retry {attempt + 1}/{max_attempts}..."
                        ),
                    }
                )
                time.sleep(delay)
            else:
                log.append(
                    {
                        "stage": step_name,
                        "status": "failed",
                        "message": f"All {max_attempts} attempts failed: {exc}",
                    }
                )
    assert last_error is not None
    raise last_error


def execute_workflow(
    topic: str,
    requested_style: str = "auto",
    api_key: Optional[str] = None,
    simulate_error: bool = False,
    output_root: Path = DEFAULT_OUTPUT_DIR,
    history_path: Path = DEFAULT_HISTORY_PATH,
    custom_run_folder: Optional[str] = None,
) -> Dict[str, Any]:
    """Run the complete 6-stage content + visual generation workflow."""
    load_dotenv(BASE_DIR / ".env")
    started = time.perf_counter()
    timestamp_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    steps_log: List[Dict[str, Any]] = []
    total_retries = 0

    # --- Stage 1: Validate input ---
    clean_topic = validate_topic(topic)
    steps_log.append(
        {
            "stage": "1. Input Validation",
            "status": "ok",
            "message": f"Validated topic: '{clean_topic}'.",
        }
    )

    # --- Stage 2: Diversity selection ---
    diversity = DiversityManager(history_path)
    profile = diversity.select_profile(clean_topic, requested_style=requested_style)
    steps_log.append(
        {
            "stage": "2. Diversity Engine",
            "status": "ok",
            "message": profile["diversity_note"],
        }
    )

    # Choose provider (Live OpenAI if API key present, else Demo Mode)
    resolved_key = (api_key or os.environ.get("OPENAI_API_KEY") or "").strip()
    if resolved_key:
        provider: Any = OpenAIProvider(
            api_key=resolved_key,
            text_model=os.environ.get("OPENAI_TEXT_MODEL", "gpt-4o-mini"),
            image_model=os.environ.get("OPENAI_IMAGE_MODEL", "dall-e-3"),
        )
    else:
        provider = DemoProvider(simulate_error=simulate_error)

    # --- Stage 3: Written content generation with retry ---
    article_data, text_retries = run_with_retry(
        "3. Written Content Generation",
        lambda: provider.generate_article(clean_topic, profile),
        steps_log,
        max_attempts=3,
        base_delay_sec=0.5 if isinstance(provider, DemoProvider) else 1.5,
    )
    total_retries += text_retries
    title = article_data["title"]
    content_body = article_data["content"]
    image_prompt = article_data["image_prompt"]
    steps_log.append(
        {
            "stage": "3. Written Content Generation",
            "status": "ok",
            "message": f"Generated draft '{title}' using {provider.name}.",
        }
    )

    # --- Stage 4: Word-count quality check (500-800 words) ---
    word_count = count_words(content_body)
    if (word_count < MIN_WORDS or word_count > MAX_WORDS) and hasattr(provider, "adjust_word_count"):
        steps_log.append(
            {
                "stage": "4. Word-Count Guardrail",
                "status": "retrying",
                "message": f"Draft had {word_count} words (outside {MIN_WORDS}-{MAX_WORDS}). Adjusting length...",
            }
        )
        content_body, adjust_retries = run_with_retry(
            "4. Word-Count Guardrail",
            lambda: provider.adjust_word_count(content_body, word_count),
            steps_log,
            max_attempts=2,
            base_delay_sec=1.0,
        )
        total_retries += adjust_retries
        word_count = count_words(content_body)

    word_check_passed = MIN_WORDS <= word_count <= MAX_WORDS
    steps_log.append(
        {
            "stage": "4. Word-Count Guardrail",
            "status": "ok" if word_check_passed else "warning",
            "message": (
                f"Verified word count: {word_count} words "
                f"({'within' if word_check_passed else 'outside'} {MIN_WORDS}-{MAX_WORDS} target)."
            ),
        }
    )

    # --- Stage 5: Visual asset generation with retry + safe fallback ---
    fallback_used = False
    try:
        (image_bytes, image_ext), img_retries = run_with_retry(
            "5. Visual Asset Generation",
            lambda: provider.generate_image(clean_topic, title, image_prompt, profile),
            steps_log,
            max_attempts=3,
            base_delay_sec=0.5 if isinstance(provider, DemoProvider) else 1.5,
        )
        total_retries += img_retries
        steps_log.append(
            {
                "stage": "5. Visual Asset Generation",
                "status": "ok",
                "message": (
                    f"Created {image_ext.upper()} visual using theme "
                    f"'{profile['visual_theme']['label']}'."
                ),
            }
        )
    except Exception as exc:
        fallback_used = True
        image_ext = "svg"
        image_bytes = build_svg_visual(
            topic=clean_topic,
            title=title,
            style_label=profile["style"]["label"],
            angle_label=profile["angle"]["label"],
            visual_theme=profile["visual_theme"],
        )
        steps_log.append(
            {
                "stage": "5. Visual Asset Generation",
                "status": "fallback",
                "message": (
                    f"Image provider failed ({exc}). "
                    "Used built-in SVG editorial fallback so the workflow completed safely."
                ),
            }
        )

    # --- Stage 6: Save output package & update history ---
    run_id = custom_run_folder or f"{datetime.now().strftime('%Y%m%d-%H%M%S')}-{slugify(clean_topic)}"
    run_dir = output_root / run_id
    run_dir.mkdir(parents=True, exist_ok=True)

    image_filename = f"visual.{image_ext}"
    article_filename = "article.md"
    metadata_filename = "metadata.json"

    front_matter = (
        "---\n"
        f'topic: "{clean_topic}"\n'
        f'title: "{title}"\n'
        f'style: "{profile["style"]["label"]}"\n'
        f'writing_angle: "{profile["angle"]["label"]}"\n'
        f'visual_theme: "{profile["visual_theme"]["label"]}"\n'
        f"word_count: {word_count}\n"
        f'provider: "{provider.name}"\n'
        f'generated_at: "{timestamp_iso}"\n'
        f'visual_file: "{image_filename}"\n'
        "---\n\n"
    )
    full_markdown = front_matter + content_body.strip() + f"\n\n---\n\n**Image Prompt Used:** {image_prompt}\n"

    (run_dir / article_filename).write_text(full_markdown, encoding="utf-8")
    (run_dir / image_filename).write_bytes(image_bytes)

    elapsed_sec = round(time.perf_counter() - started, 2)
    within_sla = elapsed_sec <= SLA_SECONDS

    result: Dict[str, Any] = {
        "run_id": run_id,
        "topic": clean_topic,
        "title": title,
        "style": profile["style"]["id"],
        "style_label": profile["style"]["label"],
        "angle": profile["angle"]["id"],
        "angle_label": profile["angle"]["label"],
        "visual_theme_id": profile["visual_theme"]["id"],
        "visual_theme_label": profile["visual_theme"]["label"],
        "diversity_note": profile["diversity_note"],
        "word_count": word_count,
        "word_count_valid": word_check_passed,
        "provider": provider.name,
        "fallback_used": fallback_used,
        "retries": total_retries,
        "elapsed_seconds": elapsed_sec,
        "within_5min_sla": within_sla,
        "generated_at": timestamp_iso,
        "image_prompt": image_prompt,
        "content_markdown": content_body,
        "files": {
            "folder": str(run_dir),
            "article": article_filename,
            "image": image_filename,
            "metadata": metadata_filename,
        },
        "steps": steps_log,
    }

    steps_log.append(
        {
            "stage": "6. Output Packaging",
            "status": "ok",
            "message": f"Saved {article_filename}, {image_filename}, and {metadata_filename} in {elapsed_sec}s.",
        }
    )

    (run_dir / metadata_filename).write_text(json.dumps(result, indent=2), encoding="utf-8")

    diversity.record_run(
        {
            "run_id": run_id,
            "topic": clean_topic,
            "title": title,
            "style": profile["style"]["id"],
            "style_label": profile["style"]["label"],
            "angle": profile["angle"]["id"],
            "angle_label": profile["angle"]["label"],
            "visual_theme_id": profile["visual_theme"]["id"],
            "visual_theme_label": profile["visual_theme"]["label"],
            "word_count": word_count,
            "elapsed_seconds": elapsed_sec,
            "retries": total_retries,
            "image_file": image_filename,
            "generated_at": timestamp_iso,
        }
    )

    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the AI Content Generation Workflow from CLI.")
    parser.add_argument("topic", help="Topic to generate content and a visual for.")
    parser.add_argument(
        "--style",
        default="auto",
        choices=["auto", *CONTENT_STYLES.keys()],
        help="Content format/style (default: auto).",
    )
    parser.add_argument(
        "--simulate-error",
        action="store_true",
        help="Simulate one temporary AI error to demonstrate automatic retry.",
    )
    args = parser.parse_args()

    res = execute_workflow(
        topic=args.topic,
        requested_style=args.style,
        simulate_error=args.simulate_error,
    )
    print(f"\nDone in {res['elapsed_seconds']}s!")
    print(f"Title        : {res['title']}")
    print(f"Style        : {res['style_label']} ({res['angle_label']})")
    print(f"Visual Theme : {res['visual_theme_label']}")
    print(f"Word Count   : {res['word_count']} words (valid 500-800: {res['word_count_valid']})")
    print(f"Retries      : {res['retries']}")
    print(f"Saved To     : {res['files']['folder']}\n")


if __name__ == "__main__":
    main()
