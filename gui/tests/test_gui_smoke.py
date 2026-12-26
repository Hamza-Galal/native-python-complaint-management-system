"""GUI smoke tests for the CustomTkinter application.

Needs a display (use xvfb-run on headless machines) and the backend
running on localhost:8880:

    xvfb-run -a python -m pytest gui/tests/test_gui_smoke.py -q
"""

import sys
import time
import tkinter.messagebox

import pytest

from api_client import ApiClient, ApiError

ADMIN_EMAIL = "admin@cms.local"
ADMIN_PASSWORD = "Admin@12345"


def wait_until(app, condition, timeout=12):
    """Pump the Tk event loop until condition() is true."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        app.update()
        if condition():
            app.update()
            return True
        time.sleep(0.03)
    return False


@pytest.fixture(scope="module")
def app():
    # Display required?
    try:
        import tkinter
        probe = tkinter.Tk()
        probe.destroy()
    except tkinter.TclError:
        pytest.skip("no display available (use xvfb-run)")

    # Backend must be reachable.
    try:
        ApiClient().get("/api/health")
    except ApiError:
        pytest.skip("backend is not running")

    # Modal dialogs would block the automated run.
    tkinter.messagebox.showerror = lambda *a, **k: None
    tkinter.messagebox.showinfo = lambda *a, **k: None
    tkinter.messagebox.showwarning = lambda *a, **k: None
    tkinter.messagebox.askyesno = lambda *a, **k: False

    import main as gui_main

    window = gui_main.App()
    window.update()
    yield window
    # Drain pending after-callbacks, then tear down. A queued animation /
    # debounce callback can race destroy() and raise a TclError - the
    # window is gone either way, so teardown must not fail the suite.
    try:
        window.update()
    except tkinter.TclError:
        pass
    try:
        window.destroy()
    except tkinter.TclError:
        pass


def login_as(app, email, password):
    """Drive the login form and wait for the role dashboard."""
    view = app.auth_views["login"]
    app.show_view("login")
    view.email_entry.delete(0, "end")
    view.email_entry.insert(0, email)
    view.password_entry.delete(0, "end")
    view.password_entry.insert(0, password)
    view.on_login()
    return wait_until(
        app,
        lambda: app.session.user is not None
        and app._current_view.endswith("dashboard"),
    )


# ----------------------------------------------------------------------
# Login screen
# ----------------------------------------------------------------------

def test_app_starts_on_login(app):
    assert app._current_view == "login"
    assert app.auth_views["login"].email_entry.winfo_exists()


def test_login_rejects_bad_credentials(app):
    view = app.auth_views["login"]
    app.show_view("login")
    view.email_entry.delete(0, "end")
    view.email_entry.insert(0, ADMIN_EMAIL)
    view.password_entry.delete(0, "end")
    view.password_entry.insert(0, "definitely-wrong")
    view.on_login()

    assert wait_until(
        app, lambda: view.error_label.cget("text") != "")
    assert app.session.user is None
    assert app._current_view == "login"


# ----------------------------------------------------------------------
# Registration (CUSTOMER only, real backend endpoint)
# ----------------------------------------------------------------------

def test_register_validation(app):
    view = app.auth_views["register"]
    app.show_view("register")
    view.fields["name"].delete(0, "end")
    view.fields["name"].insert(0, "Test User")
    view.fields["email"].delete(0, "end")
    view.fields["email"].insert(0, "not-an-email")
    view.fields["password"].delete(0, "end")
    view.fields["password"].insert(0, "Password123")
    view.fields["confirm"].delete(0, "end")
    view.fields["confirm"].insert(0, "Different123")
    view.on_submit()

    message = view.message_label.cget("text")
    assert "valid email" in message

    # Password confirmation mismatch
    view.fields["email"].delete(0, "end")
    view.fields["email"].insert(0, "someone@example.com")
    view.on_submit()
    message = view.message_label.cget("text")
    assert "do not match" in message
    assert app.session.user is None


def test_register_customer_then_login(app):
    import uuid

    email = f"gui_reg_{uuid.uuid4().hex[:8]}@example.com"
    view = app.auth_views["register"]
    app.show_view("register")
    for key in ("name", "email", "password", "confirm"):
        view.fields[key].delete(0, "end")
    view.fields["name"].insert(0, "GUI Registered Customer")
    view.fields["email"].insert(0, email)
    view.fields["password"].insert(0, "Password123")
    view.fields["confirm"].insert(0, "Password123")
    view.on_submit()

    # Success message, then automatic redirect back to the login screen.
    assert wait_until(
        app,
        lambda: "created" in str(view.message_label.cget("text")).lower())
    assert wait_until(app, lambda: app._current_view == "login")

    # Log in with the freshly created CUSTOMER account.
    assert login_as(app, email, "Password123")
    assert app.session.role == "CUSTOMER"
    assert app._current_view == "customer_dashboard"


# ----------------------------------------------------------------------
# CUSTOMER experience
# ----------------------------------------------------------------------

def test_customer_dashboard_and_complaints(app):
    assert app.session.role == "CUSTOMER"
    dashboard = app.content_views["customer_dashboard"]

    # Cards show real numbers (async load).
    assert wait_until(
        app,
        lambda: str(dashboard.cards["total"].value_label.cget("text"))
        .isdigit())

    # The customer creates a complaint through the real API (same
    # session token the GUI uses) so the table has data.
    categories = app.client.get("/api/categories")
    app.client.post(
        "/api/complaints",
        {
            "title": "GUI smoke complaint",
            "description": "Created during the GUI smoke test",
            "categoryId": categories[0]["id"],
        },
    )

    app.show_view("complaints")
    complaints = app.content_views["complaints"]
    assert wait_until(
        app, lambda: len(complaints.tree.get_children()) >= 1)
    # Customers get the New Complaint action.
    assert complaints.new_button.winfo_ismapped()

    # Open details: public composer visible, internal composer hidden.
    complaint_id = complaints.tree.get_children()[0]
    app.show_view("details", complaint_id=complaint_id)
    details = app.content_views["details"]
    assert wait_until(
        app,
        lambda: details.comments_section.count_label.cget("text") != "")
    assert details.comments_section.public_entry.winfo_ismapped()
    assert not details.comments_section.internal_row.winfo_ismapped()
    # Customer never receives internal notes from the backend.
    assert "internal" not in str(
        details.comments_section.count_label.cget("text")).replace(
        "0 internal", "")


def test_customer_public_comment(app):
    details = app.content_views["details"]
    assert details.complaint_id
    details.comments_section.public_entry.delete(0, "end")
    details.comments_section.public_entry.insert(
        0, "Hello, this is a public comment from the GUI test")
    details.comments_section.add_public()

    assert wait_until(
        app,
        lambda: "1 public" in str(
            details.comments_section.count_label.cget("text")))


# ----------------------------------------------------------------------
# Logout
# ----------------------------------------------------------------------

def test_logout_clears_session(app):
    app.logout()
    assert wait_until(app, lambda: app._current_view == "login")
    assert app.session.user is None
    assert app.client.token is None


# ----------------------------------------------------------------------
# ADMIN experience
# ----------------------------------------------------------------------

def test_admin_login_and_dashboard(app):
    assert login_as(app, ADMIN_EMAIL, ADMIN_PASSWORD)
    assert app.session.role == "ADMIN"
    assert app._current_view == "admin_dashboard"

    dashboard = app.content_views["admin_dashboard"]
    assert wait_until(
        app,
        lambda: str(dashboard.cards["total"].value_label.cget("text"))
        .isdigit())
    assert wait_until(
        app,
        lambda: dashboard.system_lines["backend"].cget("text")
        == app.client.base_url)


def test_admin_complaints_and_details(app):
    app.show_view("complaints")
    complaints = app.content_views["complaints"]
    assert wait_until(
        app, lambda: len(complaints.tree.get_children()) >= 1)

    complaint_id = complaints.tree.get_children()[0]
    app.show_view("details", complaint_id=complaint_id)
    details = app.content_views["details"]
    assert wait_until(app, lambda: details.complaint is not None)
    assert details.title_label.cget("text") != ""
    # Admin sees internal notes section (composer included).
    assert wait_until(
        app,
        lambda: details.comments_section.internal_row.winfo_ismapped())


def test_admin_users_view(app):
    app.show_view("users")
    users = app.content_views["users"]
    assert wait_until(
        app, lambda: len(users.customers_tree.get_children()) >= 1)


# ----------------------------------------------------------------------
# AGENT experience
# ----------------------------------------------------------------------

def test_agent_login_and_dashboard(app):
    import uuid

    unique = uuid.uuid4().hex[:8]

    # Data preparation through the API (admin session of this app).
    agent_email = f"gui_agent_{unique}@example.com"
    agent = app.client.post(
        "/api/agents",
        {"name": "GUI Test Agent", "email": agent_email,
         "password": "AgentPassword123"},
    )
    owner_email = f"gui_owner_{unique}@example.com"
    owner = ApiClient()
    owner.post(
        "/api/auth/register",
        {"name": "GUI Owner", "email": owner_email,
         "password": "Password123"},
    )
    owner.set_token(
        owner.post("/api/auth/login",
                   {"email": owner_email,
                    "password": "Password123"})["token"])
    categories = owner.get("/api/categories")
    complaint = owner.post(
        "/api/complaints",
        {"title": "Assigned for agent GUI test",
         "description": "Complaint assigned to the GUI test agent",
         "categoryId": categories[0]["id"]},
    )
    app.client.patch(
        f"/api/complaints/{complaint['id']}/assign",
        {"agentId": agent["id"]},
    )

    # Log out the admin, log in as the agent through the login screen.
    app.logout()
    assert wait_until(app, lambda: app._current_view == "login")
    assert login_as(app, agent_email, "AgentPassword123")
    assert app.session.role == "AGENT"
    assert app._current_view == "agent_dashboard"

    dashboard = app.content_views["agent_dashboard"]
    assert wait_until(
        app,
        lambda: str(dashboard.cards["total"].value_label.cget("text"))
        .isdigit())

    # Assigned complaint: agent gets actions + internal-note composer.
    app.show_view("details", complaint_id=complaint["id"])
    details = app.content_views["details"]
    assert wait_until(app, lambda: details.complaint is not None)
    assert wait_until(
        app,
        lambda: details.comments_section.internal_row.winfo_ismapped())
    # Agent can add an internal note (backend allows assigned agent).
    details.comments_section.internal_entry.delete(0, "end")
    details.comments_section.internal_entry.insert(
        0, "Internal note written by the GUI agent test")
    details.comments_section.add_internal()
    assert wait_until(
        app,
        lambda: "1 internal" in str(
            details.comments_section.count_label.cget("text"))), (
        "count_label="
        + repr(str(details.comments_section.count_label.cget("text"))))


# ----------------------------------------------------------------------
# Errors, threading, resizing
# ----------------------------------------------------------------------

def test_login_shows_connection_error(app):
    app.logout()
    assert wait_until(app, lambda: app._current_view == "login")

    original = app.client.base_url
    app.client.base_url = "http://localhost:1"
    try:
        view = app.auth_views["login"]
        view.email_entry.delete(0, "end")
        view.email_entry.insert(0, ADMIN_EMAIL)
        view.password_entry.delete(0, "end")
        view.password_entry.insert(0, ADMIN_PASSWORD)
        view.on_login()
        assert wait_until(
            app, lambda: "Cannot connect" in
            str(view.error_label.cget("text")))
        assert app.session.user is None
    finally:
        app.client.base_url = original


def test_run_in_background_marshals_to_ui_thread(app):
    results = []
    app.run_in_background(lambda: 42, on_success=results.append)
    assert wait_until(app, lambda: results == [42])


def test_window_resizing(app):
    # The shell (sidebar/content) must be visible - log in if a
    # previous test left us on the login screen.
    if app._current_view == "login":
        assert login_as(app, ADMIN_EMAIL, ADMIN_PASSWORD)

    app.geometry("900x640")
    app.update()
    assert app.sidebar.winfo_ismapped()
    assert app.content.winfo_ismapped()

    app.geometry("1280x800")
    app.update()
    assert app.sidebar.winfo_ismapped()


# ----------------------------------------------------------------------
# English-only / animation / responsiveness round
# ----------------------------------------------------------------------

def test_english_only_no_arabic_in_gui_source():
    """English-only UI: the i18n module is gone and no Arabic-script
    text remains anywhere in the GUI code."""
    import pathlib
    import re

    gui_dir = pathlib.Path(__file__).resolve().parent.parent
    assert not (gui_dir / "i18n.py").exists()
    arabic = re.compile("[\u0600-\u06ff\u0750-\u077f\ufb50-\ufdff\ufe70-\ufeff]")
    offenders = []
    for py_file in gui_dir.rglob("*.py"):
        if "tests" in py_file.parts:
            continue
        for lineno, line in enumerate(
                py_file.read_text(encoding="utf-8").splitlines(), 1):
            if arabic.search(line):
                offenders.append(f"{py_file.name}:{lineno}")
    assert not offenders, f"Arabic text remains in: {offenders}"


def test_english_only_no_language_toggle(app):
    """No language switching remains; the chrome renders in English."""
    assert login_as(app, ADMIN_EMAIL, ADMIN_PASSWORD)
    assert not hasattr(app, "set_language")
    assert not hasattr(app, "toggle_language")
    assert not hasattr(app.topbar, "lang_button")
    assert "i18n" not in sys.modules
    assert app.topbar.title_label.cget("text") == "Dashboard"


def test_window_starts_maximized(app):
    """The window opens maximized / full-screen sized by default."""
    app._open_maximized()
    for _ in range(10):
        app.update()
    assert app.winfo_width() >= int(app.winfo_screenwidth() * 0.95)
    assert app.winfo_height() >= int(app.winfo_screenheight() * 0.9)


def test_complaints_toolbar_fits_at_minimum_size(app):
    """At the minimum window size no toolbar control is clipped
    off-screen (two-row toolbar + expanding search field)."""
    assert login_as(app, ADMIN_EMAIL, ADMIN_PASSWORD)
    app.show_view("complaints")
    min_w, min_h = (int(v) for v in app.tk.call("wm", "minsize", app._w))
    app.geometry(f"{min_w}x{min_h}")
    for _ in range(30):
        app.update()
    view = app.content_views["complaints"]
    win_w = app.winfo_width()
    for widget in (view.search_entry, view.status_menu, view.sort_menu):
        x = widget.winfo_rootx() - app.winfo_rootx()
        assert x >= 0 and x + widget.winfo_width() <= win_w, widget
    app._open_maximized()  # restore maximized size for later tests
    for _ in range(10):
        app.update()


def test_fullscreen_toggle(app):
    """F11 toggles borderless fullscreen; Escape exits it."""
    try:
        before = bool(app.attributes("-fullscreen"))
    except Exception:
        pytest.skip("fullscreen attribute unsupported in this environment")
    app._toggle_fullscreen()
    app.update()
    if bool(app.attributes("-fullscreen")) == before:
        # No window manager (bare Xvfb): Tk silently ignores the
        # fullscreen attribute. On a real desktop it flips.
        pytest.skip("fullscreen requires a window manager")
    assert bool(app.attributes("-fullscreen")) == (not before)
    app._exit_fullscreen()
    app.update()
    assert not bool(app.attributes("-fullscreen"))


def test_count_up_reaches_exact_value(app):
    """Stat-card animation must end exactly at the API value."""
    login_as(app, ADMIN_EMAIL, ADMIN_PASSWORD)
    payload = app.client.get("/api/complaints",
                             params={"page": 0, "size": 1})
    total = payload.get("totalElements", 0)
    card = app.content_views["admin_dashboard"].cards["total"]
    ok = wait_until(
        app,
        lambda: card.value_label.cget("text") == str(total),
        timeout=10,
    )
    assert ok, (f"count-up stuck at {card.value_label.cget('text')!r}, "
                f"expected {total!r}")
    assert card.value_label.cget("text").isdigit()


def test_search_debounce_and_filter(app):
    """Keystrokes schedule one debounced search; filter empties the table."""
    login_as(app, ADMIN_EMAIL, ADMIN_PASSWORD)
    app.show_view("complaints")
    view = app.content_views["complaints"]
    view.on_show()
    assert wait_until(app, lambda: len(view.tree.get_children()) > 0)

    # debounce schedules exactly one pending search
    view._schedule_search()
    assert view._debounce_id is not None
    app.after_cancel(view._debounce_id)
    view._debounce_id = None

    # direct filter: nonsense text -> zero rows
    view.search_entry.delete(0, "end")
    view.search_entry.insert(0, "zzz_no_such_complaint_qq")
    view.on_search()
    assert wait_until(app, lambda: len(view.tree.get_children()) == 0,
                      timeout=8)
    assert "0" in view.page_label.cget("text")

    # cleanup the filter for any later use
    view.search_entry.delete(0, "end")
    view.on_search()


def test_horizontal_scrollbar_present(app):
    """Tables use grid layout with a horizontal scrollbar for narrow windows."""
    login_as(app, ADMIN_EMAIL, ADMIN_PASSWORD)
    app.show_view("complaints")
    view = app.content_views["complaints"]
    app.update()
    from tkinter import ttk
    # the tree itself must be gridded (weight layout, not packed)
    assert view.tree.grid_info(), "tree should use grid geometry"
    scrollbars = [w for w in view.tree.master.winfo_children()
                  if isinstance(w, ttk.Scrollbar)]
    orients = [str(w.cget("orient")) for w in scrollbars]
    assert "horizontal" in orients, orients
    assert "vertical" in orients, orients


# ----------------------------------------------------------------------
# Professional enhancement: toasts, dialogs, validation, keyboard
# ----------------------------------------------------------------------

def _walk(widget):
    yield widget
    for child in widget.winfo_children():
        yield from _walk(child)


def _find_label_text(root, needle):
    for widget in _walk(root):
        if type(widget).__name__ == "CTkLabel":
            try:
                if needle in str(widget.cget("text")):
                    return widget
            except Exception:
                pass
    return None


def _find_button(root, text):
    for widget in _walk(root):
        if type(widget).__name__ == "CTkButton":
            try:
                if str(widget.cget("text")) == text:
                    return widget
            except Exception:
                pass
    return None


def _find_toplevel(app):
    for child in app.winfo_children():
        if type(child).__name__ == "CTkToplevel":
            return child
    return None


def _focus_inside(app, widget):
    current = app.focus_get()
    if current is None:
        return False
    return str(current).startswith(str(widget))


def test_validation_helpers():
    from components.validation import is_valid_email, password_problem

    assert is_valid_email("user@example.com")
    assert is_valid_email("a@b.co")
    assert not is_valid_email("not-an-email")
    assert not is_valid_email("two@@x.com")
    assert not is_valid_email("")
    assert "at least 8" in password_problem("short")
    assert password_problem("LongEnough1") == ""
    assert "at most 128" in password_problem("x" * 129)


def test_friendly_messages(app):
    from api_client import ApiError as _ApiError

    assert "permission" in app.friendly_message(_ApiError("nope", 403))
    assert "session has expired" in app.friendly_message(
        _ApiError("unauthorized", 401))
    assert "Cannot connect" in app.friendly_message(
        _ApiError("connection refused", None))
    assert app.friendly_message(_ApiError("Email taken", 400)) == \
        "Email taken"
    raw = Exception("<urlopen error [Errno 61] Connection refused>")
    assert "Cannot connect" in app.friendly_message(raw)


def test_toast_shows_and_auto_dismisses(app):
    app.toasts.show("success", "Saved successfully!", duration_ms=600)
    app.update()
    assert _find_label_text(app, "Saved successfully!") is not None
    assert wait_until(app, lambda: len(app.toasts._cards) == 0,
                      timeout=6)
    app.update()
    assert _find_label_text(app, "Saved successfully!") is None


def test_toast_error_with_retry_action(app):
    fired = []
    app.toasts.show("error", "Boom", duration_ms=8000,
                    retry_label="Retry",
                    action_cmd=lambda: fired.append(True))
    app.update()
    button = _find_button(app, "Retry")
    assert button is not None
    button.invoke()
    assert fired == [True]
    app.toasts._dismiss(app.toasts._cards[0][0]) \
        if app.toasts._cards else None


def test_ask_confirm_cancel_and_confirm(app):
    from components.dialogs import ask_confirm

    outcome = {}

    def click(text):
        dialog = _find_toplevel(app)
        if dialog is not None:
            button = _find_button(dialog, text)
            if button is not None:
                button.invoke()
                return
        app.after(120, lambda: click(text))

    app.after(250, lambda: click("Cancel"))
    outcome["cancel"] = ask_confirm(
        app, "Proceed?", "Are you sure?", confirm_label="Yes, proceed")
    assert outcome["cancel"] is False

    app.after(250, lambda: click("Yes, proceed"))
    outcome["confirm"] = ask_confirm(
        app, "Proceed?", "Are you sure?", confirm_label="Yes, proceed")
    assert outcome["confirm"] is True


def test_ask_text_type_and_escape(app):
    from components.dialogs import ask_text

    def fill_and_ok():
        dialog = _find_toplevel(app)
        if dialog is None:
            app.after(120, fill_and_ok)
            return
        for widget in _walk(dialog):
            if type(widget).__name__ == "CTkTextbox":
                widget.insert("1.0", "because reasons")
                break
        button = _find_button(dialog, "OK")
        if button is not None:
            button.invoke()

    def press_escape():
        dialog = _find_toplevel(app)
        if dialog is None:
            app.after(120, press_escape)
            return
        dialog.event_generate("<Escape>")

    app.after(250, fill_and_ok)
    assert ask_text(app, "Reason", "Why?") == "because reasons"

    app.after(250, press_escape)
    assert ask_text(app, "Reason", "Why?") is None


def test_login_field_validation_and_focus(app):
    app.show_view("login")
    view = app.auth_views["login"]
    view.email_entry.delete(0, "end")
    view.password_entry.delete(0, "end")
    view.on_login()
    app.update()
    assert "required" in str(view.email_error_label.cget("text"))
    assert _focus_inside(app, view.email_entry)

    view.email_entry.insert(0, "not-an-email")
    view.password_entry.insert(0, "whatever123")
    view.on_login()
    app.update()
    assert "valid email" in str(view.email_error_label.cget("text"))
    assert _focus_inside(app, view.email_entry)


def test_login_double_submit_ignored(app):
    app.show_view("login")
    view = app.auth_views["login"]
    calls = []
    original = app.session.login

    def slow_login(email, password):
        calls.append(1)
        time.sleep(0.4)
        return original(email, password)

    app.session.login = slow_login
    try:
        view.email_entry.delete(0, "end")
        view.email_entry.insert(0, ADMIN_EMAIL)
        view.password_entry.delete(0, "end")
        view.password_entry.insert(0, ADMIN_PASSWORD)
        view.on_login()
        view.on_login()  # must be ignored while the first is in flight
        assert wait_until(app, lambda: app.session.user is not None)
        assert len(calls) == 1
    finally:
        app.session.login = original


def test_register_short_password_field_error(app):
    app.show_view("register")
    view = app.auth_views["register"]
    view.fields["name"].delete(0, "end")
    view.fields["name"].insert(0, "Short Pass")
    view.fields["email"].delete(0, "end")
    view.fields["email"].insert(0, "shortpass@example.com")
    view.fields["password"].delete(0, "end")
    view.fields["password"].insert(0, "abc")
    view.fields["confirm"].delete(0, "end")
    view.fields["confirm"].insert(0, "abc")
    view.on_submit()
    app.update()
    assert "at least 8" in str(view.field_errors["password"].cget("text"))
    assert "at least 8" in str(view.message_label.cget("text"))
    assert _focus_inside(app, view.fields["password"])


def test_sidebar_collapse_and_role_nav(app):
    assert login_as(app, ADMIN_EMAIL, ADMIN_PASSWORD)
    app.update()
    assert "help" in app.sidebar.nav_buttons
    assert "users" in app.sidebar.nav_buttons
    width_before = app.sidebar.winfo_width()
    app.sidebar.toggle_collapsed()
    assert wait_until(app, lambda: app.sidebar.winfo_width() <= 100)
    assert app.sidebar.winfo_width() < width_before
    app.sidebar.toggle_collapsed()
    assert wait_until(
        app, lambda: app.sidebar.winfo_width() >= width_before - 10)

    app.show_view("complaints")
    app.update()
    active = app.sidebar.nav_buttons["complaints"]
    assert str(active.cget("fg_color")) not in ("",)


def test_help_view_lists_shortcuts(app):
    app.show_view("help")
    app.update()
    assert app._current_view == "help"
    assert _find_label_text(app, "Ctrl+1") is not None
    assert _find_label_text(app, "Ctrl+R") is not None
    assert _find_label_text(app, "F11") is not None


def test_keyboard_navigation_shortcuts(app):
    assert login_as(app, ADMIN_EMAIL, ADMIN_PASSWORD)
    app.show_view("admin_dashboard")
    app.update()

    app.event_generate("<Control-Key-2>")
    assert wait_until(app, lambda: app._current_view == "complaints")
    app.event_generate("<Control-Key-1>")
    assert wait_until(app, lambda: app._current_view == "admin_dashboard")

    # Ctrl+F lands in the complaints search box.
    app.event_generate("<Control-f>")
    assert wait_until(app, lambda: app._current_view == "complaints")
    assert wait_until(
        app,
        lambda: _focus_inside(
            app, app.content_views["complaints"].search_entry))

    # Ctrl+R refreshes when not typing, and is ignored while typing.
    view = app.content_views["complaints"]
    counter = {"n": 0}
    original_load = view.load

    def counting_load():
        counter["n"] += 1
        return original_load()

    view.load = counting_load
    try:
        # Settle first: focus inside the search box, no load in flight,
        # and any pending reload drained, so counts are attributable.
        view.search_entry.focus_set()
        assert wait_until(
            app, lambda: _focus_inside(app, view.search_entry))
        assert wait_until(app, lambda: not view._loading)
        time.sleep(0.4)
        app.update()
        before = counter["n"]
        app.focus_get().event_generate("<Control-r>")
        app.update()
        app.update()
        assert counter["n"] == before  # typing in a field: not hijacked

        view.tree.focus_set()
        assert wait_until(app, lambda: _focus_inside(app, view.tree))
        app.focus_get().event_generate("<Control-r>")
        assert wait_until(app, lambda: counter["n"] > before)
    finally:
        view.load = original_load


def test_tree_keyboard_open(app):
    app.show_view("complaints")
    view = app.content_views["complaints"]
    assert wait_until(
        app,
        lambda: not view._loading
        and len(view.tree.get_children()) >= 1)

    opened = {"id": None}

    def try_open():
        if app._current_view == "details" and opened["id"]:
            return True
        ids = view.tree.get_children()
        if not ids or view._loading:
            return False
        opened["id"] = ids[0]
        view.tree.selection_set(ids[0])
        view.tree.focus_set()
        app.update()
        view.tree.event_generate("<Return>")
        app.update()
        return app._current_view == "details"

    assert wait_until(app, try_open)
    assert app.content_views["details"].complaint_id == opened["id"]


def _make_customer_and_complaint(app, prefix):
    import uuid
    unique = uuid.uuid4().hex[:8]
    email = f"{prefix}_{unique}@example.com"
    client = ApiClient()
    client.post("/api/auth/register",
                {"name": "Enh Owner", "email": email,
                 "password": "Password123"})
    client.set_token(client.post(
        "/api/auth/login",
        {"email": email, "password": "Password123"})["token"])
    categories = client.get("/api/categories")
    complaint = client.post(
        "/api/complaints",
        {"title": f"{prefix} complaint {unique}",
         "description": "created by enhancement tests",
         "categoryId": categories[0]["id"]})
    return email, complaint


def test_comment_double_post_prevented_and_privacy(app):
    email, complaint = _make_customer_and_complaint(app, "enhowner")
    assert login_as(app, email, "Password123")
    app.show_view("details", complaint_id=complaint["id"])
    details = app.content_views["details"]
    section = details.comments_section
    assert wait_until(app, lambda: details.complaint is not None)
    # Customers never see the internal-notes UI at all.
    assert not section.internal_row.winfo_ismapped()
    assert not section.internal_card.winfo_ismapped()

    original_post = app.client.post
    calls = []

    def slow_post(path, json_body=None):
        if path.endswith("/comments"):
            calls.append(1)
            time.sleep(0.5)
        return original_post(path, json_body)

    app.client.post = slow_post
    try:
        section.public_entry.delete(0, "end")
        section.public_entry.insert(0, "Please update me soon")
        section.add_public()
        section.add_public()  # in flight: must be ignored
        assert wait_until(app, lambda: not section._posting)
        assert len(calls) == 1
    finally:
        app.client.post = original_post


def test_details_unassign_requires_confirmation(app):
    import views.complaint_details_view as details_module

    assert login_as(app, ADMIN_EMAIL, ADMIN_PASSWORD)
    _email, complaint = _make_customer_and_complaint(app, "enhassign")
    agents = app.client.get("/api/agents")
    active_agents = [a for a in agents if a.get("active")]
    assert active_agents
    app.client.patch(f"/api/complaints/{complaint['id']}/assign",
                     {"agentId": active_agents[0]["id"]})

    app.show_view("details", complaint_id=complaint["id"])
    details = app.content_views["details"]
    assert wait_until(app, lambda: details.complaint is not None)
    assert wait_until(app, lambda: not details._loading)

    original_post = app.client.post
    original_patch = app.client.patch
    calls = []

    def spy_patch(path, json_body=None):
        calls.append(path)
        return original_patch(path, json_body)

    app.client.patch = spy_patch
    original_confirm = details_module.ask_confirm
    try:
        details_module.ask_confirm = lambda *a, **k: False
        details._unassign()
        app.update()
        assert not [c for c in calls if c.endswith("/unassign")]

        details_module.ask_confirm = lambda *a, **k: True
        details._unassign()
        assert wait_until(
            app, lambda: any(c.endswith("/unassign") for c in calls))
    finally:
        details_module.ask_confirm = original_confirm
        app.client.patch = original_patch
        app.client.post = original_post


def test_users_deactivate_requires_confirmation(app):
    import views.users_view as users_module

    assert login_as(app, ADMIN_EMAIL, ADMIN_PASSWORD)
    email, _complaint = _make_customer_and_complaint(app, "enhuser")
    app.show_view("users")
    users = app.content_views["users"]
    assert wait_until(
        app,
        lambda: any(
            str(r[1]) == email for r in (
                users.customers_tree.item(i, "values")
                for i in users.customers_tree.get_children())))

    original_patch = app.client.patch
    calls = []

    def spy_patch(path, json_body=None):
        calls.append(path)
        return original_patch(path, json_body)

    app.client.patch = spy_patch
    original_confirm = users_module.ask_confirm
    try:
        for item_id in users.customers_tree.get_children():
            values = users.customers_tree.item(item_id, "values")
            if str(values[1]) == email:
                users.customers_tree.selection_set(item_id)
                break
        users_module.ask_confirm = lambda *a, **k: False
        users._set_customer_active(False)
        app.update()
        assert not [c for c in calls if "/status" in c]

        users_module.ask_confirm = lambda *a, **k: True
        users._set_customer_active(False)
        assert wait_until(
            app, lambda: any("/status" in c for c in calls))
        assert wait_until(
            app,
            lambda: any(
                str(r[4]) == "No" for r in (
                    users.customers_tree.item(i, "values")
                    for i in users.customers_tree.get_children()
                    if str(users.customers_tree.item(i, "values")[1])
                    == email)))
        # Cleanup: reactivate directly through the API.
        customers = app.client.get("/api/customers")
        for customer in customers:
            if customer.get("email") == email:
                original_patch(
                    f"/api/customers/{customer['id']}/status",
                    {"active": True})
    finally:
        users_module.ask_confirm = original_confirm
        app.client.patch = original_patch


def test_empty_states_for_new_users(app):
    import uuid
    unique = uuid.uuid4().hex[:8]
    email = f"enh_empty_{unique}@example.com"
    registrar = ApiClient()
    registrar.post("/api/auth/register",
                   {"name": "Empty Owner", "email": email,
                    "password": "Password123"})
    assert login_as(app, email, "Password123")
    complaints = app.content_views["complaints"]
    app.show_view("complaints")
    assert wait_until(
        app,
        lambda: "not submitted any complaints"
        in str(complaints.empty_label.cget("text")))
    assert wait_until(
        app,
        lambda: complaints.empty_label.cget("text") != "")


def test_ctrl_n_opens_and_escape_closes_dialog(app):
    email, _complaint = _make_customer_and_complaint(app, "enhctrl")
    assert login_as(app, email, "Password123")
    app.show_view("complaints")
    app.event_generate("<Control-n>")
    dialog = None
    deadline = time.time() + 8
    while time.time() < deadline and dialog is None:
        app.update()
        dialog = _find_toplevel(app)
        time.sleep(0.03)
    assert dialog is not None
    assert _find_label_text(dialog, "Submit a new complaint") is not None
    # Synthetic key events land on the focused widget (as real keys
    # do); wait until the dialog has taken focus, then send Escape.
    assert wait_until(
        app, lambda: _focus_inside(app, dialog), timeout=6)
    (app.focus_get() or dialog).event_generate("<Escape>")
    assert wait_until(
        app, lambda: _find_toplevel(app) is None, timeout=6)


def test_expired_session_returns_to_login(app):
    assert login_as(app, ADMIN_EMAIL, ADMIN_PASSWORD)
    app.show_view("complaints")
    complaints = app.content_views["complaints"]
    assert wait_until(app, lambda: not complaints._loading)
    app.client.set_token("definitely-invalid-token")
    complaints.load()
    assert wait_until(app, lambda: app._current_view == "login")
    assert app.session.user is None
