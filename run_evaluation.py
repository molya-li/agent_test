
import asyncio

from evaluation.real_e2e_runner import RealAgentE2ERunner


async def main():
    runner = RealAgentE2ERunner()
    await runner.run()


if __name__ == "__main__":
    asyncio.run(main())
