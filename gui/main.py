"""Entry point for the Complaint Manager desktop GUI (CustomTkinter).

Run the backend first, then:

    python gui/main.py
"""

import queue
import threading

import customtkinter as ctk

from api_client import ApiClient, ApiError
from auth import Session
from components.dialogs import ask_confirm
from components.sidebar import Sidebar, load_bg_glow
from components.toasts import ToastManager
from components.topbar import Topbar
from config import APP_NAME, BASE_URL
from theme import COLORS
from views.admin_dashboard import AdminDashboard
from views.agent_dashboard import AgentDashboard
from views.complaint_details_view import ComplaintDetailsView
from views.complaints_view import ComplaintsView
from views.customer_dashboard import CustomerDashboard
from views.help_view import HelpView
from views.login_view import LoginView
from views.register_view import RegisterView
from views.users_view import UsersView

# View key -> (topbar title, subtitle)
VIEW_TITLES = {
    "customer_dashboard": (  "Dashboard" ,   "Your complaints at a glance" ),
    "agent_dashboard": (  "Dashboard" ,   "Your assigned work" ),
    "admin_dashboard": (  "Dashboard" ,   "System overview" ),
    "complaints": (  "Complaints" ,   "Search, filter and open complaints" ),
    "details": (  "Complaint Details" , ""),
    "users": (  "User Management" ,   "Customers and agents" ),
    "help": (  "Help & Shortcuts" ,   "Keyboard shortcuts and tips" ),
}

# Role -> sidebar navigation items
ROLE_NAV = {
    "CUSTOMER": [
        ("customer_dashboard",   "Dashboard" ),
        ("complaints",   "Complaints" ),
        ("help",   "Help" ),
    ],
    "AGENT": [
        ("agent_dashboard",   "Dashboard" ),
        ("complaints",   "Complaints" ),
        ("help",   "Help" ),
    ],
    "ADMIN": [
        ("admin_dashboard",   "Dashboard" ),
        ("complaints",   "Complaints" ),
        ("users",   "User Management" ),
        ("help",   "Help" ),
    ],
}


