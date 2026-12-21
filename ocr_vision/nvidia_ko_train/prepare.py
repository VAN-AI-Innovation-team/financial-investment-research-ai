"""Verify the bundled 5 OCR samples. Optionally rebuild from HTTP byte ranges."""

import argparse
import hashlib
import io
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
URL = "https://huggingface.co/datasets/nvidia/OCR-Synthetic-Multilingual-v1/resolve/69696a1cc543ef3a0f8e9892a89c17293e915263/ko/train/train_000.h5"
SIZE = 10944237900
INDICES = [5, 9, 39, 65, 69]


def check(ok, message):
    if not ok:
        raise ValueError(message)


class Remote(io.RawIOBase):
    """Read-only range adapter for h5py with a small block cache."""

    BLOCK = 1024 * 1024

    def __init__(self):
        import requests

        super().__init__()
        self.ptr = 0
        self.cache = {}
        self.session = requests.Session()

    def close(self):
        self.session.close()
        super().close()

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.ptr

    def seek(self, offset, whence=0):
        pos = offset + [0, self.ptr, SIZE][whence]
        if pos < 0:
            raise OSError("Negative offset")
        self.ptr = pos
        return pos

    def readinto(self, b):
        view = memoryview(b)
        start = self.ptr
        end = min(SIZE, start + len(b))
        while self.ptr < end:
            k, offset = divmod(self.ptr, self.BLOCK)
            if k not in self.cache:
                a = k * self.BLOCK
                z = min(SIZE - 1, (k + 1) * self.BLOCK - 1)
                with self.session.get(
                    URL, headers={"Range": f"bytes={a}-{z}"}, stream=True, timeout=60
                ) as r:
                    if (
                        r.status_code != 206
                        or r.headers.get("Content-Range") != f"bytes {a}-{z}/{SIZE}"
                    ):
                        raise OSError("Server cannot supply requested file range")
                    content = r.content
                    if len(content) != z - a + 1:
                        raise OSError("Incomplete range")
                    self.cache[k] = content
            count = min(self.BLOCK - offset, end - self.ptr)
            view[self.ptr - start : self.ptr - start + count] = self.cache[k][
                offset : offset + count
            ]
            self.ptr += count
        return self.ptr - start


def build(dst):
    import h5py

    dst.mkdir(parents=True, exist_ok=True)
    (dst / "images").mkdir()
    with Remote() as src, h5py.File(src, "r") as f, (dst / "train.jsonl").open(
        "w", encoding="utf-8"
    ) as out:
        check(len(f["images"]) == 23677, "Unexpected data version")
        for idx in INDICES:
            name = f"images/ko_000_{idx:05d}.jpg"
            data = f["images"][idx].tobytes()
            (dst / name).write_bytes(data)
            h, w = f["dimensions"][idx].tolist()
            row = {
                "image": name,
                "split": "train",
                "source_index": idx,
                "sample_id": int(f["sample_ids"][idx]),
                "width": w,
                "height": h,
                "text": f["labels"][idx].decode("utf-8"),
                "annotations": json.loads(f["annotations"][idx].decode("utf-8")),
                "image_sha256": hashlib.sha256(data).hexdigest(),
            }
            out.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")


def verify(root):
    from PIL import Image

    label_file = root / "train.jsonl"
    check(
        hashlib.sha256(label_file.read_bytes()).hexdigest()
        == (ROOT / "train.sha256").read_text().strip(),
        "Different labels",
    )
    rows = [
        json.loads(line) for line in label_file.read_text(encoding="utf-8").splitlines()
    ]
    check([r["source_index"] for r in rows] == INDICES, "Incorrect sample list")
    counts = {"word_bboxes": 0, "line_bboxes": 0, "para_bboxes": 0}
    for r in rows:
        file = root / r["image"]
        check(
            hashlib.sha256(file.read_bytes()).hexdigest() == r["image_sha256"],
            "Image checksum mismatch",
        )
        with Image.open(file) as im:
            im.load()
            check(im.size == (r["width"], r["height"]), "Bad image dimensions")
        check(r["text"].strip() and r["split"] == "train", "Empty text or wrong split")
        for kind in counts:
            boxes = r["annotations"][kind]
            counts[kind] += len(boxes)
            for box in boxes:
                x, y, w, h = box["bbox"]
                check(
                    w > 0
                    and h > 0
                    and x >= 0
                    and y >= 0
                    and x + w <= r["width"] + 0.01
                    and y + h <= r["height"] + 0.01,
                    "Out-of-bounds box",
                )
    print(f"OK. {len(rows)} images, {counts}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--rebuild",
        type=Path,
        help="Download portions of the pinned HDF5 file to rebuild a new data copy.",
    )
    args = parser.parse_args()
    if args.rebuild:
        if args.rebuild.exists() and any(args.rebuild.iterdir()):
            parser.error("Use an empty destination.")
        build(args.rebuild)
    verify(args.rebuild or ROOT)
