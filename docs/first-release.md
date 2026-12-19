# First release checklist for maintainers

## Run it first

1. Extract the project. Open examples/sample-report.html in a web browser. Find the leak involving peak.png and inspect both paths.
2. Run Start-Windows.cmd with the example as described in README.md. Expect 55 files and 7 findings. Use a separate local report directory.
3. Work on a disposable copy of the example outside the repository. Move test/alpine/peak.png out of that copy. Run the scan again. The leak count should fall from two groups to one. Keep the original fixture unchanged.
4. Try a small image dataset that you are allowed to process. If a finding looks wrong, reproduce it using synthetic images. Check the MIT license before publishing.

## Publish from Windows

1. Install [GitHub Desktop](https://desktop.github.com/) and sign in. Select File → New repository. Use the name **splitlens** and choose a location separate from the extracted project. Leave the README, gitignore and license options empty. These files are already supplied.
2. Choose **Create repository**, then **Repository → Show in Explorer**. Copy the contents of the extracted project into this new folder. README.md should sit directly inside the repository. Include .github, .gitignore and .gitattributes. Skip .venv, private images and personal reports.
3. In GitHub Desktop, inspect the Changes tab. An example summary is “Add SplitLens dataset scanner, sample reports and tests”. Choose **Commit to main**. To protect a personal Git email address, configure your GitHub-provided no-reply address for commits before committing.
4. When ready to share the code, choose **Publish repository**. Clear **Keep this code private** if you intend to publish publicly. Check the owner, repository name and files carefully before confirming.
5. Open the repository on GitHub. Verify the README and example images, then check the Actions tab. Resolve failures before tagging a release. Use a private browsing window to confirm the repository and your profile can be viewed publicly.

Suggested repository description

> Local image classification dataset auditor for split leakage, similar images, conflicting labels and class coverage. Includes HTML, JSON and CSV reports.

Suggested topics include computer-vision, dataset-quality, data-leakage, python and image-classification.

## Maintain the project

- Ask a classmate or researcher to run the example and try a small dataset. Ask which findings were useful and what was confusing. Never request private data.
- Record reproducible issues, fix them, add tests and document the changes. Publish release notes describing verified behavior and any limitations.
- For a first improvement, add an automated test for the class-coverage behavior your users encounter. Consider additional layouts only once you have examples.
- Keep actual feedback and usage evidence. Describe only work you have personally done and credit contributors honestly. A newly published project alone provides little evidence of ongoing maintenance.

[GitHub Desktop guide](https://docs.github.com/en/desktop/overview/creating-your-first-repository-using-github-desktop)
