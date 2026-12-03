"""
tasks/search.py — Search to Earn

Fast path (normal):
  Receive pre-parsed search_earn_y from daily.py → already on Rewards page
  → scroll to 'Search to earn' row → run search loop → return home.

Fallback path (daily.run() failed or aborted):
  search_earn_y is None → self-sufficient: open Rewards page, parse, proceed.

Sentinel:
  search_earn_y is DONE → already completed today → skip immediately.

Recovery within the search loop: when any step fails, a unified location
check runs a 3-branch strategy before retrying once:

  BRANCH A — Outside Bing entirely (or Branch B fallback):
    → launch_bing() → ensure_home_screen() → dismiss_popup()
    → _navigate_to_rewards() → _scroll_to_search_earn() → retry loop once.

  BRANCH B — Inside Bing but wrong room (not on rewards page or search overlay):
    → go_back_to_home() → ensure_home_screen() → _navigate_to_rewards()
    → _scroll_to_search_earn() → retry loop once.
    → if that fails → fall through to Branch A.

  BRANCH C — Right room (rewards page landmarks visible):
    → "Search to earn" genuinely unavailable → exit cleanly.

  OVERLAY — Search overlay is still open when recovery fires:
    → press action_back to close overlay → fall through to rewards page check.

Max one recovery per run — cannot loop infinitely.
"""

import time
import random
import os
from datetime import datetime

from config import (
    BING_PACKAGE,
    SEARCH_ACTION_BACK,
    SEARCH_OVERLAY_IDS,
    SEARCH_INPUT_IDS,
    SEARCH_INPUT_CLASS,
    SEARCH_OVERLAY_ACTIVITY,
    SEARCH_BACK_DESC,
    SEARCH_CLOSE_MAX_PRESSES,
    SEARCH_CLOSE_STEP_WAIT,
    SEARCH_TO_EARN_DESC,
    SEARCH_HOLD_MIN,
    SEARCH_HOLD_MAX,
    SEARCH_WAIT_MIN,
    SEARCH_WAIT_MAX,
    SEARCH_BONUS_MIN,
    SEARCH_BONUS_MAX,
    MAX_SCROLL_ATTEMPTS,
    OVERLAY_TIMEOUT,
)
from core.device import (
    log,
    go_back_to_home,
    launch_bing,
    ensure_home_screen,
    dismiss_popup,
)
from tasks.daily import open_rewards_page, wait_for_rewards_page, DONE
from tasks.queries import get_queries


# ── Geometry helpers ───────────────────────────────────────────────

def _get_geometry(d):
    w = d.info.get("displayWidth",  900)
    h = d.info.get("displayHeight", 1600)
    return {
        "w":           w,
        "h":           h,
        "cx":          w // 2,
        "swipe_start": int(h * 0.70),
        "swipe_end":   int(h * 0.35),
        "safe_top":    int(h * 0.12),
        "safe_bottom": int(h * 0.92),
    }


def _scroll_down_one(d):
    geo   = _get_geometry(d)
    x     = geo["cx"]          + random.randint(-int(geo["w"] * 0.13), int(geo["w"] * 0.13))
    start = geo["swipe_start"] + random.randint(-int(geo["h"] * 0.04), int(geo["h"] * 0.04))
    end   = geo["swipe_end"]   + random.randint(-int(geo["h"] * 0.04), int(geo["h"] * 0.04))
    try:
        d.swipe(x, start, x, end, 0.35)
    except Exception as e:
        log(f"  [WARN] Swipe failed: {e.__class__.__name__} — skipping scroll.")
    time.sleep(1.8)


def _in_safe_zone(bounds, geo):
    """Returns True if the element's vertical center is within the safe interaction zone."""
    cy = (bounds.get("top", 0) + bounds.get("bottom", 0)) / 2
    return geo["safe_top"] < cy < geo["safe_bottom"]


# ── Rewards page helpers ───────────────────────────────────────────

