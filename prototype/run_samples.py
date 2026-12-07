"""
Generates 3 diverse sample outputs directly into ../samples/ using the workflow engine.
Run with:
    python run_samples.py
"""

from __future__ import annotations

from pathlib import Path
from workflow import execute_workflow


SAMPLES = [
    {
        "folder": "01-meeting-overload-guide",
        "topic": "Reducing AI-era meeting overload for remote teams",
        "style": "guide",
        "simulate_error": False,
    },
    {
        "folder": "02-home-solar-trends",
        "topic": "Smart home solar and battery savings for everyday families",
        "style": "trend_analysis",
        "simulate_error": False,
    },
    {
        "folder": "03-customer-onboarding-opinion",
        "topic": "Simplifying customer onboarding for small businesses",
        "style": "opinion",
        "simulate_error": True,  # Demonstrates automatic retry recovery in metadata log
    },
]


def main() -> None:
    repo_root = Path(__file__).resolve().parent.parent
    samples_dir = repo_root / "samples"
    sample_history = samples_dir / "_sample_history.json"
    if sample_history.exists():
        sample_history.unlink()

    print("Generating 3 diverse sample outputs...\n")
    for item in SAMPLES:
        result = execute_workflow(
            topic=item["topic"],
            requested_style=item["style"],
            simulate_error=item["simulate_error"],
            output_root=samples_dir,
            history_path=sample_history,
            custom_run_folder=item["folder"],
        )
        status = "PASS" if result["word_count_valid"] else "CHECK"
        print(
            f"[{status}] {item['folder']}\n"
            f"       Title  : {result['title']}\n"
            f"       Style  : {result['style_label']} | Angle: {result['angle_label']}\n"
            f"       Visual : {result['visual_theme_label']}\n"
            f"       Words  : {result['word_count']} words | Time: {result['elapsed_seconds']}s | Retries: {result['retries']}\n"
        )

    if sample_history.exists():
        sample_history.unlink()
    print(f"All 3 sample bundles saved to: {samples_dir}")


if __name__ == "__main__":
    main()
