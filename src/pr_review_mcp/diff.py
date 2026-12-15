import re
from dataclasses import dataclass
from typing import Literal

HUNK_HEADER = re.compile(r"^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@")

@dataclass(frozen=True)
class DiffLine:
  kind: Literal["add", "del", "ctx"]
  old_line: int | None
  new_line: int | None
  text: str

@dataclass(frozen=True)
class Hunk:
  header: str
  lines: tuple[DiffLine, ...]

def parse_hunks(patch: str) -> list[Hunk]:
  hunks: list[Hunk] = []
  current_header: str | None = None
  current_lines: list[DiffLine] = []
  old_line = 0
  new_line = 0

  rows = patch.split("\n")
  if rows and rows[-1] == "":
    rows.pop()  # esse "" vem do \n final do patch, não é uma linha de código

  for line in rows:
    match = HUNK_HEADER.match(line)

    if match:
      if current_header is not None:
        hunks.append(Hunk(header=current_header, lines=tuple(current_lines)))
        current_lines = []

      # abre novo hunk
      current_header = line
      old_line = int(match.group(1))
      new_line = int(match.group(2))
      continue

    if current_header is None:
      continue

    if line.startswith("+"):
      current_lines.append(
        DiffLine(kind="add", old_line=None, new_line=new_line, text=line[1:])
      )
      new_line += 1

    elif line.startswith("-"):
      current_lines.append(
        DiffLine(kind="del", old_line=old_line, new_line=None, text=line[1:])
      )
      old_line += 1

    elif line.startswith("\\"):
      continue

    else:
      current_lines.append(
        DiffLine(kind="ctx", old_line=old_line, new_line=new_line, text=line[1:])
      )
      old_line += 1
      new_line += 1

  if current_header is not None:
    hunks.append(Hunk(header=current_header, lines=tuple(current_lines)))

  return hunks
