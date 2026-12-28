# SPDX-FileCopyrightText: 2026 Jens Koehler <kwin-effect-upscale@koehler-speyer.de>
# SPDX-License-Identifier: GPL-2.0-or-later
"""Read from GitHub's API, for the scripts the nightly decides with.

The token is read from GH_TOKEN, as the gh command line reads it.
"""

from __future__ import annotations

import json
import subprocess
from typing import Any


def ask(path: str) -> dict[str, Any]:
    """Read one answer of GitHub's API; of a list, that is the page the path names."""
    try:
        answer = subprocess.run(
            ["gh", "api", path],
            capture_output=True,
            text=True,
            check=False,
            timeout=120,
        )
    except subprocess.TimeoutExpired as error:
        message = f"GitHub did not answer {path}: the API request timed out"
        raise RuntimeError(message) from error
    if answer.returncode:
        message = f"GitHub did not answer {path}: {answer.stderr.strip()}"
        raise RuntimeError(message)
    page: dict[str, Any] = json.loads(answer.stdout)
    return page
