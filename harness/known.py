"""
known_issues.yaml 읽기와 "이 검출은 알려진 항목인가" 판단.

test_spec.py(실행 중 검사)와 scan.py(튜닝 도구)가 같은 규칙을 쓰도록 한곳에 둔다.

항목의 선택 필드 (2026-12-14 추가):
  only   : 이 금지 패턴(forbidden.yaml 의 pattern 글자 그대로)에 걸린 검출만 제외한다.
           없으면 예전처럼 어떤 금지 패턴이든 제외한다.
  before : 검출 줄 앞으로 몇 줄을 문맥으로 볼지 (기본 5)
  after  : 검출 줄 포함 뒤로 몇 줄을 볼지 (기본 40. 스택 트레이스 한 블록 길이)

범위를 좁히는 이유: 기본 문맥(앞 5줄, 뒤 40줄)은 넓어서, 흔한 문구를 pattern 으로
쓰면 그 근처에서 난 다른 검출(진짜 Call trace 등)까지 같이 가려진다.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import yaml

BEFORE_LINES = 5
CONTEXT_LINES = 40      # 실측상 tp2802 트레이스가 약 30줄이다.


@dataclass
class Known:
    id: str
    rx: re.Pattern
    only: str | None = None
    before: int = BEFORE_LINES
    after: int = CONTEXT_LINES


def load(path: Path) -> list[Known]:
    ki = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    out = []
    for k in ki.get("known_issues") or []:
        out.append(Known(
            id=str(k.get("id", "?")),
            rx=re.compile(k["pattern"]),
            only=k.get("only") or None,
            before=int(k.get("before", BEFORE_LINES)),
            after=int(k.get("after", CONTEXT_LINES)),
        ))
    return out


def excused(known: list[Known], lines: list[str], i: int, forbidden_pattern: str) -> Known | None:
    """lines[i] 가 forbidden_pattern 에 걸렸을 때, 제외할 알려진 항목이 있으면 돌려준다."""
    for k in known:
        if k.only and k.only != forbidden_pattern:
            continue
        ctx = "\n".join(lines[max(0, i - k.before): i + max(1, k.after)])
        if k.rx.search(ctx):
            return k
    return None
