# ============================================================
# run.py — HeartAI Desktop Entry Point
# ============================================================

import sys
import os
import threading
import time
import socket

if getattr(sys, "frozen", False):
    os.chdir(os.path.dirname(sys.executable))

import webview
from app import app, init_app


def wait_for_server(host="127.0.0.1", port=5000, timeout=15):
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with socket.create_connection((host, port), timeout=1):
                return True
        except OSError:
            time.sleep(0.1)
    return False


def start_flask():
    init_app()
    app.run(host="127.0.0.1", port=5000, debug=False, use_reloader=False)


# ── JavaScript injected on every page load ──────────────────
# Intercepts ALL link clicks and forces them to navigate
# inside the PyWebView window using window.location
INTERCEPT_JS = """
(function() {
    function interceptLinks() {
        document.querySelectorAll('a[href]').forEach(function(link) {
            var href = link.getAttribute('href');
            if (!href || href.startsWith('javascript') || href.startsWith('#')) return;
            if (!link.dataset.intercepted) {
                link.dataset.intercepted = 'true';
                link.addEventListener('click', function(e) {
                    e.preventDefault();
                    window.location.href = this.href;
                });
            }
        });
    }
    // Run on load
    interceptLinks();
    // Re-run after any DOM changes (dynamic content)
    var observer = new MutationObserver(interceptLinks);
    observer.observe(document.body, { childList: true, subtree: true });
})();
"""

def on_loaded(window):
    """Inject link interceptor on every page load."""
    try:
        window.evaluate_js(INTERCEPT_JS)
    except Exception:
        pass


if __name__ == "__main__":
    flask_thread = threading.Thread(target=start_flask, daemon=True)
    flask_thread.start()

    if not wait_for_server():
        sys.exit("HeartAI: Flask server failed to start.")

    if getattr(sys, "frozen", False):
        icon_path = os.path.join(os.path.dirname(sys.executable), "heartai.ico")
    else:
        icon_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "heartai.ico")

    window = webview.create_window(
        title="HeartAI — Heart Disease Diagnostic System",
        url="http://127.0.0.1:5000",
        width=1280,
        height=720,
        resizable=True,
        fullscreen=False,
        min_size=(900, 600),
        background_color="#0f1f3d",
        text_select=False,
    )

    # Hook the loaded event — inject JS on every page
    window.events.loaded += lambda: on_loaded(window)

    webview.start(
        debug=False,
        private_mode=False,
        icon=icon_path if os.path.exists(icon_path) else None,
    )