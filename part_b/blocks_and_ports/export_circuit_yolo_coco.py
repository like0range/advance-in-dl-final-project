"""Export the fixed circuit diagram split for YOLOv6 and COCO."""

import argparse
import json
import math
import random
from contextlib import ExitStack
from io import BytesIO
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from PIL import Image, ImageDraw

from experiment_io import write_unicode_json

SPLIT_NAMES = {"train": "train", "validation": "val", "test": "test"}


def export_circuit_yolo_coco(source, manifest_path, destination):
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    root = manifest["dataset_root"]
    if destination.exists():
        raise FileExistsError(f"Choose a new output directory: {destination}")
    destination.parent.mkdir(parents=True, exist_ok=True)

    with ExitStack() as stack:
        staging = Path(stack.enter_context(TemporaryDirectory(dir=destination.parent))) / "data"
        archive = stack.enter_context(ZipFile(source)) if source.is_file() else None
        (staging / "annotations").mkdir(parents=True)
        (staging / "previews").mkdir()
        seen_images = set()
        next_image_id = 1
        next_annotation_id = 1
        summary = {}

        for key, split in SPLIT_NAMES.items():
            rows = manifest["splits"][key]
            images_dir = staging / "images" / split
            labels_dir = staging / "labels" / split
            images_dir.mkdir(parents=True)
            labels_dir.mkdir(parents=True)
            coco = {
                "info": {"description": "Real circuit diagrams, one foreground class"},
                "licenses": [],
                "images": [],
                "annotations": [],
                "categories": [{"id": 1, "name": "block", "supercategory": "diagram"}],
            }
            for row in rows:
                filenames = [row["image"], row["annotation"]]
                if any(PurePosixPath(name).name != name for name in filenames):
                    raise ValueError(
                        f"Expected filenames relative to the dataset root: {filenames}"
                    )
                image_name, annotation_name = filenames
                if image_name in seen_images:
                    raise ValueError(f"Image assigned more than once: {image_name}")
                seen_images.add(image_name)
                if archive is None:
                    image_bytes, annotation_bytes = [
                        (source / name).read_bytes() for name in filenames
                    ]
                else:
                    image_bytes, annotation_bytes = [
                        archive.read(f"{root}/{name}") for name in filenames
                    ]
                annotation = json.loads(annotation_bytes)
                if annotation["image"] != image_name:
                    raise ValueError(f"{annotation_name} names a different image")
                with Image.open(BytesIO(image_bytes)) as image:
                    image.load()
                    width, height = image.size

                image_id = next_image_id
                next_image_id += 1
                coco["images"].append(
                    {
                        "id": image_id,
                        "file_name": f"{split}/{image_name}",
                        "width": width,
                        "height": height,
                    }
                )
                label_lines = []
                for block in annotation["blocks"]:
                    xmin, ymin, xmax, ymax = block["bbox_xyxy"]
                    if not (0 <= xmin < xmax < width and 0 <= ymin < ymax < height):
                        raise ValueError(f"Invalid box for {image_name}/{block['id']}")
                    box_width, box_height = xmax - xmin, ymax - ymin
                    yolo_box = (
                        (xmin + xmax) / (2 * width),
                        (ymin + ymax) / (2 * height),
                        box_width / width,
                        box_height / height,
                    )
                    label_lines.append("0 " + " ".join(f"{value:.10f}" for value in yolo_box))
                    coco["annotations"].append(
                        {
                            "id": next_annotation_id,
                            "image_id": image_id,
                            "category_id": 1,
                            "bbox": [xmin, ymin, box_width, box_height],
                            "area": box_width * box_height,
                            "iscrowd": 0,
                        }
                    )
                    next_annotation_id += 1

                (images_dir / image_name).write_bytes(image_bytes)
                (labels_dir / f"{Path(image_name).stem}.txt").write_text(
                    "".join(line + "\n" for line in label_lines), encoding="utf-8"
                )

            write_unicode_json(staging / "annotations" / f"instances_{split}.json", coco)
            summary[split] = {"images": len(coco["images"]), "boxes": len(coco["annotations"])}

        # Standard YOLOv6 layout when the export sits beside the YOLOv6 checkout.
        yaml = "".join(
            f"{split}: {json.dumps(f'../{destination.name}/images/{split}')}\n"
            for split in SPLIT_NAMES.values()
        )
        (staging / "dataset.yaml").write_text(yaml + "nc: 1\nnames: ['block']\n", encoding="utf-8")
        write_unicode_json(staging / "circuit_dataset_split.json", manifest)
        write_unicode_json(staging / "export_summary.json", summary)
        make_preview(staging)
        staging.rename(destination)
    return summary


def make_preview(root):
    """Draw boxes from the exported YOLO labels on up to five validation images."""
    images = sorted((root / "images" / "val").iterdir())
    if not images:
        return
    images = sorted(random.Random(42).sample(images, min(5, len(images))))
    tile_width, tile_height = 740, 500
    columns = 2
    sheet = Image.new(
        "RGB", (columns * tile_width, math.ceil(len(images) / columns) * tile_height), "#f1f3f6"
    )
    draw = ImageDraw.Draw(sheet)
    for index, path in enumerate(images):
        with Image.open(path) as original:
            width, height = original.size
            preview = original.convert("RGB")
        preview.thumbnail((tile_width - 24, tile_height - 50))
        x_scale, y_scale = preview.width / width, preview.height / height
        labels = root / "labels" / "val" / f"{path.stem}.txt"
        overlay = ImageDraw.Draw(preview)
        for line in labels.read_text(encoding="utf-8").splitlines():
            _, *coords = line.split()
            cx, cy, w, h = map(float, coords)
            overlay.rectangle(
                (
                    (cx - w / 2) * width * x_scale,
                    (cy - h / 2) * height * y_scale,
                    (cx + w / 2) * width * x_scale,
                    (cy + h / 2) * height * y_scale,
                ),
                outline="#ed2027",
                width=2,
            )
        x, y = (index % columns) * tile_width, (index // columns) * tile_height
        draw.text((x + 12, y + 12), path.name, fill="#111827")
        sheet.paste(preview, (x + 12, y + 36))
    sheet.save(root / "previews" / "validation_boxes.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Original ZIP or extracted dataset directory")
    parser.add_argument("manifest", type=Path, help="Fixed split JSON")
    parser.add_argument("output", type=Path, help="New output directory")
    args = parser.parse_args()
    print(json.dumps(export_circuit_yolo_coco(args.source, args.manifest, args.output), indent=2))
