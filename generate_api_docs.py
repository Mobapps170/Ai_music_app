#!/usr/bin/env python3
"""Generate API documentation PDF for AI Music Streaming App."""

from fpdf import FPDF
from datetime import datetime


class APIPdf(FPDF):
    """Custom PDF class with header/footer."""

    def header(self):
        self.set_font("Helvetica", "B", 10)
        self.set_text_color(100, 100, 100)
        self.cell(0, 8, "AI Music Streaming App - API Documentation", align="L")
        self.ln(10)
        self.set_draw_color(70, 70, 200)
        self.set_line_width(0.5)
        self.line(10, self.get_y(), 200, self.get_y())
        self.ln(4)

    def footer(self):
        self.set_y(-15)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(128)
        self.cell(0, 10, f"Page {self.page_no()}/{{nb}}", align="C")

    # ---- helpers ----
    def section_title(self, title):
        self.ln(4)
        self.set_font("Helvetica", "B", 16)
        self.set_text_color(50, 50, 180)
        self.cell(0, 10, title, new_x="LMARGIN", new_y="NEXT")
        self.set_draw_color(50, 50, 180)
        self.set_line_width(0.4)
        self.line(10, self.get_y(), 200, self.get_y())
        self.ln(4)

    def endpoint_header(self, method, path, summary):
        # method badge
        colors = {
            "GET": (34, 139, 34),
            "POST": (30, 90, 200),
            "PUT": (200, 150, 0),
            "DELETE": (200, 50, 50),
        }
        r, g, b = colors.get(method, (0, 0, 0))

        self.set_font("Helvetica", "B", 11)
        self.set_fill_color(r, g, b)
        self.set_text_color(255, 255, 255)
        w = self.get_string_width(method) + 6
        self.cell(w, 7, method, fill=True)
        self.set_text_color(0, 0, 0)
        self.set_font("Courier", "B", 11)
        self.cell(0, 7, f"  {path}", new_x="LMARGIN", new_y="NEXT")
        self.set_font("Helvetica", "I", 9)
        self.set_text_color(80, 80, 80)
        self.multi_cell(0, 5, summary)
        self.ln(2)

    def label(self, text):
        self.set_font("Helvetica", "B", 9)
        self.set_text_color(60, 60, 60)
        self.cell(0, 5, text, new_x="LMARGIN", new_y="NEXT")

    def param_row(self, name, ptype, required, desc):
        req = "required" if required else "optional"
        self.set_font("Courier", "B", 9)
        self.set_text_color(0)
        line = f"  {name}"
        self.cell(0, 5, line, new_x="LMARGIN", new_y="NEXT")
        self.set_font("Helvetica", "", 8)
        self.set_text_color(80, 80, 80)
        self.cell(0, 4.5, f"      Type: {ptype}  |  {req}  |  {desc}", new_x="LMARGIN", new_y="NEXT")

    def code_block(self, text):
        self.set_font("Courier", "", 8)
        self.set_fill_color(240, 240, 240)
        self.set_text_color(30, 30, 30)
        for line in text.strip().split("\n"):
            self.cell(0, 4.5, "  " + line, fill=True, new_x="LMARGIN", new_y="NEXT")
        self.ln(2)

    def status_line(self, code, desc):
        self.set_font("Helvetica", "B", 9)
        c = (34, 139, 34) if str(code).startswith("2") else (200, 50, 50)
        self.set_text_color(*c)
        self.cell(15, 5, str(code))
        self.set_text_color(0)
        self.set_font("Helvetica", "", 9)
        self.cell(0, 5, desc, new_x="LMARGIN", new_y="NEXT")

    def spacer(self):
        self.ln(3)
        self.set_draw_color(200, 200, 200)
        self.set_line_width(0.2)
        self.line(10, self.get_y(), 200, self.get_y())
        self.ln(5)

    def check_break(self, h=50):
        if self.get_y() + h > 270:
            self.add_page()