def _on_rewards_page(d):
    """Returns True if any known Rewards page landmark is currently visible."""
    return (
        d(text="Today's points").exists
        or d(text="Daily set").exists
        or d(text="Streaks").exists
        or d(text="More activities").exists
        or d(text="Daily activities").exists
    )


def _navigate_to_rewards(d):
    """
    Attempts to open and confirm the Rewards page from the Bing home screen.
    Returns True if the Rewards page loaded successfully, False otherwise.
    """
    if not open_rewards_page(d):
        log("  [RECOVER] Rewards card not found on home screen.")
        return False
    if not wait_for_rewards_page(d):
        log("  [RECOVER] Rewards page did not load after tapping card.")
        return False
    return True


# ── Search overlay helpers ─────────────────────────────────────────

def _find_search_input(d):
    """Find the search input using old IDs first, then the Compose fallback."""
    for input_id in SEARCH_INPUT_IDS:
        sel = d(resourceId=input_id)
        if sel.exists:
            return sel

    sel = d(className=SEARCH_INPUT_CLASS, packageName=BING_PACKAGE)
    if sel.exists:
        return sel
    return None


def _on_search_overlay(d):
    """Returns True if the search overlay is currently open."""
    for overlay_id in SEARCH_OVERLAY_IDS:
        if d(resourceId=overlay_id).exists:
            return True
    for input_id in SEARCH_INPUT_IDS:
        if d(resourceId=input_id).exists:
            return True
    return _find_search_input(d) is not None


def _close_search_overlay(d):
    """Close the ZeroQuery overlay without pressing Back after it is gone."""
    log("  [RECOVER] Closing search overlay before recovery...")
    for attempt in range(1, SEARCH_CLOSE_MAX_PRESSES + 1):
        try:
            activity = d.app_current().get("activity", "")
        except Exception:
            activity = ""

        if SEARCH_OVERLAY_ACTIVITY not in activity and not _on_search_overlay(d):
            log("  [RECOVER] Search overlay is gone ✓")
            return True

        back = d(description=SEARCH_BACK_DESC)
        if back.exists:
            try:
                parent = back.parent()
                if parent.exists:
                    parent.click()
                else:
                    back.click()
            except Exception:
                try:
                    back.click()
                except Exception:
                    d.press("back")
        else:
            action_back = d(resourceId=SEARCH_ACTION_BACK)
            if action_back.exists:
                action_back.click()
            else:
                d.press("back")

        log(f"  [RECOVER] Overlay close attempt {attempt}/{SEARCH_CLOSE_MAX_PRESSES}...")
        time.sleep(SEARCH_CLOSE_STEP_WAIT)

    if not _on_search_overlay(d):
        log("  [RECOVER] Search overlay is gone ✓")
        return True
    log("  [FAIL] Search overlay still open after max close attempts.")
    return False


def _return_home(d):
    """Close an open search overlay, then return to the Bing home screen."""
    try:
        activity = d.app_current().get("activity", "")
    except Exception:
        activity = ""
    if SEARCH_OVERLAY_ACTIVITY in activity or _on_search_overlay(d):
        _close_search_overlay(d)
    go_back_to_home(d)


def _dump_debug(d, tag):
    """Save non-fatal app diagnostics for search failures."""
    try:
        stamp = datetime.now().strftime("%Y-%m-%d-%H%M%S")
        try:
            current = d.app_current()
            log(f"  [DEBUG] app_current(): package={current.get('package', '')} "
                f"activity={current.get('activity', '')}")
        except Exception as e:
            log(f"  [DEBUG] app_current() failed: {e.__class__.__name__}")

        os.makedirs("bing-logs", exist_ok=True)
        base = os.path.join("bing-logs", f"{stamp}-{tag}")
        try:
            xml = d.dump_hierarchy()
            with open(base + ".xml", "w", encoding="utf-8") as f:
                f.write(xml)
        except Exception as e:
            log(f"  [DEBUG] Hierarchy dump failed: {e.__class__.__name__}")
        try:
            d.screenshot(base + ".png")
        except Exception as e:
            log(f"  [DEBUG] Screenshot failed: {e.__class__.__name__}")
    except Exception:
        return


