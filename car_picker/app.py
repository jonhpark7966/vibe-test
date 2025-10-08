"""Gradio-based quiz app for randomly guessing car models from a scraped car image dataset."""

from __future__ import annotations

import random
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import gradio as gr
from PIL import Image

DATA_ROOT = Path(__file__).resolve().parent / "data"
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
YEAR_PATTERN = re.compile(r"^\d{4}$")


@dataclass
class CarDataset:
    label_to_images: Dict[str, List[Path]]

    @property
    def labels(self) -> List[str]:
        return list(self.label_to_images.keys())


def normalise_token(token: str) -> str:
    return token.replace("-", " ").strip()


def parse_filename(path: Path) -> Optional[Tuple[str, str, str]]:
    """Extract (make, model, year) tuple from a dataset filename."""
    parts = path.stem.split("_")
    if len(parts) < 3:
        return None

    year_index = next(
        (idx for idx, part in enumerate(parts) if YEAR_PATTERN.match(part)), None
    )
    if year_index is None or year_index < 2:
        return None

    make = normalise_token(parts[0])
    model_tokens = [normalise_token(token) for token in parts[1:year_index]]
    model = " ".join(token for token in model_tokens if token)
    year = parts[year_index]

    if not make or not model:
        return None

    return make, model, year


def load_dataset(image_root: Path = DATA_ROOT) -> CarDataset:
    if not image_root.exists():
        raise FileNotFoundError(
            f"Data directory {image_root} is missing. Copy the dataset into this folder first."
        )

    label_to_images: Dict[str, List[Path]] = {}
    skipped_files = 0
    for image_path in image_root.rglob("*"):
        if not image_path.is_file():
            continue
        if image_path.suffix.lower() not in IMAGE_EXTENSIONS:
            continue

        parsed = parse_filename(image_path)
        if parsed is None:
            skipped_files += 1
            continue

        make, model, year = parsed
        label = f"{make} {model} {year}"
        label_to_images.setdefault(label, []).append(image_path)

    # Filter out any labels without images (should not happen but keeps things tidy).
    label_to_images = {
        label: paths for label, paths in label_to_images.items() if paths
    }

    if not label_to_images:
        raise RuntimeError(
            f"No image files found under {image_root}. Make sure the archives were extracted."
        )

    if len(label_to_images) < 2:
        raise RuntimeError("At least two different car classes are required to run the game.")

    if skipped_files:
        print(f"[INFO] Skipped {skipped_files} files that lacked make/model/year information.")

    return CarDataset(label_to_images=label_to_images)


def load_image(image_path: Path) -> Image.Image:
    with Image.open(image_path) as img:
        return img.convert("RGB")


def format_scoreboard(state: dict) -> str:
    score = state["score"]
    total = state["total_questions"]
    if total == 0:
        return "**Score:** no questions answered yet."
    return f"**Score:** {score} / {total} (accuracy {score / total:.0%})"


def prepare_round(state: dict) -> Tuple[dict, Image.Image, List[str]]:
    labels = state["labels"]
    label_to_images = state["label_to_images"]

    correct_label = random.choice(labels)
    correct_image_path = random.choice(label_to_images[correct_label])

    distractor_pool = [label for label in labels if label != correct_label]
    if distractor_pool:
        # Try to provide 9 distractors; fall back to whatever is available.
        distractor_count = min(9, len(distractor_pool))
        distractors = random.sample(distractor_pool, distractor_count)
    else:
        distractors = []

    options = distractors + [correct_label]
    random.shuffle(options)

    state.update(
        {
            "correct_label": correct_label,
            "correct_image": correct_image_path,
            "options": options,
        }
    )

    image = load_image(correct_image_path)
    return state, image, options


def start_new_game(state: dict) -> Tuple[dict, Image.Image, dict, str, str]:
    state = initial_state(state["label_to_images"])
    state, image, options = prepare_round(state)
    return (
        state,
        image,
        gr.update(choices=options, value=None),
        format_scoreboard(state),
        "Look at the car photo and pick the correct model!",
    )


def handle_submission(
    selected_label: str | None, state: dict
) -> Tuple[dict, Image.Image, dict, str, str]:
    if not state.get("options"):
        state, image, options = prepare_round(state)
        return (
            state,
            image,
            gr.update(choices=options, value=None),
            format_scoreboard(state),
            "Loading the next round. Please try again.",
        )

    if not selected_label:
        image = load_image(state["correct_image"])
        return (
            state,
            image,
            gr.update(choices=state["options"], value=None),
            format_scoreboard(state),
            "Choose an answer before submitting.",
        )

    correct_label = state["correct_label"]
    correct_was_chosen = selected_label == correct_label

    state["total_questions"] += 1
    if correct_was_chosen:
        state["score"] += 1
        feedback = f"Correct! {correct_label}."
    else:
        feedback = f"Not quite. The answer was {correct_label}."

    state, image, options = prepare_round(state)

    return (
        state,
        image,
        gr.update(choices=options, value=None),
        format_scoreboard(state),
        feedback,
    )


def initial_state(label_to_images: Dict[str, List[Path]]) -> dict:
    return {
        "label_to_images": label_to_images,
        "labels": list(label_to_images.keys()),
        "score": 0,
        "total_questions": 0,
        "correct_label": None,
        "correct_image": None,
        "options": [],
    }


def build_app():
    try:
        dataset = load_dataset()
        dataset_error = None
    except Exception as exc:  # pylint: disable=broad-except
        dataset = None
        dataset_error = str(exc)

    with gr.Blocks(title="Car Picker Quiz") as demo:
        gr.Markdown("# Car Picker Quiz\nGuess the car model shown in each photo.")

        if dataset is None:
            gr.Markdown(
                f"**Failed to load the dataset.**\n\nError message: `{dataset_error}`\n\n"
                "1. Download the scraped car image dataset referenced in the README.\n"
                "2. Extract it so the images live under `car_picker/data/`.\n"
                "3. Launch the app again afterwards."
            )
            return demo

        state = gr.State(initial_state(dataset.label_to_images))

        with gr.Row():
            image_display = gr.Image(
                label="Which car model is this?",
                type="pil",
                height=400,
            )
            with gr.Column():
                options = gr.Radio(
                    label="Choices (up to 10 random models)",
                    choices=[],
                    interactive=True,
                )
                submit_button = gr.Button("Submit answer", variant="primary")
                reset_button = gr.Button("Restart game")

        scoreboard = gr.Markdown("**Score:** no questions answered yet.")
        feedback = gr.Markdown("Preparing the first round...")

        demo.load(
            start_new_game,
            inputs=state,
            outputs=[state, image_display, options, scoreboard, feedback],
        )
        submit_button.click(
            handle_submission,
            inputs=[options, state],
            outputs=[state, image_display, options, scoreboard, feedback],
        )
        reset_button.click(
            start_new_game,
            inputs=state,
            outputs=[state, image_display, options, scoreboard, feedback],
        )

    return demo


if __name__ == "__main__":
    app = build_app()
    app.launch()
