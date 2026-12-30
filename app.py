from __future__ import annotations

from collections import Counter

import streamlit as st

from authentication.auth import authenticate, is_admin_user, register
from database.admin import account_report, admin_summary, recent_sign_ins
from database.db import init_db
from file_management.service import (
    download_file,
    list_files,
    revoke_share,
    share_file,
    upload_file,
)
from logs.activity import recent_activity


st.set_page_config(
    page_title="CipherShare · Secure workspace",
    page_icon=":material/lock:",
    layout="wide",
)
init_db()


def navigate_to(page: str) -> None:
    st.session_state.navigation = page


def show_authentication() -> None:
    """Render the sign-in and account creation screen."""
    left, right = st.columns([1.15, 0.85], gap="large", vertical_alignment="center")
    with left:
        st.title("CipherShare", icon=":material/lock:")
        st.subheader("Your files, protected at rest.")
        st.write(
            "Classify sensitive documents, encrypt them with AES-GCM, and share "
            "access with the people you choose."
        )
        st.caption("Local educational prototype · encrypted files stay on this machine")
        with st.container(border=True):
            st.markdown(":material/encrypted: **AES-GCM encryption**")
            st.caption("Each file is encrypted before it is written to local storage.")
            st.markdown(":material/admin_panel_settings: **Access controls**")
            st.caption("Only the owner and explicitly authorized users can download files.")

    with right:
        sign_in, create_account = st.tabs(["Sign in", "Create account"])
        with sign_in:
            with st.form("login", border=True):
                username = st.text_input("Username", autocomplete="username")
                password = st.text_input(
                    "Password", type="password", autocomplete="current-password"
                )
                submitted = st.form_submit_button(
                    "Sign in", type="primary", icon=":material/login:", width="stretch"
                )
            if submitted:
                user = authenticate(username, password)
                if user:
                    st.session_state.user = user
                    st.rerun()
                st.error("Username or password is incorrect.")

        with create_account:
            with st.form("signup", border=True):
                username = st.text_input("Choose a username", autocomplete="username")
                password = st.text_input(
                    "Create a password (12+ characters)",
                    type="password",
                    autocomplete="new-password",
                )
                submitted = st.form_submit_button(
                    "Create account",
                    type="primary",
                    icon=":material/person_add:",
                    width="stretch",
                )
            if submitted:
                ok, message = register(username, password)
                (st.success if ok else st.error)(message)


def file_card(file_record: dict) -> None:
    """Render a file card and its permission-aware download action."""
    with st.container(border=True):
        top, level = st.columns([4, 1], vertical_alignment="center")
        top.markdown(f"**:material/description: {file_record['filename']}**")
        level.badge(file_record["category"], color={"Public": "green", "Internal": "blue", "Confidential": "orange"}.get(file_record["category"], "gray"))
        st.caption(
            f"Access: {file_record['permission']} · Added {file_record['created_at']}"
        )
        ready_key = f"download_ready_{file_record['id']}"
        if st.button(
            "Decrypt and prepare download",
            key=f"prepare_{file_record['id']}",
            icon=":material/download:",
        ):
            try:
                st.session_state[ready_key] = download_file(
                    st.session_state.user["id"], file_record["id"]
                )
                st.session_state[f"download_name_{file_record['id']}"] = file_record[
                    "filename"
                ]
            except (PermissionError, ValueError, OSError) as exc:
                st.error(str(exc))
        if ready_key in st.session_state:
            st.download_button(
                "Save decrypted file",
                data=st.session_state[ready_key],
                file_name=st.session_state[f"download_name_{file_record['id']}"]
                ,
                key=f"download_{file_record['id']}",
                icon=":material/download:",
                width="stretch",
            )
            st.caption("The downloaded copy is decrypted. Storage remains encrypted.")


def show_dashboard(user: dict) -> None:
    files = list_files(user["id"])
    owned = [item for item in files if item["owner_id"] == user["id"]]
    shared = [item for item in files if item["owner_id"] != user["id"]]
    events = recent_activity(user["id"])

    st.title(f"Welcome back, {user['username']}", icon=":material/dashboard:")
    st.caption("Your secure workspace at a glance.")
    metrics = st.columns(4)
    metrics[0].metric("All accessible files", len(files), border=True)
    metrics[1].metric("Owned by you", len(owned), border=True)
    metrics[2].metric("Shared with you", len(shared), border=True)
    metrics[3].metric("Recent events", len(events), border=True)

    st.subheader("Quick actions")
    action_cols = st.columns(3)
    with action_cols[0].card("Encrypt a document", icon=":material/upload_file:"):
        st.write("Upload a document and review its suggested sensitivity level.")
        st.button(
            "Open upload",
            key="home_upload",
            type="primary",
            on_click=navigate_to,
            args=("Upload",),
        )
    with action_cols[1].card("Browse your files", icon=":material/folder_open:"):
        st.write("Find a file, decrypt it, and download a copy when you need it.")
        st.button("Open files", key="home_files", on_click=navigate_to, args=("My files",))
    with action_cols[2].card("Manage sharing", icon=":material/share:"):
        st.write("Grant or revoke another registered user's access to your files.")
        st.button("Open sharing", key="home_sharing", on_click=navigate_to, args=("Sharing",))

    st.subheader("Your encrypted library")
    if not files:
        with st.container(border=True):
            st.write("Your library is empty.")
            st.caption("Upload a document to start building your secure workspace.")
    else:
        counts = Counter(item["category"] for item in files)
        st.bar_chart(
            counts,
            height=230,
            alt="File counts by sensitivity level",
        )
        st.subheader("Latest files")
        for file_record in files[:3]:
            file_card(file_record)


