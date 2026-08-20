#!/usr/local/autopkg/python
"""Marks selected receipts as optional in the pkginfo MunkiImporter wrote."""

import plistlib

from autopkglib import Processor, ProcessorError

__all__ = ["MunkiOptionalReceipts"]


class MunkiOptionalReceipts(Processor):
    """Sets optional=True on all receipts whose packageid appears in
    optional_receipts. Runs after MunkiImporter and edits the pkginfo in
    the Munki repo in place, so versions and sizes stay as generated."""

    description = __doc__
    input_variables = {
        "pkginfo_repo_path": {
            "required": False,
            "description": (
                "Path of the pkginfo in the Munki repo, set by MunkiImporter. "
                "Empty when nothing was imported - then this is a no-op."
            ),
        },
        "optional_receipts": {
            "required": False,
            "description": (
                "Array of package IDs to mark as optional. May also be a "
                "comma-separated string. Package IDs not present in the "
                "pkginfo are silently ignored."
            ),
        },
    }
    output_variables = {
        "optional_receipts_changed": {
            "description": "True if the pkginfo was modified."
        },
    }

    def main(self):
        self.env["optional_receipts_changed"] = False

        pkginfo_path = self.env.get("pkginfo_repo_path")
        if not pkginfo_path:
            self.output("Nothing was imported into the repo; skipping.")
            return

        pkgids = self.env.get("optional_receipts") or []
        if isinstance(pkgids, str):
            pkgids = [p.strip() for p in pkgids.split(",") if p.strip()]
        if not pkgids:
            self.output("No optional_receipts given; skipping.")
            return

        try:
            with open(pkginfo_path, "rb") as handle:
                pkginfo = plistlib.load(handle)
        except Exception as err:
            raise ProcessorError(f"Can't read {pkginfo_path}: {err}")

        changed = []
        for receipt in pkginfo.get("receipts", []):
            pkgid = receipt.get("packageid")
            if pkgid in pkgids and not receipt.get("optional"):
                receipt["optional"] = True
                changed.append(pkgid)

        if not changed:
            self.output(f"No matching non-optional receipts in {pkginfo_path}")
            return

        try:
            with open(pkginfo_path, "wb") as handle:
                plistlib.dump(pkginfo, handle)
        except Exception as err:
            raise ProcessorError(f"Can't write {pkginfo_path}: {err}")

        self.env["optional_receipts_changed"] = True
        self.output(f"Marked as optional: {', '.join(changed)}")
