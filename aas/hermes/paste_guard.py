# Copyright 2026 OPENMARU, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Keep Hermes' paste-marker cleanup from eating user text (bridge patch).

Hermes 0.22 runs every ``prompt.submit`` text through ``hermes_cli.input_sanitize.sanitize_user_prompt_text``.
It strips leaked bracketed-paste markers, including the degraded forms ``00~`` and ``01~``, and it counts ``:``
as a boundary before them. So ordinary time ranges lose characters before the agent sees them:

    "10:00~22:00"  -> "10:22:00"
    "00~06시"      -> "06시"
    "09:01~ 확인"  -> "09: 확인"

``protect`` puts one space before the ``~`` exactly where those Hermes patterns would match, so nothing is
stripped and the meaning stays ("10:00 ~22:00"). Text that Hermes would not touch is returned unchanged,
byte for byte (the R7 contract of ``attach_notice.build``). Remove this once Hermes no longer treats ``:`` and
digits as paste-marker boundaries.
"""
from __future__ import annotations

import re

# Same boundaries as Hermes' _BOUNDARY_SUBS (hermes_cli/input_sanitize.py, 0.22.2).
_PATTERNS = (
    re.compile(r"(?:^|(?<=[\s>:\])]))(\[200|00)~"),
    re.compile(r"(\[201|01)~(?=$|[\s<\[\(\):;.,!?])"),
)


def protect(text: str) -> str:
    """Return text that Hermes' paste-marker cleanup leaves intact."""
    if not text or "~" not in text:
        return text
    for pattern in _PATTERNS:
        text = pattern.sub(r"\1 ~", text)
    return text
