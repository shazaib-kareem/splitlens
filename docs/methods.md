# How the checks work

## Exact pixel groups

Images are decoded individually, transformed using EXIF orientation, composited over white where needed and converted to 8-bit RGB. SplitLens groups by a SHA-256 digest of width, height and decoded RGB bytes. Encoded metadata and file names have no bearing on the result. The tool does not perform ICC color conversion. Quantization and transparency can cause different source files to share displayed pixels.

One group containing files from multiple splits produces one leak. Other groups with at least two copies produce a within-split repeat. Each group with two or more distinct known labels also generates a conflict. Classes are case sensitive. Images directly inside a split have no label. A missing class is a class present among readable files in another split and absent from this one.

## Similarity candidates

1. Keep one representative for each exact group.
2. Resize luminance to 9 × 8 using Lanczos. Compare each adjacent horizontal pair. This produces a 64-bit difference hash.
3. Divide each hash into k + 1 disjoint bands for a maximum distance of k. At most k unequal bits leave at least one band unchanged. Retrieve candidates sharing a band and verify their full Hamming distance.
4. Resize RGB to 4 × 4 with box filtering. Keep the pair only if the mean absolute error across 48 channel values is at most 12 on a 0–255 scale.
5. When possible show a cross-split pair from the two exact groups. Count each matching group pair once.

These thresholds are heuristics. A distance of zero means equal gradients at low resolution. It does not mean identical pixels. Flat backgrounds and repetitive patterns can match accidentally. Rotation, crops, heavy compression and color changes may defeat the comparison.

Memory is proportional to file count, signature bands and findings, plus transient decoding space. Candidate comparisons can grow quadratically in repetitive datasets. Bounded search gives an explicit partial status. If the scan is partial, run exact checks independently and review smaller batches with care. Separate batches can miss pairs between them.

## Worked example

In the sample data, compare train/alpine/slope.png and train/desert/scene-01.png. The same scene has two labels. It generates a repeat and a conflict. Compare train/alpine/scene-02.png with test/alpine/peak.png to see a true cross-split copy. The validation split lacks the desert class entirely.

The generator in examples/make_demo.py recreates the sample in a new folder and refuses to overwrite an existing dataset. Run a copy of that script in an empty directory to experiment. Pixel output can vary slightly with the Pillow release.
