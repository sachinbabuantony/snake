# Entry point for the web build (pygbag looks for main.py).
# Desktop:  python app.py   (or python main.py)
# Web:      python -m pygbag .
import asyncio

from app import main

asyncio.run(main())
