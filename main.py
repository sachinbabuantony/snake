# Entry point for the web build (pygbag looks for main.py).
# Desktop:  python app.py   (or python main.py)
# Web:      python -m pygbag .
import asyncio

import pygame  # noqa: F401  pygbag only loads packages it sees imported in main.py

from app import main

asyncio.run(main())
