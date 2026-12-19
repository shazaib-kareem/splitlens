# SplitLens

[![Tests](https://github.com/shazaib-kareem/splitlens/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/shazaib-kareem/splitlens/actions/workflows/tests.yml) · [Download source](https://github.com/shazaib-kareem/splitlens/archive/refs/heads/main.zip) · [Report a problem](https://github.com/shazaib-kareem/splitlens/issues/new/choose) · [MIT license](LICENSE)

![SplitLens example audit of 55 files and two cross-split duplicate groups](docs/overview.svg)

**Check image classification datasets for train/test leakage before training.** SplitLens scans local folders and produces a searchable, self-contained report. Review exact matches, likely copies, conflicting labels, unreadable files and class coverage in one place.

[Quick start](#try-the-example)  ·  [How detection works](docs/methods.md)  ·  [Report schema](docs/format.md)  ·  [Release notes](docs/release-notes.md)  ·  [Contribute](CONTRIBUTING.md)

| Training image | Held-out image |
| --- | --- |
| ![Synthetic desert landscape at original resolution](examples/landscapes/train/desert/scene-04.png) | ![The same synthetic scene resized and recompressed](examples/landscapes/test/desert/dunes.jpg) |
| `train/desert/scene-04.png` | `test/desert/dunes.jpg` |

These two files have different names, dimensions and encodings. The sample report flags them for review because their gradients and colors are close. Both depict the same synthetic scene. Keeping one copy in training and the other in testing could inflate an evaluation score.

## Try the example

[Download the source ZIP](https://github.com/shazaib-kareem/splitlens/archive/refs/heads/main.zip) and extract it, or clone the repository. Open [examples/sample-report.html](examples/sample-report.html) in a browser from your local copy. GitHub's code viewer shows the source. No installation is needed to explore this report.

Select **Similar images** to compare the desert images. Choose **Split leakage** to see the two exact matches across splits. Use **Export findings** to save the filtered results as JSON.

### Windows

1. Install [Python for Windows](https://www.python.org/downloads/windows/) with Tcl/Tk included. Python 3.12 or 3.13 is recommended.
2. Double-click **Start-Windows.cmd**. It creates a local virtual environment and installs Pillow from PyPI on first use. This setup requires an internet connection.
3. Tick **Embed image previews** for the synthetic example. Click **Choose folders and scan**.
4. Pick the **examples/landscapes** folder, then a separate destination such as Documents. A folder named **splitlens-report** will be created there.
5. Open **index.html** inside that folder if the browser does not launch automatically.

### Terminal

Run from the repository root. An isolated Python environment is recommended.

```sh
python -m venv .venv
# Linux or macOS
source .venv/bin/activate
# On Windows Command Prompt use .venv\Scripts\activate.bat instead
python -m pip install .
python -m splitlens examples/landscapes --previews
```

Open `splitlens-report/index.html`. To launch the optional desktop picker, use `python -m splitlens.desktop` on a system with Tk. The CLI works on headless machines.

## Scan your own data

Use a folder containing at least two of the splits below. Each first-level directory inside a split is a class. Deeper folders are supported. Use one validation name from `val`, `valid`, or `validation`.

| Example relative path | Split | Class |
| --- | --- | --- |
| `train/cat/001.jpg` | train | cat |
| `val/cat/second/002.png` | val | cat |
| `test/dog/003.webp` | test | dog |
| `test/004.bmp` | test | Unlabelled |

```sh
python -m splitlens /path/to/dataset -o /path/to/results --distance 4
```

Choose an output directory outside your dataset. Existing report files with the same three names are replaced. The scanner does not rename, move or edit source images.

| Option | Behavior |
| --- | --- |
| `-o DIR` | Write reports to DIR. Default is splitlens-report in the current working directory. |
| `--previews` | Embed up to 120 image thumbnails in HTML. Off by default. |
| `--distance 0..8` | Maximum differing gradient bits for similarity candidates. Default 5. Lower values are stricter. |
| `--exact-only` | Skip the visual search. Keep exact duplicates, labels, coverage and decode checks. |
| `--fail-on never\|critical\|any` | Choose the exit policy. Default never. |

**Outputs** include a portable HTML report, a structured [audit.json](docs/format.md) inventory and a review.csv file with one row per finding and file. One image can appear in more than one finding. Search and filter in HTML to export a smaller JSON review list. Print displays the selected finding and summary.

## Expected example results

The synthetic fixture contains **55 supported files**, of which 54 decode successfully. The 7 findings include two leaks, one conflicting label, one repeat, one similar pair, one unreadable file and one missing class. The repeated image also has a label conflict. The deliberately broken JPEG contains plain text for testing.

| Finding | Suggested action |
| --- | --- |
| Split leakage | Keep all copies of a source in one split and rerun the evaluation. |
| Label conflict | Check the correct class with the dataset owner. |
| Unreadable file or empty split | Repair the dataset or verify the format and folder layout. |
| Similar images | Inspect manually before taking action. |
| Repeated image | Check whether the duplication is intentional. |
| Missing class | Verify split balance and intended coverage. |

## Automation

```sh
python -m splitlens examples/landscapes -o demo --fail-on critical
```

This example deliberately exits with 1 because the fixture contains leaks. Exit codes are 0 for policy passed, 1 for findings matching the policy, 2 for an invalid invocation or file error, and 3 if the similarity scan reached a limit. Code 3 takes priority. Critical findings are leaks, conflicts, unreadable files and empty splits.

## Boundaries and privacy

- Supports single-frame JPEG, PNG, WebP, BMP and TIFF up to 40 megapixels. Hidden paths and symbolic links are skipped. Unrelated extensions inside recognized splits are counted separately. Only direct split folders are scanned.
- Classification only. The tool does not parse YOLO labels, COCO files, DICOM, patient IDs or video sequences. For subject-level evaluation, split by subject or recording first. Similarity checks cannot establish independence or validate a model.
- Use trusted inputs. Ordinary decoded images and the inventory consume memory. Start with smaller datasets. The optional similarity pass stops after 2 million candidate comparisons or 2,000 matching pairs and marks the report partial if more work is needed.
- Scanning runs locally without network calls. Reports include paths, class names, pixel digests and optional previews. Keep private reports out of public issues and repositories. See [security notes](SECURITY.md).

## Development

```sh
git clone https://github.com/shazaib-kareem/splitlens.git
cd splitlens
python -m pip install -e .
```

Run `python -m unittest discover -s tests -v`. See [how the checks work](docs/methods.md), the [report schema](docs/format.md), [contribution guide](CONTRIBUTING.md) and [change log](CHANGELOG.md).

The initial implementation, synthetic fixtures and documentation were created with AI assistance. Review results against your own data before relying on them. Contributions and reproducible bug reports are welcome.

[MIT license](LICENSE)
