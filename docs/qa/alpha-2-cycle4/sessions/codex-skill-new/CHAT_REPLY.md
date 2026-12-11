Created [rotate_logs.py](<uat>/sessions/codex-skill-new/project/rotate_logs.py) using only the Python standard library.

```bash
python3 rotate_logs.py /path/to/logs --dry-run
python3 rotate_logs.py /path/to/logs --max-kb 512 --keep 3
```

The defaults rotate files strictly larger than 512 KB (1024 bytes per KB), keep three numbered backups, and create a fresh empty log. `--keep 0` keeps no backups. The tool skips symlinked logs.

Tested in `<tmp>/rotate-logs-test-u_2o_f6i`. Verified that dry-run leaves files untouched, oversized logs rotate, stale backups are deleted, and a file exactly at the limit stays intact. Also verified exit codes `0`, `2` for bad arguments, and `1` for a file-operation failure while another log still rotates.