# ── Search to earn section ─────────────────────────────────────────

def _parse_y_from_desc(desc):
    """
    Extracts the Y (daily limit) value from the 'Search to earn' content-desc.
    Expected format: "Search to earn, , 6 out of 60 points earned"
    Returns the integer Y, or None if parsing fails.
    """
    try:
        after = desc.split("out of ")[1]   # "60 points earned"
        y_str = after.split(" points")[0]  # "60"
        return int(y_str.strip())
    except (IndexError, ValueError):
        return None


def _scroll_to_search_earn(d):
    """
    Scrolls down the rewards page until the 'Search to earn' row is visible
    AND within the safe interaction zone.

    On each iteration checks two selectors:
      1. descriptionContains — active row (not yet completed)
      2. textContains        — completed row (clickable=false, text-only node)

    Once the active row is found in safe zone, delegates to _check_and_parse_row.

    Final-scroll last-chance: after exhausting MAX_SCROLL_ATTEMPTS, does one
    final scan before returning exhausted.

    Returns (True,  y_value, "ok")         — row found, parsed, ready to search
    Returns (False, 0,       "done")       — already completed today
    Returns (False, 0,       "exhausted")  — scroll attempts exhausted, try recovery
    """
    log("  Scrolling to find 'Search to earn' section...")
    geo = _get_geometry(d)

    for attempt in range(1, MAX_SCROLL_ATTEMPTS + 1):
        # Check active row (not yet completed)
        row = d(descriptionContains=SEARCH_TO_EARN_DESC)
        if row.exists:
            bounds = row.info.get("bounds", {})
            if _in_safe_zone(bounds, geo):
                log("  'Search to earn' row visible and in safe zone ✓")
                found, y = _check_and_parse_row(row)
                return (found, y, "ok") if found else (False, 0, "done")
            else:
                log("  Row found but outside safe zone — scrolling into view...")
        else:
            # Check completed row (text-only node, no content-desc)
            done_row = d(textContains=SEARCH_TO_EARN_DESC)
            if done_row.exists and not done_row.info.get("clickable", True):
                log("  'Search to earn' completed row found — already done today ✓")
                return False, 0, "done"
            log(f"  Not visible yet — scrolling (attempt {attempt}/{MAX_SCROLL_ATTEMPTS})...")

        _scroll_down_one(d)

    # Final-scroll last-chance check
    row = d(descriptionContains=SEARCH_TO_EARN_DESC)
    if row.exists:
        bounds = row.info.get("bounds", {})
        if _in_safe_zone(bounds, geo):
            log("  'Search to earn' appeared on final scroll ✓")
            found, y = _check_and_parse_row(row)
            return (found, y, "ok") if found else (False, 0, "done")

    # Also check completed state on final scan
    done_row = d(textContains=SEARCH_TO_EARN_DESC)
    if done_row.exists and not done_row.info.get("clickable", True):
        log("  'Search to earn' completed row found on final scan — already done today ✓")
        return False, 0, "done"

    log("  [FAIL] 'Search to earn' not found after max scroll attempts.")
    return False, 0, "exhausted"


def _check_and_parse_row(row):
    """
    Called when the 'Search to earn' row is confirmed visible and in safe zone.
    Checks clickability (done-for-day detection) and parses Y from content-desc.
    Returns (True, y_value) on success, (False, 0) otherwise.
    """
    info = row.info

    # Done-for-day detection — completed row becomes non-clickable
    if not info.get("clickable", False):
        log("  'Search to earn' is not clickable — already completed today ✓")
        return False, 0

    desc    = info.get("contentDescription", "")
    y_value = _parse_y_from_desc(desc)

    if y_value is None:
        log(f"  [FAIL] Could not parse search limit from content-desc: '{desc}'")
        return False, 0

    log(f"  Parsed daily search limit: {y_value} points")
    return True, y_value


def _tap_search_to_earn(d):
    """
    Taps the 'Search to earn' row to open the search overlay.
    Returns False if the row is not found.
    """
    row = d(descriptionContains=SEARCH_TO_EARN_DESC)
    if not row.exists:
        log("  [FAIL] 'Search to earn' row not found — cannot tap.")
        return False
    log("  Tapping 'Search to earn'...")
    row.click()
    return True