def show_upload(user: dict) -> None:
    st.title("Encrypt a document", icon=":material/upload_file:")
    st.write("Choose a document. CipherShare will classify it, then encrypt it before storage.")
    with st.container(border=True):
        with st.form("upload_form"):
            item = st.file_uploader(
                "Choose a PDF, TXT, or DOCX file",
                type=["pdf", "txt", "docx"],
                help="Files can be up to 20 MB.",
            )
            minimum = st.select_slider(
                "Minimum sensitivity",
                options=["Public", "Internal", "Confidential"],
                value="Public",
                help="This sets a floor. The classifier can raise the sensitivity, never lower it.",
            )
            submitted = st.form_submit_button(
                "Classify and encrypt",
                type="primary",
                icon=":material/lock:",
                width="stretch",
            )
    if submitted:
        if not item:
            st.warning("Choose a document first.")
            return
        try:
            with st.status("Securing your document", expanded=True) as status:
                st.write("Reading document text for the sensitivity suggestion…")
                result = upload_file(user["id"], item.name, item.getvalue(), minimum)
                st.write("Encrypting the file with AES-GCM and saving the encrypted copy…")
                status.update(label="Document encrypted and saved", state="complete", expanded=False)
            st.success(
                f"Saved **{item.name}** as **{result['category']}**. "
                f"Classifier suggestion: {result['suggested']} ({result['confidence']:.0%} confidence).",
                icon=":material/verified_user:",
            )
            st.info("Classification is a recommendation. Review the sensitivity before sharing.")
        except (ValueError, OSError, RuntimeError) as exc:
            st.error(str(exc), icon=":material/error:")


def show_files(user: dict) -> None:
    st.title("My files", icon=":material/folder_open:")
    st.caption("Your files and items shared with you. Downloads are decrypted when you request them.")
    files = list_files(user["id"])
    search_col, sensitivity_col, ownership_col = st.columns([2, 1, 1], vertical_alignment="bottom")
    search = search_col.text_input("Search files", placeholder="Search by filename", icon=":material/search:")
    sensitivity = sensitivity_col.selectbox("Sensitivity", ["All", "Public", "Internal", "Confidential"])
    ownership = ownership_col.selectbox("Access", ["All", "Owned by me", "Shared with me"])
    visible = files
    if search:
        visible = [record for record in visible if search.casefold() in record["filename"].casefold()]
    if sensitivity != "All":
        visible = [record for record in visible if record["category"] == sensitivity]
    if ownership == "Owned by me":
        visible = [record for record in visible if record["owner_id"] == user["id"]]
    elif ownership == "Shared with me":
        visible = [record for record in visible if record["owner_id"] != user["id"]]
    st.caption(f"Showing {len(visible)} of {len(files)} files")
    if not visible:
        st.info("No files match those filters. Try another search or upload a document.")
    for record in visible:
        file_card(record)


def show_sharing(user: dict) -> None:
    st.title("Sharing and access", icon=":material/share:")
    st.write("Share an encrypted file with another registered CipherShare user.")
    owned = list_files(user["id"], owned_only=True)
    if not owned:
        st.info("Upload a file before sharing it.", icon=":material/info:")
        return

    with st.container(border=True):
        with st.form("share_form"):
            selected = st.selectbox("Choose a file", owned, format_func=lambda f: f["filename"])
            recipient = st.text_input("Recipient username", placeholder="Enter their CipherShare username")
            permission = st.selectbox(
                "Access level",
                ["viewer", "owner"],
                format_func=lambda value: "Can view and download" if value == "viewer" else "Owner-level access",
                help="Owner-level access does not transfer ownership. Only the original owner can manage shares.",
            )
            submitted = st.form_submit_button(
                "Share file", type="primary", icon=":material/person_add:"
            )
    if submitted:
        ok, message = share_file(user["id"], selected["id"], recipient, permission)
        (st.success if ok else st.error)(message)

    st.subheader("Current access")
    active_shares = [(record, share) for record in owned for share in record.get("shares", [])]
    if not active_shares:
        st.caption("No files have been shared yet.")
        return
    for record, share in active_shares:
        with st.container(border=True):
            file_col, user_col, permission_col, action_col = st.columns([2, 1.3, 1.2, 1], vertical_alignment="center")
            file_col.write(f"**{record['filename']}**")
            user_col.write(share["username"])
            permission_col.badge(share["permission"], color="blue")
            if action_col.button("Revoke", key=f"revoke_{record['id']}_{share['id']}", icon=":material/link_off:"):
                revoke_share(user["id"], record["id"], share["id"])
                st.rerun()


