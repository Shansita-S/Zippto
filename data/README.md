# Data handling

Download the source archive from the URL in the project README and extract it to
`data/raw/source/`. The archive and extracted raw files are intentionally ignored
by Git. Do not edit the source files.

The pipeline writes cleaned order- and customer-level extracts under `outputs/`;
these are also ignored because they contain linkable record identifiers. Only
aggregated, non-identifying outputs are intended for version control or public
deployment.