class App(ctk.CTk):
    """Main window: authentication screens + role-based shell."""

    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.title(APP_NAME)
        self.minsize(900, 620)
        self._open_maximized()
        self.configure(fg_color=COLORS["bg"])

        self.client = ApiClient(BASE_URL)
        self.session = Session(self.client)
        self._current_view = None
        self._details_id = None
        # Worker threads hand results to the UI thread through this
        # queue; it is drained by _poll_background on the Tk thread.
        self._bg_results = queue.Queue()
        self.after(50, self._poll_background)

        # --- full-screen host for login / register --------------------
        self.auth_host = ctk.CTkFrame(self, fg_color=COLORS["bg"],
                                      corner_radius=0)
        self.auth_host.pack(fill="both", expand=True)
        self.auth_host.grid_rowconfigure(0, weight=1)
        self.auth_host.grid_columnconfigure(0, weight=1)

        # Soft-glow backdrop (Pillow-generated) behind the auth cards.
        self.auth_glow = ctk.CTkLabel(
            self.auth_host, image=load_bg_glow(), text="",
        )
        self.auth_glow.place(relx=0, rely=0, relwidth=1, relheight=1)

        # --- shell (sidebar + topbar + content), hidden until login ---
        self.shell_host = ctk.CTkFrame(self, fg_color=COLORS["bg"],
                                       corner_radius=0)
        self.sidebar = Sidebar(self.shell_host, self)
        self.sidebar.pack(side="left", fill="y")

        right = ctk.CTkFrame(self.shell_host, fg_color="transparent")
        right.pack(side="right", fill="both", expand=True)
        self.right_host = right
        self.topbar = Topbar(right, self)
        self.topbar.pack(fill="x")

        self.content = ctk.CTkFrame(right, fg_color=COLORS["bg"],
                                    corner_radius=0)
        self.content.pack(fill="both", expand=True)
        self.content.grid_rowconfigure(0, weight=1)
        self.content.grid_columnconfigure(0, weight=1)

        self._session_expired_handling = False
        # Toast notifications render above every other widget.
        self.toasts = ToastManager(self)
        self._build_views()
        self.show_view("login")
        self.bind("<F11>", self._toggle_fullscreen)
        self.bind("<Escape>", self._exit_fullscreen)
        self._bind_shortcuts()

    def _open_maximized(self):
        """Start maximized using the available screen area.

        Sizes the window to the full screen first (works even without
        a supporting window manager), then requests the zoomed state
        so real window managers clamp it to the work area. This is
        not borderless fullscreen: the taskbar/dock stays accessible.
        Press F11 for true fullscreen.
        """
        width = self.winfo_screenwidth()
        height = self.winfo_screenheight()
        self.geometry(f"{width}x{height}+0+0")
        try:
            self.state("zoomed")
        except Exception:
            pass

    def _toggle_fullscreen(self, _event=None):
        """F11: toggle borderless fullscreen (no clipped controls)."""
        try:
            self.attributes("-fullscreen",
                            not bool(self.attributes("-fullscreen")))
        except Exception:
            pass

    def _exit_fullscreen(self, _event=None):
        """Escape: leave fullscreen."""
        try:
            self.attributes("-fullscreen", False)
        except Exception:
            pass

    def _build_views(self):
        """Create auth + content views."""
        self.auth_views = {}
        for name, view_class in (("login", LoginView),
                                 ("register", RegisterView)):
            view = view_class(self.auth_host, self)
            view.grid(row=0, column=0, sticky="nsew")
            self.auth_views[name] = view

        self.content_views = {}
        for name, view_class in (
            ("customer_dashboard", CustomerDashboard),
            ("agent_dashboard", AgentDashboard),
            ("admin_dashboard", AdminDashboard),
            ("complaints", ComplaintsView),
            ("details", ComplaintDetailsView),
            ("users", UsersView),
            ("help", HelpView),
        ):
            view = view_class(self.content, self)
            view.grid(row=0, column=0, sticky="nsew")
            self.content_views[name] = view

    # ------------------------------------------------------------------
    # Navigation
    # ------------------------------------------------------------------

    def show_view(self, name, **kwargs):
        """Display a view (login/register are full-screen)."""
        if name in self.auth_views:
            self.shell_host.pack_forget()
            if not self.auth_host.winfo_ismapped():
                self.auth_host.pack(fill="both", expand=True)
            view = self.auth_views[name]
            if hasattr(view, "on_show"):
                view.on_show()
            view.tkraise()
            self._current_view = name
            return

        # Shell views
        self.auth_host.pack_forget()
        if not self.shell_host.winfo_ismapped():
            self.shell_host.pack(fill="both", expand=True)

        view = self.content_views[name]
        if hasattr(view, "on_show"):
            view.on_show(**kwargs)
        # lift() - not tkraise(): CTkScrollableFrame only forwards lift()
        # to its outer frame, so tkraise() would raise the inner canvas.
        view.lift()
        self._current_view = name
        self._fade_window()
        focus_first = getattr(view, "focus_first", None)
        if callable(focus_first):
            self.after(80, focus_first)
        if name == "details":
            self._details_id = kwargs.get("complaint_id")

        title, subtitle = (x for x in
                           VIEW_TITLES.get(name, (name, "")))
        self.topbar.set_page(title, subtitle)

        nav_key = "complaints" if name == "details" else name
        if nav_key in self.sidebar.nav_buttons:
            self.sidebar.set_active(nav_key)

    def _fade_window(self):
        """Subtle page-transition fade (best-effort, never blocking)."""
        try:
            self.attributes("-alpha", 0.82)
            self.after(35, lambda: self._settle_alpha(1.0))
        except Exception:
            pass

    def _settle_alpha(self, alpha):
        try:
            self.attributes("-alpha", alpha)
        except Exception:
            pass

    def refresh_current(self):
        view = self._current_view_view()
        if view is None:
            return
        if hasattr(view, "refresh"):
            view.refresh()
        elif hasattr(view, "on_show"):
            view.on_show()

    def _current_view_view(self):
        if self._current_view in self.auth_views:
            return self.auth_views[self._current_view]
        if self._current_view in self.content_views:
            return self.content_views[self._current_view]
        return None

    # ------------------------------------------------------------------
    # Authentication lifecycle
    # ------------------------------------------------------------------

    def on_login_success(self):
        """Called by LoginView after the backend accepted the token."""
        user = self.session.user or {}
        nav_items = [(key, label) for key, label in
                     ROLE_NAV.get(self.session.role,
                                  ROLE_NAV["CUSTOMER"])]
        self.sidebar.set_items(nav_items)
        self.sidebar.set_user(user)
        self.topbar.set_user(user)
        self.show_view(self.session.dashboard_view)

    def logout(self):
        def work():
            self.session.logout()

        def on_done(_result):
            self.show_view("login")

        def on_error(_error):
            # Even if the API call failed the local session is cleared.
            self.show_view("login")

        self.run_in_background(work, on_done, on_error)

    # ------------------------------------------------------------------
    # Background execution (keeps the UI responsive)
    # ------------------------------------------------------------------

    def run_in_background(self, work, on_success=None, on_error=None):
        """Run `work()` on a worker thread; deliver the result or the
        exception back on the Tk main thread via the result queue.

        Tkinter is not thread-safe, so worker threads never touch
        widgets or call .after() themselves.
        """

        def runner():
            try:
                result = work()
            except Exception as error:  # ApiError and friends
                if (isinstance(error, ApiError)
                        and error.status == 401
                        and self.client.token
                        and self._current_view not in self.auth_views):
                    # Expired/invalid session on a shell screen: drop
                    # to the login screen instead of a raw API error.
                    callback = lambda _e: self._handle_session_expired()
                else:
                    callback = on_error or (
                        lambda e: self.show_error(
                            getattr(e, "message", str(e)))
                    )
                self._bg_results.put((callback, error))
                return
            if on_success is not None:
                self._bg_results.put((on_success, result))

        threading.Thread(target=runner, daemon=True).start()

    def _poll_background(self):
        """Drain finished background callbacks (runs on the UI thread)."""
        # Reschedule first so a failing callback cannot break the loop.
        self.after(50, self._poll_background)
        while True:
            try:
                callback, value = self._bg_results.get_nowait()
            except queue.Empty:
                return
            try:
                callback(value)
            except Exception as error:
                message = str(error)
                if ("invalid command" in message
                        or "can't invoke" in message
                        or "destroyed" in message):
                    # A view was rebuilt/destroyed mid-flight - harmless.
                    continue
                self.report_callback_exception(
                    type(error), error, error.__traceback__)

    # ------------------------------------------------------------------
    # Feedback helpers
    # ------------------------------------------------------------------

    # ------------------------------------------------------------------
    # Toast notifications (non-blocking) + friendly error messages
    # ------------------------------------------------------------------

    def show_toast(self, kind, message, retry_label=None, action_cmd=None,
                   duration_ms=None):
        self.toasts.show(kind, message, duration_ms=duration_ms,
                         retry_label=retry_label, action_cmd=action_cmd)

    def show_success(self, message):
        self.show_toast("success", message)

    def show_error(self, message):
        self.show_toast("error", self.friendly_message(message))

    def show_warning(self, message):
        self.show_toast("warning", self.friendly_message(message))

    def show_info(self, message):
        self.show_toast("info", message)

    def friendly_message(self, error):
        """Turn raw exceptions / ApiErrors into plain-language text."""
        if isinstance(error, ApiError):
            if error.status == 401:
                return ("Your session has expired. "
                        "Please sign in again.")
            if error.status == 403:
                return ("You don't have permission to perform "
                        "this action.")
            if error.status is None:
                return ("Cannot connect to the server. Please make "
                        "sure the backend is running, then try again.")
            if error.message:
                return error.message
            return "The operation failed. Please try again."
        text = str(error)
        lowered = text.lower()
        if ("urlopen error" in lowered or "connection refused" in lowered
                or "failed to establish" in lowered
                or "name or service not known" in lowered):
            return ("Cannot connect to the server. Please make sure "
                    "the backend is running, then try again.")
        return text

    def _handle_session_expired(self):
        """401 on a shell screen: clear the session, go to login."""
        if self._session_expired_handling:
            return
        self._session_expired_handling = True
        try:
            self.session.clear()
            self.show_toast(
                "warning",
                "Your session has expired. Please sign in again.")
            self.show_view("login")
        finally:
            self._session_expired_handling = False

    def report_callback_exception(self, exc_type, exc_value, _tb):
        """Never show a Python traceback to the user."""
        super().report_callback_exception(exc_type, exc_value, _tb)
        self.show_toast(
            "error",
            "Something went wrong while processing that action. "
            "Please try again.")

    # ------------------------------------------------------------------
    # Keyboard shortcuts (role-aware; see Help view for the full list)
    # ------------------------------------------------------------------

    def _bind_shortcuts(self):
        self.bind("<Control-Key-1>",
                  lambda _e: self._shortcut_go("dashboard"))
        self.bind("<Control-Key-2>",
                  lambda _e: self._shortcut_go("complaints"))
        self.bind("<Control-f>", self._shortcut_search)
        self.bind("<Control-F>", self._shortcut_search)
        self.bind("<Control-r>", self._shortcut_refresh)
        self.bind("<Control-R>", self._shortcut_refresh)
        self.bind("<Control-n>", self._shortcut_new_complaint)
        self.bind("<Control-N>", self._shortcut_new_complaint)
        self.bind("<Control-q>", self._shortcut_quit)
        self.bind("<Control-Q>", self._shortcut_quit)
        self.bind("<Control-b>", lambda _e: self._shortcut_sidebar())
        self.bind("<Control-B>", lambda _e: self._shortcut_sidebar())

    def _in_shell(self):
        return bool(self.client.token) and self._current_view not in (
            None, "login", "register")

    def _focus_is_text_entry(self):
        widget = self.focus_get()
        while widget is not None:
            try:
                cls = str(widget.winfo_class()).lower()
                name = type(widget).__name__.lower()
            except Exception:
                return False
            if ("entry" in cls or "text" in cls
                    or "entry" in name or "textbox" in name):
                return True
            try:
                parent = widget.master
            except Exception:
                return False
            if parent is widget or parent is None:
                return False
            widget = parent
        return False

    def _shortcut_go(self, target):
        if not self._in_shell():
            return "break"
        if target == "dashboard":
            self.show_view(self.session.dashboard_view)
        else:
            self.show_view("complaints")
        return "break"

    def _shortcut_search(self, _event=None):
        if not self._in_shell():
            return "break"
        if self._current_view != "complaints":
            self.show_view("complaints")
        view = self.content_views.get("complaints")
        focus_search = getattr(view, "focus_search", None)
        if callable(focus_search):
            self.after(90, focus_search)
        return "break"

    def _shortcut_refresh(self, _event=None):
        # Never hijack refresh while the user is typing in a field.
        if self._focus_is_text_entry():
            return None
        if self._in_shell():
            self.refresh_current()
            return "break"
        return None

    def _shortcut_new_complaint(self, _event=None):
        if not self._in_shell():
            return "break"
        if self.session.role != "CUSTOMER":
            self.show_toast(
                "warning",
                "Only customers can create new complaints.")
            return "break"
        if self._current_view != "complaints":
            self.show_view("complaints")
        view = self.content_views.get("complaints")
        opener = getattr(view, "open_submit_dialog", None)
        if callable(opener):
            self.after(90, opener)
        return "break"

    def _shortcut_sidebar(self):
        if self._in_shell():
            self.sidebar.toggle_collapsed()
        return "break"

    def _shortcut_quit(self, _event=None):
        if ask_confirm(self,   "Exit the application?" ,
                       "Any unsaved input will be lost. "
                       "Do you really want to exit?",
                       confirm_label="Exit", danger=True):
            self.destroy()
        return "break"


def main():
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
