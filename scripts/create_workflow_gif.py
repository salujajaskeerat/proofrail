"""Render the repository's compact workflow explainer GIF."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "public" / "proofrail-workflow.gif"
BACKGROUND = ROOT / "public" / "proofrail-social.png"
SIZE = (960, 540)
FRAMES_PER_STAGE = 10
STAGES = (
    ("01  CONTRACT", "Source-linked\nterms", "Article IV §4.2(a)"),
    ("02  REVIEW", "Approval\nrequired", "Human checkpoint"),
    ("03  PROOF", "Exact\nreconciliation", "$3M = LP + GP"),
)


def font(size: int, *, serif: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    filename = "DejaVuSerif.ttf" if serif else "DejaVuSans.ttf"
    path = Path("/usr/share/fonts/truetype/dejavu") / filename
    return ImageFont.truetype(path, size) if path.exists() else ImageFont.load_default()


def card(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    stage: tuple[str, str, str],
    active: bool,
) -> None:
    fill = (28, 54, 43, 230) if active else (251, 248, 238, 218)
    outline = (208, 177, 101, 255) if active else (207, 210, 198, 220)
    text = (255, 254, 249, 255) if active else (27, 43, 35, 255)
    muted = (215, 227, 215, 255) if active else (98, 113, 105, 255)
    draw.rounded_rectangle(box, radius=16, fill=fill, outline=outline, width=2)
    left, top, _, _ = box
    draw.text((left + 22, top + 22), stage[0], font=font(12), fill=muted)
    draw.multiline_text(
        (left + 22, top + 53), stage[1], font=font(20, serif=True), fill=text, spacing=0
    )
    draw.text((left + 22, top + 106), stage[2], font=font(13), fill=muted)


def frame(index: int, background: Image.Image) -> Image.Image:
    stage_index = min(index // FRAMES_PER_STAGE, len(STAGES) - 1)
    progress = (index % FRAMES_PER_STAGE) / FRAMES_PER_STAGE
    image = background.copy()
    draw = ImageDraw.Draw(image, "RGBA")
    draw.rectangle((0, 0, *SIZE), fill=(244, 241, 231, 190))

    draw.text((48, 40), "PROOFRAIL", font=font(16), fill=(27, 43, 35, 255))
    draw.text(
        (48, 69),
        "A decision is only useful when it can be reproduced.",
        font=font(28, serif=True),
        fill=(27, 43, 35, 255),
    )
    draw.text(
        (48, 112),
        "CONTRACT  →  HUMAN REVIEW  →  DETERMINISTIC PROOF",
        font=font(11),
        fill=(40, 92, 71, 255),
    )

    boxes = ((48, 185, 304, 326), (352, 185, 608, 326), (656, 185, 912, 326))
    for position, stage in zip(boxes, STAGES, strict=True):
        card(draw, position, stage, STAGES.index(stage) == stage_index)

    centers = (304, 608)
    for lane, start in enumerate(centers):
        end = start + 48
        draw.line((start + 8, 255, end - 8, 255), fill=(96, 122, 103, 180), width=2)
        if lane < stage_index or lane == stage_index:
            dot_progress = progress if lane == stage_index else 0.82
            dot_x = int(start + 12 + dot_progress * 30)
            draw.ellipse((dot_x - 7, 248, dot_x + 7, 262), fill=(201, 142, 48, 255))
            draw.ellipse((dot_x - 3, 252, dot_x + 3, 258), fill=(255, 249, 225, 255))

    states = ("Terms extracted", "Reviewer decides", "Every cent reconciles")
    draw.rounded_rectangle((48, 382, 912, 466), radius=15, fill=(28, 54, 43, 238))
    draw.text((74, 405), f"RUN STATE  /  {states[stage_index].upper()}", font=font(12), fill=(215, 227, 215, 255))
    detail = (
        "Evidence is attached to the clause, not hidden in a prompt.",
        "The workflow stops where the contract has two defensible readings.",
        "LP allocation + GP allocation = distributable cash. Always.",
    )[stage_index]
    draw.text((74, 430), detail, font=font(16, serif=True), fill=(255, 254, 249, 255))
    draw.text((48, 500), "Real filed terms · Synthetic transaction facts · Educational demonstration", font=font(11), fill=(98, 113, 105, 255))
    return image.convert("P", palette=Image.Palette.ADAPTIVE, colors=128)


def main() -> None:
    with Image.open(BACKGROUND) as source:
        base = source.convert("RGB").resize(SIZE)
    images = [frame(index, base) for index in range(FRAMES_PER_STAGE * len(STAGES))]
    images[0].save(
        OUTPUT,
        save_all=True,
        append_images=images[1:],
        duration=120,
        loop=0,
        disposal=2,
        optimize=True,
    )


if __name__ == "__main__":
    main()