# ── Search overlay ─────────────────────────────────────────────────

def _wait_for_search_overlay(d):
    """
    Polls until the search overlay input is visible.
    Returns True if confirmed open within OVERLAY_TIMEOUT, False otherwise.
    """
    log(f"  Waiting for search overlay (up to {OVERLAY_TIMEOUT}s)...")
    deadline = time.time() + OVERLAY_TIMEOUT
    while time.time() < deadline:
        if _on_search_overlay(d):
            log("  Search overlay open ✓")
            return True
        time.sleep(0.8)
    log("  [FAIL] Search overlay did not open within timeout.")
    _dump_debug(d, "overlay_timeout")
    return False


def _do_single_search(d, query):
    """
    Types query into the search input, submits, holds results for a randomized
    duration, then presses back to return to the rewards page.
    Returns True on success, False if the input field is not found.
    """
    log(f"  Typing search query: '{query}'...")
    search_input = _find_search_input(d)
    if search_input is None:
        log("  [FAIL] Search input field not found.")
        _dump_debug(d, "search_input_not_found")
        return False

    used_fallback = not any(d(resourceId=input_id).exists for input_id in SEARCH_INPUT_IDS)
    if used_fallback:
        log("  [SEARCH] Input selector: fallback UI (android.widget.EditText)")
    else:
        log("  [SEARCH] Input selector: old UI")

    search_input.click()
    search_input.clear_text()
    search_input.set_text(query)
    time.sleep(0.5)

    # Probe confirmed get_text() is reliable for the Compose input.
    actual = search_input.get_text()
    if actual != query:
        log(f"  [WARN] Text mismatch (got '{actual}') — retrying set_text...")
        search_input.clear_text()
        search_input.set_text(query)
        time.sleep(0.5)
        actual = search_input.get_text()
        if actual != query:
            log(f"  [FAIL] Text still incorrect after retry (got '{actual}') — aborting search.")
            return False

    log("  Submitting search...")
    d.press("enter")

    hold = random.uniform(SEARCH_HOLD_MIN, SEARCH_HOLD_MAX)
    log(f"  Holding results page for {hold:.1f}s...")
    time.sleep(hold)

    log("  Pressing back to return to rewards page...")
    d.press("back")
    time.sleep(2.5)  # settle after back

    # Confirm we actually landed back on the rewards page
    if not _on_rewards_page(d):
        log("  [FAIL] Back press did not return to rewards page — unexpected location.")
        return False

    return True


# ── Recovery ───────────────────────────────────────────────────────

