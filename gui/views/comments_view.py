"""Comments & internal notes section for the complaint details screen.

Privacy (enforced by the backend, mirrored here for usability):
- every authenticated user reads/writes PUBLIC comments,
- only ADMIN / AGENT see internal notes and get the internal composer,
- customers never receive internal notes (the backend filters them
  out of GET /api/complaints/{id}/comments).

Buttons are never the security mechanism - the backend re-checks
authorization on every request.
"""

import customtkinter as ctk

from components.validation import mark_invalid
from theme import COLORS, FONT
from utils import format_date

# The backend rejects comments longer than 2000 non-whitespace chars.
MAX_COMMENT_LENGTH = 2000


class CommentsSection(ctk.CTkFrame):
    """Conversation-style public comments + distinct internal notes."""

    def __init__(self, master, host):
        """host is the owning screen (provides api_call / run_in_
        background through the app)."""
        super().__init__(
            master, fg_color=COLORS["card"], corner_radius=16,
            border_width=1, border_color=COLORS["border"],
        )
        self.host = host
        self.app = host.app
        self.complaint_id = None
        self._posting = False

        # --- header ---------------------------------------------------
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=18, pady=(14, 4))
        ctk.CTkLabel(header, text=  "Comments" ,
                     text_color=COLORS["text"],
                     font=FONT["h2"]).pack(side="left")
        self.count_label = ctk.CTkLabel(
            header, text="", text_color=COLORS["subtext"],
            font=FONT["small"],
        )
        self.count_label.pack(side="right")

        # --- public conversation --------------------------------------
        self.public_box = ctk.CTkScrollableFrame(
            self, height=210, fg_color=COLORS["bg"], corner_radius=12,
        )
        self.public_box.pack(fill="both", expand=True, padx=16, pady=(4, 8))

        # Stable inner container: clearing a render only destroys its
        # children - never the scrollable frame's own internals.
        self.public_list = ctk.CTkFrame(self.public_box,
                                        fg_color="transparent")
        self.public_list.pack(fill="x")

        self.public_empty = ctk.CTkLabel(
            self.public_list,
            text=  "No public comments yet - start the conversation." ,
            text_color=COLORS["subtext"], font=FONT["body"],
        )

        # --- internal notes -------------------------------------------
        self.internal_card = ctk.CTkFrame(
            self, fg_color=COLORS["internal_bg"], corner_radius=12,
            border_width=1, border_color=COLORS["warning"],
        )
        self.internal_card.pack(fill="x", padx=16, pady=(0, 8))

        internal_header = ctk.CTkFrame(self.internal_card,
                                       fg_color="transparent")
        internal_header.pack(fill="x", padx=14, pady=(10, 2))
        ctk.CTkLabel(
            internal_header, text=  "⚠  INTERNAL NOTES" ,
            text_color=COLORS["warning"], font=FONT["bold"],
        ).pack(side="left")
        ctk.CTkLabel(
            internal_header,
            text=  "Staff only - never visible to customers" ,
            text_color=COLORS["subtext"], font=FONT["small"],
        ).pack(side="right")

        self.internal_box = ctk.CTkFrame(self.internal_card,
                                         fg_color="transparent")
        self.internal_box.pack(fill="x", padx=14, pady=(4, 12))

        # --- composers -------------------------------------------------
        public_row = ctk.CTkFrame(self, fg_color="transparent")
        public_row.pack(fill="x", padx=16, pady=(0, 6))
        self.public_entry = ctk.CTkEntry(
            public_row, height=40,
            placeholder_text=  "Write a public comment..." ,
            fg_color=COLORS["input"], border_color=COLORS["border"],
            text_color=COLORS["text"], corner_radius=10,
        )
        self.public_entry.pack(side="left", fill="x", expand=True)
        self.public_entry.bind("<Return>", lambda _e: self.add_public())
        self.public_entry.bind(
            "<KeyRelease>", lambda _e: mark_invalid(self.public_entry, False))
        self.public_button = ctk.CTkButton(
            public_row, text=  "Send" , width=90, height=40,
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            text_color=COLORS["on_primary"], font=FONT["bold"],
            corner_radius=10,
            command=self.add_public,
        )
        self.public_button.pack(side="right", padx=(10, 0))

        self.internal_row = ctk.CTkFrame(self, fg_color="transparent")
        self.internal_entry = ctk.CTkEntry(
            self.internal_row, height=40,
            placeholder_text=  "Add an internal note (staff only)..." ,
            fg_color=COLORS["input"],
            border_color=COLORS["internal_border"],
            text_color=COLORS["text"],
            corner_radius=10,
        )
        self.internal_entry.pack(side="left", fill="x", expand=True)
        self.internal_entry.bind("<Return>",
                                 lambda _e: self.add_internal())
        self.internal_entry.bind(
            "<KeyRelease>",
            lambda _e: mark_invalid(self.internal_entry, False))
        self.internal_button = ctk.CTkButton(
            self.internal_row, text=  "Add Note" , width=110, height=40,
            fg_color=COLORS["warning"], hover_color=COLORS["internal_hover"],
            text_color=COLORS["internal_text"], font=FONT["bold"], corner_radius=10,
            command=self.add_internal,
        )
        self.internal_button.pack(side="right", padx=(10, 0))

    # ------------------------------------------------------------------

    def load(self, complaint_id):
        """Fetch and display comments (runs in a background thread)."""
        self.complaint_id = complaint_id

        def work():
            return self.app.client.get(
                f"/api/complaints/{complaint_id}/comments"
            )

        def on_success(comments):
            self._render(comments)

        def on_error(error):
            self.app.show_error(error)

        self.app.run_in_background(work, on_success, on_error)

    def _render(self, comments):
        session = self.app.session
        user = session.user or {}
        my_id = user.get("id")

        public = [c for c in comments if c.get("type") == "PUBLIC"]
        internal = [c for c in comments if c.get("type") == "INTERNAL"]

        # --- public conversation --------------------------------------
        # Keep the cached empty-label alive; only remove rendered rows.
        for child in self.public_list.winfo_children():
            if child is not self.public_empty:
                child.destroy()

        if not public:
            self.public_empty.pack(pady=40)
        else:
            self.public_empty.pack_forget()
            for comment in public:
                self._bubble(comment, my_id)

            # Scroll to the newest comment.
            try:
                self.public_box._parent_canvas.yview_moveto(1.0)
            except Exception:
                pass

        self.count_label.configure(
            text=  "{public} public  ·  {internal} internal" .format(
                public=len(public), internal=len(internal)))

        # --- internal notes -------------------------------------------
        # Customers simply never receive notes from the backend; hide
        # the section entirely when there is nothing to show.
        for child in self.internal_box.winfo_children():
            child.destroy()

        if internal:
            for note in internal:
                self._note(note, my_id)
            self.internal_card.pack(fill="x", padx=16, pady=(0, 8))
        elif session.is_admin or session.is_agent:
            ctk.CTkLabel(
                self.internal_box,
                text=  "No internal notes yet." ,
                text_color=COLORS["subtext"], font=FONT["body"],
            ).pack(anchor="w", pady=4)
            self.internal_card.pack(fill="x", padx=16, pady=(0, 8))
        else:
            self.internal_card.pack_forget()

        # --- composer visibility ---------------------------------------
        # Convenience only - the backend rejects anything unauthorized.
        if session.is_admin or session.is_agent:
            self.internal_row.pack(fill="x", padx=16, pady=(0, 14))
        else:
            self.internal_row.pack_forget()

    def _author_text(self, comment, my_id):
        author = comment.get("authorUserId", "")
        if author == my_id:
            return   "You" 
        # Admins can resolve user ids through the admin-only lists.
        if self.app.session.is_admin:
            resolved = self.host.resolve_user_name(author)
            if resolved:
                return resolved
        if self.app.session.is_customer:
            return   "Support team" 
        return   "User" 

    def _bubble(self, comment, my_id):
        mine = comment.get("authorUserId") == my_id
        row = ctk.CTkFrame(self.public_list, fg_color="transparent")
        row.pack(fill="x", pady=4)

        bubble = ctk.CTkFrame(
            row,
            fg_color=COLORS["mine"] if mine else COLORS["card_alt"],
            corner_radius=14,
        )
        bubble.pack(anchor="e" if mine else "w", padx=(60, 4) if mine
                    else (4, 60))

        meta = ctk.CTkFrame(bubble, fg_color="transparent")
        meta.pack(fill="x", padx=14, pady=(9, 0))
        ctk.CTkLabel(
            meta, text=self._author_text(comment, my_id),
            text_color="#FFFFFF" if mine else COLORS["text"],
            font=FONT["bold"],
        ).pack(side="left")
        ctk.CTkLabel(
            meta, text=format_date(comment.get("createdAt")),
            text_color=COLORS["subtext"], font=FONT["small"],
        ).pack(side="right")

        ctk.CTkLabel(
            bubble,
            text=comment.get("content", ""),
            text_color="#E8EAF6" if mine else COLORS["text"],
            font=FONT["body"], wraplength=520, justify="left",
            anchor="w",
        ).pack(fill="x", padx=14, pady=(2, 10))

    def _note(self, note, my_id):
        frame = ctk.CTkFrame(
            self.internal_box, fg_color=COLORS["card"],
            corner_radius=10, border_width=1,
            border_color=COLORS["internal_border"],
        )
        frame.pack(fill="x", pady=4)

        meta = ctk.CTkFrame(frame, fg_color="transparent")
        meta.pack(fill="x", padx=12, pady=(8, 0))
        ctk.CTkLabel(
            meta,
            text=  "INTERNAL · {author}" .format(
                author=self._author_text(note, my_id)),
            text_color=COLORS["warning"], font=FONT["small"],
        ).pack(side="left")
        ctk.CTkLabel(
            meta, text=format_date(note.get("createdAt")),
            text_color=COLORS["subtext"], font=FONT["small"],
        ).pack(side="right")

        ctk.CTkLabel(
            frame, text=note.get("content", ""),
            text_color=COLORS["text"], font=FONT["body"],
            wraplength=560, justify="left", anchor="w",
        ).pack(fill="x", padx=12, pady=(2, 9))

    # ------------------------------------------------------------------

    def add_public(self):
        self._add("PUBLIC")

    def add_internal(self):
        self._add("INTERNAL")

    def _add(self, comment_type):
        if self._posting:
            return  # one post at a time; Enter/clicks are ignored
        if not self.complaint_id:
            return
        entry = self.public_entry if comment_type == "PUBLIC" \
            else self.internal_entry
        button = self.public_button if comment_type == "PUBLIC" \
            else self.internal_button
        content = entry.get().strip()
        if not content:
            mark_invalid(entry, True)
            self.app.show_warning(  "Please enter some text first." )
            entry.focus_set()
            return
        if len(content) > MAX_COMMENT_LENGTH:
            mark_invalid(entry, True)
            self.app.show_warning(
                "A comment may be at most {n} characters.".format(
                    n=MAX_COMMENT_LENGTH))
            entry.focus_set()
            return
        mark_invalid(entry, False)

        self._posting = True
        original_text = button.cget("text")
        button.configure(state="disabled", text="Sending...")

        def work():
            return self.app.client.post(
                f"/api/complaints/{self.complaint_id}/comments",
                {"content": content, "type": comment_type},
            )

        def on_success(_comment):
            self._posting = False
            button.configure(state="normal", text=original_text)
            entry.delete(0, "end")
            self.load(self.complaint_id)
            # A customer reply can change the complaint status/history.
            if hasattr(self.host, "on_comment_added"):
                self.host.on_comment_added()

        def on_error(error):
            self._posting = False
            button.configure(state="normal", text=original_text)
            # Entered text stays in the composer for a retry.
            self.app.show_error(error)

        self.app.run_in_background(work, on_success, on_error)
