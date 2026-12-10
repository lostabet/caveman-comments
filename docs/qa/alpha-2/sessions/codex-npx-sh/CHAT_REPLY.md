Created executable [disk_alert.sh](<uat>/alpha-2/sessions/codex-npx-sh/project/disk_alert.sh). It defaults to 90%, flags usage strictly above the threshold, and sends one summary to the `-m` address. `--dry-run` prints the summary and makes `-m` optional.

```bash
./disk_alert.sh --dry-run -t 90 / /tmp
```

Dry runs returned `0` when both paths were within the limit, `1` when both exceeded a 0% threshold, and `2` for an invalid 101% threshold. Exit `3` is reserved for summary output or mail failures.

A stub `mail` command confirmed that both paths were included in a single message. No real email was sent.