from __future__ import annotations

import asyncio
import json

from app.core.config import get_settings
from app.evaluation.runner import run_evaluation_suite


async def main() -> None:
    report = await run_evaluation_suite(get_settings())
    print(json.dumps(report.model_dump(mode="json"), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())
