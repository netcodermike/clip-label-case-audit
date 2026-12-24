# Clip Label Case Audit

Normalize synthetic recorder clip labels and report filenames that collide after case and separator normalization.

![Output from the bundled sample run](docs/demo.webp)

## Run

Use PowerShell 7 or newer.

```sh
pwsh -NoProfile -File app.ps1 sample.json
```

Use a JSON list of clips with a source label and plain filename. The tool normalizes Unicode spelling and case in each stem, collapses punctuation and space runs to hyphens, and keeps the lowercased audio extension. Every collision contains the original filenames and source labels. The tool reads this list and prints a report.

Run `python check.py` with Python 3.11 or newer to verify the sample and validation behavior.

## Report addition `clipsInCollisions`

Total clips involved in duplicate normalized labels, counting every member.

Supply a single JSON object. A surrounding array is rejected even if it contains just one object.
