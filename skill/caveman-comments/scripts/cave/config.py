# SPDX-License-Identifier: MIT
# which rules are on: first the built in ones, then `variant.json` by `SKILL.md`,
# then the `.caveman.json` at the root. if a file is odd, say no and do not guess.
import json
import os
import stat
from dataclasses import dataclass

from .model import Refused

VARIANT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "variant.json")
PROJECT_FILE = ".caveman.json"
CHOICES = {
    "mode": ("strict", "practical"),
    "existing": ("leave", "convert", "preserve"),
    "enforcement": ("off", "warn", "strict"),
}
DEFAULTS = {"mode": "practical", "existing": "leave", "enforcement": "warn"}
_CAP = 64 * 1024


@dataclass(frozen=True)
class Config:
    mode: str
    existing: str
    enforcement: str
    enabled: object  # true or false if the root file says so, else `None`
    source: dict  # where each pick came from: `default`, `variant` or `project`

    @property
    def active(self):
        # off just when the root file says off
        return self.enabled is not False


def _once(pairs):
    out = dict(pairs)
    if len(out) != len(pairs):
        raise ValueError("a key is there twice")
    return out


def _read(path, shown, keys, follow):
    # the keys set in one file. no file means none
    try:
        info = os.stat(path) if follow else os.lstat(path)
        if not stat.S_ISREG(info.st_mode):
            raise Refused(shown + " is not a regular file")
        with open(path, "rb") as handle:
            data = handle.read(_CAP + 1)
        if len(data) > _CAP:
            raise Refused(shown + " is too large")
        found = json.loads(data.decode("utf-8-sig"), object_pairs_hook=_once)
    except FileNotFoundError:
        return {}
    except (OSError, ValueError, RecursionError) as error:
        raise Refused("{} cannot be read: {}".format(shown, error)) from error
    if not isinstance(found, dict):
        raise Refused(shown + " must hold one `JSON` object")
    for key, value in found.items():
        if key not in keys:
            raise Refused("{}: unknown key {!r}".format(shown, key))
        if key == "enabled":
            if type(value) is not bool:
                raise Refused(shown + ": `enabled` must be true or false")
        elif value not in CHOICES[key]:
            raise Refused("{}: `{}` must be one of {}".format(shown, key, ", ".join(CHOICES[key])))
    return found


def load(root):
    # a link at the root could point to some file out of bounds, so it is not read.
    # the file by `SKILL.md` is one you own, so a link there does no harm
    variant = _read(VARIANT_PATH, "variant.json", tuple(CHOICES), follow=True)
    project = _read(
        os.path.join(root, PROJECT_FILE), PROJECT_FILE, ("enabled", *CHOICES), follow=False
    )
    picked, source = dict(DEFAULTS), dict.fromkeys(DEFAULTS, "default")
    for label, found in (("variant", variant), ("project", project)):
        for key in CHOICES:
            if key in found:
                picked[key], source[key] = found[key], label
    return Config(enabled=project.get("enabled"), source=source, **picked)
