import logging
import os
import socket
import sys
import threading

os.environ.update(
    HF_HUB_OFFLINE="1",
    TRANSFORMERS_OFFLINE="1",
    TOKENIZERS_PARALLELISM="false",
    OMP_NUM_THREADS="1",
)
logging.disable(logging.WARNING)


def main():
    import uvicorn

    from backend.api.server import create

    token = sys.stdin.readline().strip()
    if len(token) < 32:
        raise SystemExit(1)
    app = create(sys.argv[1], token)
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    server = uvicorn.Server(
        uvicorn.Config(
            app,
            log_level="error",
            access_log=False,
            loop="asyncio",
            ws="websockets-sansio",
        )
    )

    def shutdown():
        sys.stdin.readline()
        server.should_exit = True

    threading.Thread(target=shutdown, daemon=True).start()
    print("PORT", sock.getsockname()[1], flush=True)
    server.run(sockets=[sock])


if __name__ == "__main__":
    import multiprocessing

    multiprocessing.freeze_support()
    main()
