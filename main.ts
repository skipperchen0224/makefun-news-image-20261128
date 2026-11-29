// news-image-20261128 entry point.
// Copies the pre-rendered front page (images/entry.png) to /output/entry.png.
// Node 22 standard library only. No network access. Byte-for-byte identical
// output on every run: the PNG is copied as-is, never re-encoded.
import { copyFileSync, mkdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const src = join(here, "images", "entry.png");
const dst = "/output/entry.png";

mkdirSync("/output", { recursive: true });
copyFileSync(src, dst);
