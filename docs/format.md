# Report schema 1

Read audit.json as UTF-8. The top-level object includes schema, version, dataset (folder name), splits, labels, counts of readable images by split, ignored_files, notes, distance, similarity, items, findings and summary. Missing summary keys mean zero. Similarity is complete, partial or off.

Every item has a relative path, canonical split name and nullable label. A readable item includes width, height and pixels_sha256. An unreadable item has an error. Finding ids are **zero-based offsets into items**. They can change between runs.

| Kind | Additional fields |
| --- | --- |
| leak, repeat, conflict | ids contain the full group |
| unreadable | detail describes the failure |
| empty | split and detail, with empty ids |
| missing | split, label and detail, with empty ids |
| similar | distance in bits, color_mae, cross_split |

Example for automation from the directory containing the report folder.

```python
import json
from pathlib import Path

audit = json.loads(Path("splitlens-report/audit.json").read_text(encoding="utf-8"))
for finding in audit["findings"]:
    if finding["kind"] == "leak":
        print([audit["items"][i]["path"] for i in finding["ids"]])
```

The filtered export in HTML is a list of findings with an extra files array containing the corresponding inventory objects. It excludes thumbnails. The CSV uses one-based finding numbers, repeats a finding for each associated file and writes a single row for a missing class or empty split. Potential formula prefixes in spreadsheet cells are escaped with an apostrophe. Use JSON to recover original strings.