def _recover_to_search_earn(d):
    """
    Unified recovery when any step in the search loop fails.
    Checks current location and applies the appropriate branch to get back
    to the 'Search to earn' row, ready for a retry.

    Location check order:
      1. Search overlay still open → close it; if back on rewards page, locate section and retry directly.
      2. On rewards page landmarks → Branch C, exit cleanly.
      3. Inside Bing, wrong room  → Branch B.
      4. Outside Bing entirely    → Branch A (also Branch B fallback).

    Returns True if successfully positioned at 'Search to earn', False otherwise.
    Max one recovery — cannot loop infinitely.
    """
    # Step 1: close overlay if still open
    closed_overlay = False
    if _on_search_overlay(d):
        _close_search_overlay(d)
        closed_overlay = True

    # Step 2: if we just closed the overlay and landed on rewards page —
    # this is a clean recovery position, locate section and retry directly.
    if closed_overlay and _on_rewards_page(d):
        log("  [RECOVER] Overlay closed, back on rewards page — locating 'Search to earn'...")
        found, _, status = _scroll_to_search_earn(d)
        return found

    # Branch C — on rewards page without having closed an overlay →
    # section genuinely unavailable, exit cleanly.
    if _on_rewards_page(d):
        log("  [RECOVER] On rewards page — 'Search to earn' completed or genuinely unavailable.")
        return False

    package = d.app_current().get("package", "")

    # Branch B — inside Bing but wrong room
    if BING_PACKAGE in package:
        log("  [RECOVER] Wrong room inside Bing — navigating back to home screen...")
        _return_home(d)
        if ensure_home_screen(d) and _navigate_to_rewards(d):
            log("  [RECOVER] Back on Rewards page — scrolling to 'Search to earn'...")
            found, _, status = _scroll_to_search_earn(d)
            if found:
                return True
            log("  [RECOVER] Could not find 'Search to earn' after Branch B — falling through to relaunch...")
        else:
            log("  [RECOVER] Could not reach Rewards page via Branch B — attempting full relaunch...")

    # Branch A — outside Bing entirely, or Branch B fallback
    else:
        log(f"  [RECOVER] Outside Bing (current: {package or 'unknown'}) — relaunching...")

    if launch_bing(d) and ensure_home_screen(d):
        dismiss_popup(d)
        if _navigate_to_rewards(d):
            log("  [RECOVER] Back on Rewards page — scrolling to 'Search to earn'...")
            found, _, status = _scroll_to_search_earn(d)
            if found:
                return True
            log("  [RECOVER] Could not find 'Search to earn' after Branch A — giving up.")
        else:
            log("  [RECOVER] Rewards page unavailable after relaunch — giving up.")
    else:
        log("  [RECOVER] Relaunch failed — giving up.")

    return False


# ── Search loop (shared by fast path and fallback path) ────────────

