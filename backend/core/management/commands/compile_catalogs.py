"""Compile the project gettext catalogs without the GNU gettext tools."""

import ast
import struct
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Compile locale/*/LC_MESSAGES/django.po into django.mo."

    def handle(self, *args, **options):
        root = Path(settings.LOCALE_PATHS[0])
        count = 0
        for po_file in root.glob("*/LC_MESSAGES/django.po"):
            messages = _parse(po_file)
            if "" not in messages:
                messages[""] = (
                    "Project-Id-Version: EduBot\n"
                    "Content-Type: text/plain; charset=UTF-8\n"
                )
            destination = po_file.with_suffix(".mo")
            destination.write_bytes(_mo(messages))
            count += 1
            self.stdout.write(f"compiled {destination}")
        if count == 0:
            self.stderr.write("Aucun catalogue trouvé.")


def _parse(path: Path) -> dict[str, str]:
    messages = {}
    msgid = None
    msgstr = ""
    mode = None

    def flush():
        if msgid is not None:
            messages[msgid] = msgstr

    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("msgid "):
            flush()
            msgid = _unquote(line[6:])
            msgstr = ""
            mode = "id"
        elif line.startswith("msgstr "):
            msgstr = _unquote(line[7:])
            mode = "str"
        elif line.startswith('"') and mode == "id":
            msgid += _unquote(line)
        elif line.startswith('"') and mode == "str":
            msgstr += _unquote(line)
    flush()
    return messages


def _unquote(value: str) -> str:
    return ast.literal_eval(value.strip())


def _mo(messages: dict[str, str]) -> bytes:
    keys = sorted(messages)
    ids = [key.encode("utf-8") for key in keys]
    values = [messages[key].encode("utf-8") for key in keys]
    count = len(keys)
    key_start = 28 + 16 * count
    value_start = key_start + sum(len(item) + 1 for item in ids)
    output = bytearray(
        struct.pack("<Iiiiiii", 0x950412DE, 0, count, 28, 28 + 8 * count, 0, 0)
    )
    offset = key_start
    for item in ids:
        output += struct.pack("<ii", len(item), offset)
        offset += len(item) + 1
    offset = value_start
    for item in values:
        output += struct.pack("<ii", len(item), offset)
        offset += len(item) + 1
    for item in ids:
        output += item + b"\0"
    for item in values:
        output += item + b"\0"
    return bytes(output)