def show_activity(user: dict) -> None:
    st.title("Activity", icon=":material/history:")
    st.caption("A record of file and sharing actions performed by your account.")
    rows = recent_activity(user["id"])
    if not rows:
        st.info("Actions you perform will appear here.")
        return
    action_options = ["All"] + sorted({row["action"] for row in rows})
    action = st.selectbox("Filter by action", action_options)
    filtered = rows if action == "All" else [row for row in rows if row["action"] == action]
    st.dataframe(
        filtered,
        width="stretch",
        hide_index=True,
        alt="Recent account activity with action, status, details, and time",
        column_config={
            "action": st.column_config.TextColumn("Action"),
            "status": st.column_config.TextColumn("Status"),
            "details": st.column_config.TextColumn("Details"),
            "created_at": st.column_config.TextColumn("Time"),
        },
    )


def show_admin(user: dict) -> None:
    """Show account and sign-in totals to the configured admin account."""
    if not is_admin_user(user["username"]):
        st.error("This page is available to the configured admin account only.")
        return

    summary = admin_summary()
    st.title("User activity", icon=":material/admin_panel_settings:")
    st.caption(
        "Account registrations and successful sign-ins. Passwords and IP addresses are not shown."
    )
    with st.container(horizontal=True):
        st.metric("Registered accounts", summary["account_count"], border=True)
        st.metric("Successful sign-ins", summary["sign_in_count"], border=True)
        st.metric("Accounts active in 7 days", summary["active_accounts_7d"], border=True)

    st.subheader("Accounts")
    accounts = account_report()
    if accounts:
        st.dataframe(
            accounts,
            hide_index=True,
            alt="Registered CipherShare accounts with signup dates and sign-in counts",
            column_config={
                "username": st.column_config.TextColumn("Username"),
                "signed_up_at": st.column_config.TextColumn("Signed up"),
                "sign_in_count": st.column_config.NumberColumn("Successful sign-ins"),
                "last_sign_in": st.column_config.TextColumn("Last sign-in"),
            },
        )
    else:
        st.info("No accounts have registered yet.")

    st.subheader("Recent sign-ins")
    sign_ins = recent_sign_ins()
    if sign_ins:
        st.dataframe(
            sign_ins,
            hide_index=True,
            alt="Most recent successful CipherShare sign-ins",
            column_config={
                "username": st.column_config.TextColumn("Username"),
                "signed_in_at": st.column_config.TextColumn("Signed in at"),
            },
        )
    else:
        st.info("No successful sign-ins have been recorded yet.")


if "user" not in st.session_state:
    st.session_state.user = None

if not st.session_state.user:
    show_authentication()
    st.stop()

user = st.session_state.user
pages = {
    "Dashboard": ":material/dashboard:",
    "Upload": ":material/upload_file:",
    "My files": ":material/folder_open:",
    "Sharing": ":material/share:",
    "Activity": ":material/history:",
}
if is_admin_user(user["username"]):
    pages["Admin"] = ":material/admin_panel_settings:"
if st.session_state.get("navigation") not in pages:
    st.session_state.navigation = "Dashboard"
with st.sidebar:
    st.title("CipherShare", icon=":material/lock:")
    st.caption("Encrypted file workspace")
    st.write(f"Signed in as **{user['username']}**")
    st.session_state.setdefault("navigation", "Dashboard")
    page = st.radio(
        "Workspace",
        list(pages),
        key="navigation",
        format_func=lambda label: f"{pages[label]} {label}",
        label_visibility="collapsed",
    )
    st.divider()
    st.badge("AES-GCM protected", icon=":material/encrypted:", color="green")
    st.caption("Local prototype · files remain on this machine")
    if st.button("Sign out", icon=":material/logout:", width="stretch"):
        st.session_state.user = None
        st.rerun()

page_views = {
    "Dashboard": show_dashboard,
    "Upload": show_upload,
    "My files": show_files,
    "Sharing": show_sharing,
    "Activity": show_activity,
}
if "Admin" in pages:
    page_views["Admin"] = show_admin
page_views[page](user)
