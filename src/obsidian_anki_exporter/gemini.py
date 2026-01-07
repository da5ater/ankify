from __future__ import annotations

import re
import time
from pathlib import Path
from typing import Iterable

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright


_CODEBLOCK_RE = re.compile(r"```(?:[a-zA-Z0-9_-]+)?\s*(.*?)\s*```", re.DOTALL)


def _build_prompt(note_text: str, obsidian_url: str) -> str:
    # The Gem already has your big system prompt; we only provide the two expected inputs.
    return (
        "Topic Content (T):\n\n"
        f"{note_text}\n\n"
        "Obsidian Link (URL):\n"
        f"{obsidian_url}\n"
    )


def _extract_codeblock(text: str) -> str:
    match = _CODEBLOCK_RE.search(text)
    if not match:
        raise ValueError("Gemini response did not contain a triple-backtick code block")
    return match.group(1).strip("\n")


def _extract_latest_code_from_dom(page) -> str | None:
    pre = page.locator("pre")
    if pre.count() <= 0:
        return None
    # Use the last <pre> on the page (usually the latest assistant code block)
    return pre.nth(pre.count() - 1).inner_text().strip("\n")


def _find_chat_input(page):
    # Gemini UI moves; try a few strategies.
    textarea = page.locator("textarea")
    if textarea.count() > 0:
        return textarea.first

    editable = page.locator('[contenteditable="true"]')
    if editable.count() > 0:
        return editable.first

    try:
        tb = page.get_by_role("textbox")
        # get_by_role can be multi; prefer first
        return tb.first
    except Exception:
        pass

    raise RuntimeError("Could not locate chat input textbox/textarea")


def _click_send(page):
    # Best-effort send.
    for locator in [
        lambda: page.locator('button[aria-label*="Send" i]'),
        lambda: page.locator('button:has-text("Send")'),
    ]:
        try:
            btn = locator()
            if btn.count() > 0:
                btn.first.click()
                return
        except Exception:
            continue

    # Fallback: Enter
    page.keyboard.press("Enter")


def _is_gemini_still_generating(page) -> bool:
    """Check if Gemini is still generating a response."""
    # Look for stop button (indicates generation in progress)
    stop_btn = page.locator('button[aria-label*="Stop" i]')
    if stop_btn.count() > 0:
        try:
            if stop_btn.first.is_visible(timeout=100):
                return True
        except Exception:
            pass

    # Look for loading/thinking indicators
    for selector in [
        '[data-loading="true"]',
        '.loading',
        '[aria-busy="true"]',
        'mat-spinner',
        '.thinking',
    ]:
        try:
            el = page.locator(selector)
            if el.count() > 0 and el.first.is_visible(timeout=100):
                return True
        except Exception:
            pass

    return False


def _wait_for_generation_complete(page, timeout_ms: int = 300_000) -> None:
    """Wait until Gemini finishes generating the response."""
    deadline = time.time() + timeout_ms / 1000

    # First, wait a moment for generation to start
    time.sleep(2)

    # Then wait for it to complete
    while time.time() < deadline:
        if not _is_gemini_still_generating(page):
            # Double-check after a short pause (sometimes UI flickers)
            time.sleep(1.5)
            if not _is_gemini_still_generating(page):
                return
        time.sleep(0.5)

    raise PlaywrightTimeoutError(f"Timed out waiting for Gemini to finish generating")


def _wait_for_new_codeblock(page, *, previous_pre_count: int, timeout_ms: int = 300_000) -> str:
    """Wait until Gemini finishes and renders a new code block."""

    # First, wait for generation to complete
    _wait_for_generation_complete(page, timeout_ms)

    # Now extract the code block
    deadline = time.time() + 10  # 10 seconds to find the code block after generation
    while time.time() < deadline:
        try:
            pre = page.locator("pre")
            if pre.count() > previous_pre_count:
                latest = pre.nth(pre.count() - 1).inner_text().strip("\n")
                if latest:
                    return latest
        except Exception:
            pass
        time.sleep(0.5)

    # Fallback: try to parse literal fences from page text
    try:
        body_text = page.locator("body").inner_text(timeout=10_000)
        matches = list(_CODEBLOCK_RE.finditer(body_text))
        if matches:
            return matches[-1].group(1).strip("\n")
    except Exception:
        pass

    raise PlaywrightTimeoutError(f"Timed out after {timeout_ms}ms waiting for a new code block")


def run_gemini_gem_export(
    *,
    gem_url: str,
    notes: Iterable[tuple[Path, str, str]],
    out_path: Path,
    headed: bool,
    profile_dir: str | None,
    profile_name: str | None,
    connect_cdp: str | None,
) -> None:
    notes_list = list(notes)

    with sync_playwright() as p:
        chromium = p.chromium

        browser = None
        context = None

        if connect_cdp:
            # Reuse an already-running browser (logged-in session) via CDP.
            browser = chromium.connect_over_cdp(connect_cdp)
            if browser.contexts:
                context = browser.contexts[0]
            else:
                context = browser.new_context()
            page = context.new_page()
        elif profile_dir:
            args: list[str] = []
            if profile_name:
                args.append(f"--profile-directory={profile_name}")
            context = chromium.launch_persistent_context(
                user_data_dir=profile_dir,
                headless=not headed,
                args=args or None,
            )
            page = context.new_page()
        else:
            browser = chromium.launch(headless=not headed)
            context = browser.new_context()
            page = context.new_page()

        page.goto(gem_url, wait_until="domcontentloaded")

        total = len(notes_list)

        # Process each note
        for idx, (note_path, note_text, obsidian_url) in enumerate(notes_list, start=1):
            print(f"[{idx}/{total}] Processing: {note_path}")
            prompt = _build_prompt(note_text, obsidian_url)

            try:
                previous_pre_count = page.locator("pre").count()
                chat_input = _find_chat_input(page)

                # Clear, then fill/type.
                try:
                    chat_input.fill("")
                except Exception:
                    pass

                chat_input.click()
                try:
                    chat_input.fill(prompt)
                except PlaywrightError:
                    page.keyboard.type(prompt)

                _click_send(page)

                # Wait for the model to produce a fresh code block and extract it
                tsv = _wait_for_new_codeblock(page, previous_pre_count=previous_pre_count)

                # If Gemini returns literal ``` fences inside <pre>, strip them.
                # Otherwise, we assume <pre> already contains just the TSV.
                if "```" in tsv:
                    tsv = _extract_codeblock(tsv)

            except Exception as e:
                raise RuntimeError(f"Failed processing note {note_path}: {e}") from e

            with out_path.open("a", encoding="utf-8") as f:
                f.write(tsv)
                if not tsv.endswith("\n"):
                    f.write("\n")

            print(f"[{idx}/{total}] Appended cards from: {note_path}")

            # Small delay before next note to let UI settle
            if idx < total:
                time.sleep(1)

        try:
            context.close()
        except Exception:
            pass

        try:
            if browser is not None:
                browser.close()
        except Exception:
            pass
