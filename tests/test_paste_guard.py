# Copyright 2026 OPENMARU, Inc.
# SPDX-License-Identifier: Apache-2.0
"""Hermes' paste-marker cleanup must not eat time ranges the user typed (aas/hermes/paste_guard.py).

HERMES_SANITIZE copies the boundary rules of hermes_cli/input_sanitize.py (Hermes 0.22.2) so the tests show what
Hermes would receive after ``prompt.submit``.
"""
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path

TMP = tempfile.TemporaryDirectory()
os.environ.setdefault("AAS_DATA_DIR", str(Path(TMP.name) / "data"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from aas.hermes import paste_guard  # noqa: E402

_HERMES_SUBS = (
    (re.compile(r"(^|[\s\n>:\]\)])\[200~"), r"\1"),
    (re.compile(r"\[201~(?=$|[\s\n<\[\(\):;.,!?])"), ""),
    (re.compile(r"(^|[\s\n>:\]\)])00~"), r"\1"),
    (re.compile(r"01~(?=$|[\s\n<\[\(\):;.,!?])"), ""),
)


def hermes_sanitize(text: str) -> str:
    for wrapper in ("\x1b[200~", "\x1b[201~", "^[[200~", "^[[201~"):
        text = text.replace(wrapper, "")
    for pattern, repl in _HERMES_SUBS:
        text = pattern.sub(repl, text)
    return text


BROKEN = {                                    # what Hermes receives today without the guard
    "10:00~22:00": "10:22:00",
    "영업시간 매일 09:00~23:00으로": "영업시간 매일 09:23:00으로",
    "00~06시 야간": "06시 야간",
    "09:01~ 확인": "09: 확인",
    "구간:00~05": "구간:05",
}


class PasteGuardTest(unittest.TestCase):
    def test_the_hermes_copy_reproduces_the_bug(self):
        for sent, got in BROKEN.items():
            self.assertEqual(hermes_sanitize(sent), got, sent)

    def test_protected_text_reaches_hermes_with_every_character(self):
        for sent in BROKEN:
            out = hermes_sanitize(paste_guard.protect(sent))
            self.assertEqual(out.replace(" ~", "~"), sent.replace(" ~", "~"), sent)
            self.assertEqual(out, paste_guard.protect(sent), sent)

    def test_only_one_space_is_added_before_the_tilde(self):
        self.assertEqual(paste_guard.protect("10:00~22:00"), "10:00 ~22:00")
        self.assertEqual(paste_guard.protect("09:01~ 확인"), "09:01 ~ 확인")

    def test_text_hermes_would_not_touch_is_unchanged(self):
        for text in ("", "10:30~22:00", "10:00 ~ 22:00", "10시~22시", "3~5개", "100~200", "~/path", "a~~b~~",
                     "두 줄\n글", "1200~1300"):
            self.assertEqual(paste_guard.protect(text), text, text)
            self.assertEqual(hermes_sanitize(text), text, text)

    def test_literal_paste_markers_typed_by_the_user_survive(self):
        for text in ("see [200~ here", "end [201~"):
            self.assertNotEqual(hermes_sanitize(text), text)
            out = hermes_sanitize(paste_guard.protect(text))
            self.assertEqual(out.replace(" ~", "~"), text)


if __name__ == "__main__":
    unittest.main()
