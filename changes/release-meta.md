# License data, parts list and web links

## What
Add REUSE 3.3 license data, an SPDX 2.3 software bill of materials (`sbom.spdx.json`), and clone and docs links on
the website. The Pages workflow deploys only when the repository is public.

## Why
Users need clear license facts, and the site had no way to get the files.

## Verification
`reuse lint` reported 130 of 130 files with copyright and license data. `pyspdxtools -i sbom.spdx.json` exited 0.
Tests check that the SBOM version matches the code and that the license texts match.

## Limitations
Neither tool runs in CI. The links on the website resolve only once the repository is public.
