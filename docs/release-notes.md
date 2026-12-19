# SplitLens 0.1.0

SplitLens helps you spot data leakage in image classification experiments. It runs locally and leaves source images in place.

## Five-minute walkthrough

1. Download the source archive and extract it. Open `examples/sample-report.html` in your browser.
2. Select **Split leakage**. Compare the file ending in `peak.png` with its training copy. They have the same pixels even though their filenames differ.
3. Select **Similar images**. The desert pair has different resolutions. Verify the shared source visually.
4. Select **Label conflict**. One image appears in both the alpine and desert training classes. Decide which label belongs on the image before removing any copies.
5. Run the scanner on your own folder using the [installation instructions](../README.md#try-the-example). Keep sensitive images and reports private.

## Known limitations

This release handles folder-based classification datasets. It cannot detect every crop, subject overlap or repeated video sequence. Review similarity candidates manually. The bundled dataset is synthetic. It demonstrates individual checks and does not measure accuracy on real-world datasets.

## Feedback

Please include the command, operating system, Python version and a minimal synthetic reproduction in a bug report. For ideas, describe the decision your team needs to make and the dataset layout you use.