def build_pdf(output_path: str):
    pdf = APIPdf()
    pdf.alias_nb_pages()
    pdf.set_auto_page_break(auto=True, margin=20)
    pdf.add_page()

    # ===== Cover / Title =====
    pdf.set_font("Helvetica", "B", 28)
    pdf.set_text_color(50, 50, 180)
    pdf.ln(30)
    pdf.cell(0, 15, "AI Music Streaming App", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 18)
    pdf.set_text_color(80, 80, 80)
    pdf.cell(0, 12, "REST API Documentation", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(10)
    pdf.set_font("Helvetica", "", 11)
    pdf.cell(0, 8, f"Generated: {datetime.now().strftime('%d %B %Y')}", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 8, "Base URL: http://<host>:8000", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 8, "Version: 1.0", align="C", new_x="LMARGIN", new_y="NEXT")

    pdf.ln(20)
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(0)
    pdf.cell(0, 8, "Table of Contents", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    toc = [
        "1. Authentication Endpoints (/auth)",
        "   1.1  POST  /auth/register",
        "   1.2  POST  /auth/login",
        "   1.3  GET   /auth/me",
        "   1.4  DELETE /auth/me",
        "   1.5  POST  /auth/change-password",
        "   1.6  POST  /auth/forgot-password",
        "   1.7  POST  /auth/reset-password",
        "2. Song Endpoints (/songs)",
        "   2.1  GET   /songs",
        "   2.2  GET   /songs/categories",
        "   2.3  GET   /songs/{song_id}",
        "   2.4  GET   /songs/{song_id}/stream",
        "   2.5  GET   /songs/{song_id}/share",
        "   2.6  POST  /songs/{song_id}/like",
        "   2.7  DELETE /songs/{song_id}/like",
        "3. Admin Endpoints (/admin)",
        "   3.1  POST  /admin/songs",
        "   3.2  PUT   /admin/songs/{song_id}",
        "   3.3  DELETE /admin/songs/{song_id}",
        "   3.4  POST  /admin/categories",
        "   3.5  PUT   /admin/categories/{cat_id}",
        "   3.6  DELETE /admin/categories/{cat_id}",
        "   3.7  GET   /admin/admins",
        "   3.8  POST  /admin/admins",
        "   3.9  DELETE /admin/admins/{admin_id}",
    ]
    for t in toc:
        pdf.cell(0, 5.5, t, new_x="LMARGIN", new_y="NEXT")

    # ===================================================================
    #  SECTION 1: AUTH
    # ===================================================================
    pdf.add_page()
    pdf.section_title("1. Authentication Endpoints")

    # -- 1.1 Register --
    pdf.check_break()
    pdf.endpoint_header("POST", "/auth/register", "Register a new user account.")
    pdf.label("Authentication: None")
    pdf.label("Request Body (application/json):")
    pdf.param_row("email", "string", True, "Valid email address")
    pdf.param_row("password", "string", True, "Min 8 characters")
    pdf.param_row("full_name", "string", True, "User display name")
    pdf.label("Response Body (201 Created):")
    pdf.code_block('{\n  "id": 1,\n  "email": "user@example.com",\n  "full_name": "John Doe",\n  "role": "user"\n}')
    pdf.label("Error Responses:")
    pdf.status_line(400, "Email already registered")
    pdf.status_line(422, "Validation error (missing/invalid fields)")
    pdf.spacer()

    # -- 1.2 Login --
    pdf.check_break()
    pdf.endpoint_header("POST", "/auth/login", "Authenticate and receive a JWT access token.")
    pdf.label("Authentication: None")
    pdf.label("Request Body (application/x-www-form-urlencoded):")
    pdf.param_row("username", "string", True, "User email address")
    pdf.param_row("password", "string", True, "Account password")
    pdf.label("Response Body (200 OK):")
    pdf.code_block('{\n  "access_token": "eyJhbG...",\n  "token_type": "bearer"\n}')
    pdf.label("Error Responses:")
    pdf.status_line(401, "Wrong email or password")
    pdf.status_line(403, "Account blocked")
    pdf.spacer()

    # -- 1.3 Me --
    pdf.check_break()
    pdf.endpoint_header("GET", "/auth/me", "Get the currently authenticated user profile.")
    pdf.label("Authentication: Bearer Token (required)")
    pdf.label("Response Body (200 OK):")
    pdf.code_block('{\n  "id": 1,\n  "email": "user@example.com",\n  "full_name": "John Doe",\n  "role": "user"\n}')
    pdf.label("Error Responses:")
    pdf.status_line(401, "Not authenticated / invalid token")
    pdf.spacer()

    # -- 1.4 Change Password --
    pdf.check_break()
    pdf.endpoint_header("POST", "/auth/change-password",
                        "Change the authenticated user's password. Requires the correct current password.")
    pdf.label("Authentication: Bearer Token (required)")
    pdf.label("Request Body (application/json):")
    pdf.param_row("current_password", "string", True, "Current account password")
    pdf.param_row("new_password", "string", True, "New password (min 8 chars)")
    pdf.param_row("confirm_password", "string", True, "Must match new_password")
    pdf.label("Response: 204 No Content (on success)")
    pdf.label("Error Responses:")
    pdf.status_line(400, "Current password is incorrect")
    pdf.status_line(400, "New password and confirm password do not match")
    pdf.status_line(400, "New password must differ from current password")
    pdf.status_line(401, "Not authenticated")
    pdf.spacer()

    # -- 1.5 Forgot Password --
    pdf.check_break()
    pdf.endpoint_header("POST", "/auth/forgot-password",
                        "Request a password reset link. Always returns 200 to prevent user enumeration.")
    pdf.label("Authentication: None")
    pdf.label("Request Body (application/json):")
    pdf.param_row("email", "string", True, "Registered email address")
    pdf.label("Response Body (200 OK):")
    pdf.code_block('{\n  "message": "If that email is registered, a reset link has been sent."\n}')
    pdf.label("Notes:")
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(0)
    pdf.multi_cell(0, 5, "- An email with a reset link is sent if the email exists and account is active.\n"
                         "- Previous unused reset tokens for the same user are invalidated.\n"
                         "- Token expires after the configured RESET_TOKEN_MINUTES (default 30 mins).")
    pdf.spacer()

    # -- 1.6 Reset Password --
    pdf.check_break()
    pdf.endpoint_header("POST", "/auth/reset-password",
                        "Reset password using the token received by email.")
    pdf.label("Authentication: None")
    pdf.label("Request Body (application/json):")
    pdf.param_row("token", "string", True, "Reset token from email link")
    pdf.param_row("new_password", "string", True, "New password (min 8 chars)")
    pdf.label("Response: 204 No Content (on success)")
    pdf.label("Error Responses:")
    pdf.status_line(400, "Invalid or expired reset token")
    pdf.status_line(400, "This reset link has already been used")
    pdf.status_line(400, "Reset link has expired. Please request a new one.")
    pdf.status_line(400, "Account not found or inactive")
    pdf.spacer()

    # -- 1.7 Delete Own Account --
    pdf.check_break()
    pdf.endpoint_header("DELETE", "/auth/me",
                        "Permanently delete the authenticated user's own account.")
    pdf.label("Authentication: Bearer Token (required)")
    pdf.label("Response: 204 No Content (on success)")
    pdf.label("Error Responses:")
    pdf.status_line(401, "Not authenticated / invalid token")
    pdf.status_line(400, "Cannot delete the only admin account while songs are assigned to it")
    pdf.spacer()

    # ===================================================================
    #  SECTION 2: SONGS
    # ===================================================================
    pdf.add_page()
    pdf.section_title("2. Song Endpoints")

    # -- 2.1 List Songs --
    pdf.check_break()
    pdf.endpoint_header("GET", "/songs", "List songs with search, category filter, and pagination.")
    pdf.label("Authentication: Bearer Token (required)")
    pdf.label("Query Parameters:")
    pdf.param_row("q", "string", False, "Search by title or artist (case-insensitive)")
    pdf.param_row("category", "string", False, "Filter by category slug (e.g. lofi, rap)")
    pdf.param_row("page", "int", False, "Page number (default 1, min 1)")
    pdf.param_row("limit", "int", False, "Items per page (default 20, min 1, max 100)")
    pdf.label("Response Body (200 OK):")
    pdf.code_block(
        '{\n'
        '  "total": 25,\n'
        '  "items": [\n'
        '    {\n'
        '      "id": 10,\n'
        '      "title": "Delhi ka raja",\n'
        '      "artist": "AI Generated",\n'
        '      "duration_sec": 166,\n'
        '      "ai_model_used": "Suno v4",\n'
        '      "play_count": 5,\n'
        '      "created_at": "2026-11-18T10:30:00",\n'
        '      "categories": [{"id": 1, "name": "Rap", "slug": "rap"}],\n'
        '      "youtube_url": "https://youtube.com/watch?v=..."\n'
        '    }\n'
        '  ]\n'
        '}'
    )
    pdf.label("Notes:")
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(0)
    pdf.multi_cell(0, 5, "- Results are ordered by created_at descending (most recent first).\n"
                         "- Only active songs (is_active=True) are returned.")
    pdf.spacer()

    # -- 2.2 List Categories --
    pdf.check_break()
    pdf.endpoint_header("GET", "/songs/categories", "List all song categories.")
    pdf.label("Authentication: Bearer Token (required)")
    pdf.label("Response Body (200 OK):")
    pdf.code_block(
        '[\n'
        '  {"id": 1, "name": "Rap", "slug": "rap"},\n'
        '  {"id": 2, "name": "Lofi", "slug": "lofi"}\n'
        ']'
    )
    pdf.spacer()

    # -- 2.3 Song Detail --
    pdf.check_break()
    pdf.endpoint_header("GET", "/songs/{song_id}", "Get details for a single song.")
    pdf.label("Authentication: Bearer Token (required)")
    pdf.label("Path Parameters:")
    pdf.param_row("song_id", "int", True, "ID of the song")
    pdf.label("Response Body (200 OK): Same schema as items in /songs")
    pdf.label("Error Responses:")
    pdf.status_line(404, "Song not found")
    pdf.spacer()

    # -- 2.4 Stream --
    pdf.check_break()
    pdf.endpoint_header("GET", "/songs/{song_id}/stream",
                        "Stream the audio file. Increments play_count by 1.")
    pdf.label("Authentication: Bearer Token (required)")
    pdf.label("Path Parameters:")
    pdf.param_row("song_id", "int", True, "ID of the song")
    pdf.label("Response: Audio file (audio/mpeg, audio/mp4, etc.)")
    pdf.label("Error Responses:")
    pdf.status_line(404, "Song not found")
    pdf.spacer()

    # -- 2.5 Share --
    pdf.check_break()
    pdf.endpoint_header("GET", "/songs/{song_id}/share",
                        "Get a shareable link with YouTube URL for a song.")
    pdf.label("Authentication: Bearer Token (required)")
    pdf.label("Path Parameters:")
    pdf.param_row("song_id", "int", True, "ID of the song")
    pdf.label("Response Body (200 OK):")
    pdf.code_block(
        '{\n'
        '  "song_id": 1,\n'
        '  "title": "Delhi ka raja",\n'
        '  "youtube_url": "https://youtube.com/watch?v=abc",\n'
        '  "share_text": "Delhi ka raja\\nYouTube par suno: ..."\n'
        '}'
    )
    pdf.label("Error Responses:")
    pdf.status_line(404, "Song not found")
    pdf.status_line(404, "YouTube link not set for this song")
    pdf.spacer()

    # -- 2.6 Like --
    pdf.check_break()
    pdf.endpoint_header("POST", "/songs/{song_id}/like", "Like a song. Idempotent (no error if already liked).")
    pdf.label("Authentication: Bearer Token (required)")
    pdf.label("Path Parameters:")
    pdf.param_row("song_id", "int", True, "ID of the song")
    pdf.label("Response: 204 No Content")
    pdf.label("Error Responses:")
    pdf.status_line(404, "Song not found")
    pdf.spacer()

    # -- 2.7 Unlike --
    pdf.check_break()
    pdf.endpoint_header("DELETE", "/songs/{song_id}/like", "Remove a like from a song.")
    pdf.label("Authentication: Bearer Token (required)")
    pdf.label("Path Parameters:")
    pdf.param_row("song_id", "int", True, "ID of the song")
    pdf.label("Response: 204 No Content")
    pdf.spacer()

    # ===================================================================
    #  SECTION 3: ADMIN
    # ===================================================================
    pdf.add_page()
    pdf.section_title("3. Admin Endpoints")
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(0)
    pdf.multi_cell(0, 5, "All admin endpoints require a Bearer token from a user with the 'admin' role. "
                         "Regular users will receive a 403 Forbidden response.")
    pdf.ln(4)

    # -- 3.1 Add Song --
    pdf.check_break(70)
    pdf.endpoint_header("POST", "/admin/songs", "Upload a new song with an audio file.")
    pdf.label("Authentication: Bearer Token (admin role required)")
    pdf.label("Request Body (multipart/form-data):")
    pdf.param_row("title", "string", True, "Song title")
    pdf.param_row("artist", "string", False, 'Artist name (default: "AI Generated")')
    pdf.param_row("category_ids", "string", False, "Comma-separated category IDs, e.g. 1,3")
    pdf.param_row("ai_model_used", "string", False, "Name of the AI model used")
    pdf.param_row("youtube_url", "string", False, "YouTube video URL (validated)")
    pdf.param_row("file", "file", True, "Audio file (.mp3, .mp4, .m4a)")
    pdf.label("Response Body (201 Created): SongOut schema")
    pdf.label("Error Responses:")
    pdf.status_line(400, "Invalid category_ids format")
    pdf.status_line(400, "Invalid category ID")
    pdf.status_line(400, "Invalid YouTube URL")
    pdf.status_line(400, "Invalid audio file")
    pdf.status_line(403, "Not an admin")
    pdf.spacer()

    # -- 3.2 Update Song --
    pdf.check_break(60)
    pdf.endpoint_header("PUT", "/admin/songs/{song_id}", "Update song metadata (not the audio file).")
    pdf.label("Authentication: Bearer Token (admin role required)")
    pdf.label("Path Parameters:")
    pdf.param_row("song_id", "int", True, "ID of the song to update")
    pdf.label("Request Body (application/json) - all fields optional:")
    pdf.param_row("title", "string", False, "New title")
    pdf.param_row("artist", "string", False, "New artist name")
    pdf.param_row("is_active", "boolean", False, "Activate or deactivate the song")
    pdf.param_row("category_ids", "list[int]", False, "New list of category IDs")
    pdf.param_row("youtube_url", "string", False, 'YouTube URL (empty string "" removes it)')
    pdf.label("Response Body (200 OK): Updated SongOut schema")
    pdf.label("Error Responses:")
    pdf.status_line(400, "Invalid category ID")
    pdf.status_line(400, "Invalid YouTube URL")
    pdf.status_line(403, "Not an admin")
    pdf.status_line(404, "Song not found")
    pdf.spacer()

    # -- 3.3 Delete Song --
    pdf.check_break()
    pdf.endpoint_header("DELETE", "/admin/songs/{song_id}", "Delete a song and its audio file from disk.")
    pdf.label("Authentication: Bearer Token (admin role required)")
    pdf.label("Path Parameters:")
    pdf.param_row("song_id", "int", True, "ID of the song to delete")
    pdf.label("Response: 204 No Content")
    pdf.label("Error Responses:")
    pdf.status_line(403, "Not an admin")
    pdf.status_line(404, "Song not found")
    pdf.spacer()

    # -- 3.4 Create Category --
    pdf.check_break()
    pdf.endpoint_header("POST", "/admin/categories", "Create a new song category.")
    pdf.label("Authentication: Bearer Token (admin role required)")
    pdf.label("Request Body (application/json):")
    pdf.param_row("name", "string", True, "Category name (2-80 chars)")
    pdf.label("Response Body (201 Created):")
    pdf.code_block('{\n  "id": 5,\n  "name": "Bollywood",\n  "slug": "bollywood"\n}')
    pdf.label("Error Responses:")
    pdf.status_line(400, "Category already exists")
    pdf.status_line(403, "Not an admin")
    pdf.spacer()

    # -- 3.5 Update Category --
    pdf.check_break()
    pdf.endpoint_header("PUT", "/admin/categories/{cat_id}", "Rename a category.")
    pdf.label("Authentication: Bearer Token (admin role required)")
    pdf.label("Path Parameters:")
    pdf.param_row("cat_id", "int", True, "Category ID")
    pdf.label("Request Body (application/json):")
    pdf.param_row("name", "string", True, "New category name (2-80 chars)")
    pdf.label("Response Body (200 OK): Updated CategoryOut schema")
    pdf.label("Error Responses:")
    pdf.status_line(403, "Not an admin")
    pdf.status_line(404, "Category not found")
    pdf.spacer()

    # -- 3.6 Delete Category --
    pdf.check_break()
    pdf.endpoint_header("DELETE", "/admin/categories/{cat_id}", "Delete a category.")
    pdf.label("Authentication: Bearer Token (admin role required)")
    pdf.label("Path Parameters:")
    pdf.param_row("cat_id", "int", True, "Category ID")
    pdf.label("Response: 204 No Content")
    pdf.label("Error Responses:")
    pdf.status_line(403, "Not an admin")
    pdf.status_line(404, "Category not found")
    pdf.spacer()

    # -- 3.7 List Admins --
    pdf.check_break()
    pdf.endpoint_header("GET", "/admin/admins", "List all administrator accounts.")
    pdf.label("Authentication: Bearer Token (admin role required)")
    pdf.label("Response Body (200 OK): Array of UserOut objects")
    pdf.code_block(
        '[\n'
        '  {\n'
        '    "id": 1,\n'
        '    "email": "admin@example.com",\n'
        '    "full_name": "Main Admin",\n'
        '    "role": "admin",\n'
        '    "is_active": true,\n'
        '    "created_at": "2026-11-18T10:00:00"\n'
        '  }\n'
        ']'
    )
    pdf.label("Error Responses:")
    pdf.status_line(401, "Not authenticated")
    pdf.status_line(403, "Not an admin")
    pdf.spacer()

    # -- 3.8 Add Admin --
    pdf.check_break()
    pdf.endpoint_header("POST", "/admin/admins", "Create a new administrator account.")
    pdf.label("Authentication: Bearer Token (admin role required)")
    pdf.label("Request Body (application/json):")
    pdf.param_row("full_name", "string", True, "Admin display name (1-120 chars)")
    pdf.param_row("email", "string", True, "Unique email address")
    pdf.param_row("password", "string", True, "Password (min 8 chars)")
    pdf.label("Response Body (201 Created): UserOut schema")
    pdf.label("Error Responses:")
    pdf.status_line(400, "Email already registered")
    pdf.status_line(401, "Not authenticated")
    pdf.status_line(403, "Not an admin")
    pdf.status_line(422, "Validation error")
    pdf.spacer()

    # -- 3.9 Delete Admin --
    pdf.check_break()
    pdf.endpoint_header("DELETE", "/admin/admins/{admin_id}",
                        "Delete an administrator account. Self-deletion is strictly blocked.")
    pdf.label("Authentication: Bearer Token (admin role required)")
    pdf.label("Path Parameters:")
    pdf.param_row("admin_id", "int", True, "ID of admin to delete")
    pdf.label("Response: 204 No Content")
    pdf.label("Error Responses:")
    pdf.status_line(400, "You cannot delete your own admin account")
    pdf.status_line(401, "Not authenticated")
    pdf.status_line(403, "Not an admin")
    pdf.status_line(404, "Admin not found")
    pdf.spacer()

    # ===================================================================
    #  SECTION 4: SCHEMAS REFERENCE
    # ===================================================================
    pdf.add_page()
    pdf.section_title("4. Data Schemas Reference")

    schemas = [
        ("UserOut", [
            ("id", "integer", "User ID"),
            ("email", "string", "Email address"),
            ("full_name", "string", "Display name"),
            ("role", "string", '"user" or "admin"'),
            ("is_active", "boolean", "Account status"),
            ("created_at", "datetime", "Account creation timestamp"),
        ]),
        ("AdminCreateIn", [
            ("full_name", "string", "Admin display name"),
            ("email", "string", "Valid email address"),
            ("password", "string", "Min 8 characters"),
        ]),
        ("TokenOut", [
            ("access_token", "string", "JWT access token"),
            ("token_type", "string", 'Always "bearer"'),
        ]),
        ("SongOut", [
            ("id", "integer", "Song ID"),
            ("title", "string", "Song title"),
            ("artist", "string", "Artist name"),
            ("duration_sec", "integer|null", "Duration in seconds"),
            ("ai_model_used", "string|null", "AI model used to generate"),
            ("play_count", "integer", "Total stream count"),
            ("created_at", "datetime", "ISO 8601 timestamp"),
            ("categories", "CategoryOut[]", "List of categories"),
            ("youtube_url", "string|null", "YouTube link (if set)"),
        ]),
        ("SongList", [
            ("total", "integer", "Total matching songs"),
            ("items", "SongOut[]", "Current page of songs"),
        ]),
        ("CategoryOut", [
            ("id", "integer", "Category ID"),
            ("name", "string", "Display name"),
            ("slug", "string", "URL-safe slug"),
        ]),
        ("ShareOut", [
            ("song_id", "integer", "Song ID"),
            ("title", "string", "Song title"),
            ("youtube_url", "string", "YouTube link"),
            ("share_text", "string", "Pre-formatted share message"),
        ]),
    ]

    for name, fields in schemas:
        pdf.check_break(30)
        pdf.set_font("Helvetica", "B", 11)
        pdf.set_text_color(50, 50, 180)
        pdf.cell(0, 7, name, new_x="LMARGIN", new_y="NEXT")
        # table header
        pdf.set_font("Helvetica", "B", 9)
        pdf.set_fill_color(230, 230, 250)
        pdf.set_text_color(0)
        pdf.cell(45, 6, "Field", border=1, fill=True)
        pdf.cell(40, 6, "Type", border=1, fill=True)
        pdf.cell(0, 6, "Description", border=1, fill=True, new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 9)
        for fname, ftype, fdesc in fields:
            pdf.cell(45, 5.5, fname, border=1)
            pdf.cell(40, 5.5, ftype, border=1)
            pdf.cell(0, 5.5, fdesc, border=1, new_x="LMARGIN", new_y="NEXT")
        pdf.ln(5)

    # ===================================================================
    #  SECTION 5: AUTHENTICATION NOTES
    # ===================================================================
    pdf.add_page()
    pdf.section_title("5. Authentication & Authorization")
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(0)
    notes = [
        "Authentication is handled via JWT Bearer tokens.",
        "",
        "How to authenticate:",
        "1. Call POST /auth/login with your email and password.",
        "2. Copy the access_token from the response.",
        "3. Include it in all subsequent requests as:",
        '   Authorization: Bearer <access_token>',
        "",
        "Roles:",
        "- user   : Can browse songs, stream, like/unlike, change password.",
        "- admin  : All user permissions + manage songs and categories.",
        "",
        "Token Expiry:",
        "- Tokens expire after the configured ACCESS_TOKEN_EXPIRE_MINUTES (default 60).",
        "- Once expired, the user must log in again.",
        "",
        "Password Reset Flow:",
        "1. Client calls POST /auth/forgot-password with the user's email.",
        "2. Server sends a reset link to the email (if registered).",
        "3. User clicks the link or extracts the token.",
        "4. Client calls POST /auth/reset-password with token and new_password.",
    ]
    for line in notes:
        pdf.cell(0, 5.5, line, new_x="LMARGIN", new_y="NEXT")

    pdf.ln(10)
    pdf.section_title("6. Error Response Format")
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(0)
    pdf.multi_cell(0, 5, "All error responses follow the standard FastAPI format:")
    pdf.code_block('{\n  "detail": "Error message string"\n}')
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(0, 5, "Validation errors (422) include field-level details:")
    pdf.code_block(
        '{\n'
        '  "detail": [\n'
        '    {\n'
        '      "loc": ["body", "email"],\n'
        '      "msg": "field required",\n'
        '      "type": "value_error.missing"\n'
        '    }\n'
        '  ]\n'
        '}'
    )

    # Save
    pdf.output(output_path)
    print(f"PDF saved to: {output_path}")


if __name__ == "__main__":
    build_pdf("/home/admin1/Ai_music_app/AI_Music_API_Documentation.pdf")
