"""Send repeatable AIS position reports to a local Harbor Porpoise TCP provider."""

import argparse
import asyncio
from contextlib import suppress
from itertools import cycle

SAMPLE_MESSAGES = [
    "!AIVDM,1,1,,A,15N7L0001tG>bJPK=pN725`D0000,0*3F",
    "!AIVDM,1,1,,A,15N7L0001tG>c00K=u:725`F0000,0*57",
    "!AIVDM,1,1,,A,15N7L0001tG>cUPK>1n725`H0000,0*4F",
    "!AIVDM,1,1,,A,15N7L0001tG>d;0K>6R725`J0000,0*7F",
    "!AIVDM,1,1,,A,15N7L0001tG>dhPK>;>725`L0000,0*2B",
    "!AIVDM,1,1,,A,15N7L0001tG>eF0K>?r725`N0000,0*2E",
    "!AIVDM,1,1,,A,15N7L0001tG>esPK>DV725`P0000,0*3A",
    "!AIVDM,1,1,,A,15N7L0001tG>fQ0K>IB725`R0000,0*60",
]
MESSAGE_PAIRS = cycle(
    [SAMPLE_MESSAGES[index : index + 2] for index in range(0, len(SAMPLE_MESSAGES), 2)]
)


async def handle_client(
    _: asyncio.StreamReader,
    writer: asyncio.StreamWriter,
    *,
    interval: float,
) -> None:
    try:
        for message in next(MESSAGE_PAIRS):
            writer.write(f"{message}\n".encode("ascii"))
            await writer.drain()
            await asyncio.sleep(interval)
    finally:
        writer.close()
        await writer.wait_closed()


async def serve(host: str, port: int, interval: float) -> None:
    server = await asyncio.start_server(
        lambda reader, writer: handle_client(reader, writer, interval=interval),
        host,
        port,
    )
    addresses = ", ".join(str(socket.getsockname()) for socket in server.sockets or [])
    print(f"Simulated AIS TCP feed listening on {addresses}")
    async with server:
        await server.serve_forever()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", default=10110, type=int)
    parser.add_argument("--interval", default=2.0, type=float)
    arguments = parser.parse_args()
    with suppress(KeyboardInterrupt):
        asyncio.run(serve(arguments.host, arguments.port, arguments.interval))


if __name__ == "__main__":
    main()
