"""Render poster.html (A1 portrait) to poster.png and poster.pdf with Chrome. Run from the repo root:
.venv/bin/python reports/fyp_final/poster/make_poster.py"""
import os
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", headless=True)
    pg = b.new_page(viewport={"width": 2245, "height": 3179}, device_scale_factor=1.5)
    pg.goto("file://" + os.path.join(HERE, "poster.html"))
    pg.wait_for_timeout(800)
    over = pg.evaluate("[...document.querySelectorAll('.col')].map(c => c.scrollHeight - c.clientHeight)")
    print("column overflow (px, should be <= 0):", over)
    pg.screenshot(path=os.path.join(HERE, "poster.png"))
    pg.pdf(path=os.path.join(HERE, "poster.pdf"), width="594mm", height="841mm", print_background=True)
    b.close()
print("wrote poster.png and poster.pdf")
