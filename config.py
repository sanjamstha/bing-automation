# config.py — All project-wide constants in one place

# ── Bing app identifiers ───────────────────────────────────────────
BING_PACKAGE  = "com.microsoft.bing"
HOME_ACTIVITY = "com.microsoft.sapphire.app.main.MainSapphireActivity"

# ── Rewards page identifiers ───────────────────────────────────────
REWARDS_CARD_ID    = "com.microsoft.bing:id/glance_card_container"
REWARDS_CARD_TITLE = "com.microsoft.bing:id/tv_glance_card_title"
REWARDS_CARD_DESC  = "Rewards"
BACK_BTN_ID        = "com.microsoft.bing:id/sa_template_header_action_back"

# ── Article feed identifier ────────────────────────────────────────
ARTICLE_RESOURCE_ID    = "com.microsoft.bing:id/sa_hp_native_list_item_container"
ARTICLE_SCROLL_VIEW_ID = "com.microsoft.bing:id/sa_home_scroll_view_nested"

# ── Check-in text tokens ───────────────────────────────────────────
TEXT_STREAKS = "Streaks"
TEXT_CHECKIN = "Check in"

# ── Points balance identifier ───────────────────────────────────────
POINTS_LABEL_TEXT = "pts"  # text label sitting just right of the points number on Rewards page

# ── Timing (seconds) ──────────────────────────────────────────────
BACK_WAIT            = 11  # Pause after pressing back
REWARDS_READ_WAIT_MIN = 13   # Hold time per reward card (min)
REWARDS_READ_WAIT_MAX = 23   # Hold time per reward card (max)
REWARDS_PAGE_TIMEOUT = 15   # Max wait for Rewards WebView to load
LAUNCH_SETTLE_WAIT   = 7    # Wait after Bing reaches foreground for UI to render
HOME_SETTLE_WAIT     = 2    # Wait after home screen confirmed for widgets to draw

# ── Popup detection & dismissal ────────────────────────────────────
POPUP_CONTAINER_ID = "android:id/parentPanel"               # Generic Android dialog wrapper
POPUP_CLOSE_IDS    = [
    "com.microsoft.bing:id/do_you_like_close",   # Bing feedback popup close btn
    "com.microsoft.bing:id/dialog_close",         # Generic Bing dialog close
]
# ── Retry limits ──────────────────────────────────────────────────
MAX_MISSES     = 2   # Max consecutive misses before giving up on reward cards
MAX_FAILS      = 2   # Max consecutive failures before aborting article read loop

# ── Article reader defaults ────────────────────────────────────────
ARTICLE_COUNT_MIN    = 10    # fallback article count (min) — used when Read to Earn check fails
ARTICLE_COUNT_MAX    = 12    # fallback article count (max) — used when Read to Earn check fails
ARTICLE_DURATION_MIN = 15     # seconds per article (min)
ARTICLE_DURATION_MAX = 30   # seconds per article (max)

# ── Read to Earn identifiers ──────────────────────────────────────────
READ_TO_EARN_DESC  = "Read to earn"  # descriptionContains selector on Rewards page

# ── Read to Earn bonus ────────────────────────────────────────────────
ARTICLE_BONUS_MIN  = 1   # extra articles added on top of calculated count (min)
ARTICLE_BONUS_MAX  = 3   # extra articles added on top of calculated count (max)

# ── Search to Earn identifiers ────────────────────────────────────────
SEARCH_OVERLAY_ID   = "com.microsoft.bing:id/input_hint_view"  # confirms overlay is open
SEARCH_INPUT_ID     = "com.microsoft.bing:id/input"            # EditText to type into
SEARCH_ACTION_BACK  = "com.microsoft.bing:id/action_back"      # close button on overlay
SEARCH_TO_EARN_DESC = "Search to earn"                         # descriptionContains selector

# ── Search overlay: primary (old UI) selectors, tried first ───────
SEARCH_OVERLAY_IDS = [SEARCH_OVERLAY_ID]
SEARCH_INPUT_IDS   = [SEARCH_INPUT_ID]

# ── Search overlay: secondary (new Compose UI) selectors ──────────
SEARCH_INPUT_CLASS      = "android.widget.EditText"
SEARCH_HINT_DESC        = "Ask anything"
SEARCH_OVERLAY_ACTIVITY = "ZeroQueryActivity"
SEARCH_BACK_DESC        = "Back"

# ── Overlay closing ───────────────────────────────────────────────
SEARCH_CLOSE_MAX_PRESSES = 3
SEARCH_CLOSE_STEP_WAIT   = 1.5

# ── Search to Earn timing ────────────────────────────────────────
SEARCH_HOLD_MIN     = 13     # seconds to hold on results page (min)
SEARCH_HOLD_MAX     = 23     # seconds to hold on results page (max)
SEARCH_WAIT_MIN     = 15     # seconds to wait between searches (min)
SEARCH_WAIT_MAX     = 30    # seconds to wait between searches (max)
SEARCH_BONUS_MIN    = 1     # extra searches added on top of calculated count (min)
SEARCH_BONUS_MAX    = 3     # extra searches added on top of calculated count (max)

# ── Search to Earn Retry limits ────────────────────────────────────────
MAX_SCROLL_ATTEMPTS = 4     # max swipes before giving up on finding "Search to earn"
OVERLAY_TIMEOUT     = 10    # seconds to wait for search overlay to open

# ── Tab management identifiers ─────────────────────────────────────
# Navbar (persistent across all screens — Compose view, no resource-ids on items)
NAV_TABS_DESC       = "Tabs"              # content-desc of the Tabs navbar button
NAV_HOME_DESC       = "Home"             # content-desc of the Home navbar button
 
# Tab switcher screen
TABS_TITLE_ID       = "com.microsoft.bing:id/sa_tabs_title"        # heading — confirms switcher open
TABS_MORE_BTN_ID    = "com.microsoft.bing:id/sa_tabs_more"         # 3-dot More button (top-right)
 
# Bottom-sheet menu (appears after tapping More)
TABS_ACTION_LIST_ID = "com.microsoft.bing:id/sa_action_recycle_view"  # confirms sheet is open
TABS_CLOSE_ALL_DESC = "Close all tabs, Button"  # content-desc of the clickable row
 
# ── Tab management timing (seconds) ───────────────────────────────
TAB_NAV_WAIT        = 2.0  # settle wait after each navbar / sheet tap
TAB_SWITCHER_TIMEOUT = 8   # max wait for tab switcher title to appear

# ── Concurrency ────────────────────────────────────────────────────
MAX_WORKERS = 2  # Max devices running simultaneously.

# ── Device Connection ────────────────────────────────────────────────────
CONNECT_RETRIES    = 3
CONNECT_RETRY_WAIT = 10