def _run_search_loop(d, y_value):
    """
    Runs the full search loop given a pre-validated y_value.
    Assumes the device is currently on the Rewards page with the
    'Search to earn' row accessible.
    Returns a result dict: {search_count, target_count}.
    """
    target_count = (y_value // 3) + random.randint(SEARCH_BONUS_MIN, SEARCH_BONUS_MAX)
    log(f"  Target searches: {y_value} pts ÷ 3 = {y_value // 3} base + bonus = {target_count} total")

    log(f"  Fetching {target_count} search queries...")
    queries = get_queries(target_count)

    log(f" Starting search loop ({target_count} searches)...")
    search_count = 0
    recovered    = False  # allow max one recovery per run

    for i in range(1, target_count + 1):
        log(f"   — Search {i}/{target_count} —")

        success = (
            _tap_search_to_earn(d)
            and _wait_for_search_overlay(d)
            and _do_single_search(d, queries[i - 1])
        )

        if success:
            search_count += 1
            if i < target_count:
                wait = random.uniform(SEARCH_WAIT_MIN, SEARCH_WAIT_MAX)
                log(f"  Waiting {wait:.1f}s before next search...")
                time.sleep(wait)
            continue

        # Iteration failed — attempt recovery (once only)
        if recovered:
            log(f"  [STOP] Iteration {i} failed after already recovering once — stopping.")
            break

        log(f"  [!] Iteration {i} failed — attempting recovery...")
        recovered = True

        if not _recover_to_search_earn(d):
            log("  [STOP] Recovery unsuccessful — stopping search loop.")
            break

        log(f"  [RECOVER] Retrying search {i}/{target_count}...")
        success = (
            _tap_search_to_earn(d)
            and _wait_for_search_overlay(d)
            and _do_single_search(d, queries[i - 1])
        )

        if success:
            search_count += 1
            if i < target_count:
                wait = random.uniform(SEARCH_WAIT_MIN, SEARCH_WAIT_MAX)
                log(f"  Waiting {wait:.1f}s before next search...")
                time.sleep(wait)
        else:
            log(f"  [STOP] Retry of iteration {i} also failed — stopping.")
            break

    return {"search_count": search_count, "target_count": target_count}


# ── Task entry point ───────────────────────────────────────────────

def run(d, search_earn_y=None):
    """
    Execute the Search to Earn task on an already-connected device.

    search_earn_y (from daily.run()):
      int  → active row, already on Rewards page — skip open/wait/scroll,
             go straight to search loop.
      DONE → already completed today — skip immediately, go home.
      None → daily failed or wasn't called — self-sufficient fallback:
             open Rewards page, parse, proceed.

    Returns a result dict with keys: search_count, target_count.
    Returns {"search_count": 0, "target_count": 0} if already completed today.
    Returns None only on hard abort (rewards page unreachable in fallback path).
    """
    log(" Starting Search to Earn...")

    # ── Fast path: pre-parsed value provided by daily.run() ────────
    if search_earn_y is not None:

        if search_earn_y is DONE:
            log(" Search to Earn already completed today (confirmed by daily) — skipping.")
            _return_home(d)
            return {"search_count": 0, "target_count": 0}

        # int — already on Rewards page, row is active
        log(f" [FAST PATH] Pre-parsed search limit: {search_earn_y} pts — skipping rewards page open.")
        log(" [1/2] Scrolling to 'Search to earn' row...")
        found, y_value, status = _scroll_to_search_earn(d)

        if not found:
            if status == "done":
                log(" 'Search to earn' completed — skipping.")
                _return_home(d)
                return {"search_count": 0, "target_count": 0}
            # exhausted — try recovery once
            log("  [RECOVER] Scroll exhausted on fast path — attempting recovery...")
            if not _recover_to_search_earn(d):
                log("[ABORT] Could not locate 'Search to earn' after recovery.")
                _return_home(d)
                return {"search_count": 0, "target_count": 0}
            found, y_value, status = _scroll_to_search_earn(d)
            if not found:
                log("[ABORT] Still could not locate 'Search to earn' after recovery.")
                _return_home(d)
                return {"search_count": 0, "target_count": 0}

        log(" [2/2] Running search loop...")
        result = _run_search_loop(d, y_value)
        log(" Returning to home screen...")
        _return_home(d)
        return result

    # ── Fallback path: daily.run() failed — open rewards page ourselves ─
    log(" [FALLBACK] No pre-parsed value — opening Rewards page independently...")

    log(" [0/4] Checking for popups before opening Rewards...")
    dismiss_popup(d)

    log(" [1/4] Opening Rewards page...")
    if not open_rewards_page(d):
        log("[ABORT] Could not open Rewards page.")
        return None

    log(" [2/4] Waiting for Rewards page to load...")
    if not wait_for_rewards_page(d):
        log("  [RECOVER] Rewards page did not load — attempting re-navigation...")
        if ensure_home_screen(d) and _navigate_to_rewards(d):
            log("  [RECOVER] Re-navigated to Rewards page successfully ✓")
        else:
            log("[ABORT] Rewards page did not load and re-navigation failed.")
            return None

    log(" [3/4] Locating 'Search to earn' section and parsing daily limit...")
    found, y_value, status = _scroll_to_search_earn(d)

    if not found:
        if status == "done":
            _return_home(d)
            return {"search_count": 0, "target_count": 0}

        log("  [RECOVER] Scroll exhausted — running location check and recovery...")
        if not _recover_to_search_earn(d):
            log("[ABORT] Could not locate 'Search to earn' after recovery.")
            _return_home(d)
            return {"search_count": 0, "target_count": 0}

        found, y_value, status = _scroll_to_search_earn(d)
        if not found:
            log("[ABORT] Still could not locate 'Search to earn' after recovery.")
            _return_home(d)
            return {"search_count": 0, "target_count": 0}

    log(" [4/4] Running search loop...")
    result = _run_search_loop(d, y_value)
    log(" Returning to home screen...")
    _return_home(d)
    return result


def print_report(result):
    """Print the Search to Earn summary report."""
    if result is None:
        print("   [!] Search to Earn task did not complete.")
        return

    search_count = result["search_count"]
    target_count = result["target_count"]

    print()
    print("=" * 52)

    if target_count == 0:
        print("  Search to Earn : Already completed today ✓")
        print("=" * 52)
        return

    status = "SUCCESS ✓" if search_count == target_count else "PARTIAL / INCOMPLETE"
    print(f"  Searches Done : {search_count} / {target_count}")
    print(f"  Status        : {status}")
    print("=" * 52)