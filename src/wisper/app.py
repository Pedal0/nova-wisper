import multiprocessing as mp

if __name__ == "__main__":
    mp.freeze_support()

from wisper.startup.main import main

if __name__ == "__main__":
    raise SystemExit(main())
