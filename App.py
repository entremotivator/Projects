# app.py
import streamlit as st
from pathlib import Path
import pandas as pd
import json
import datetime

st.set_page_config(page_title="Daily Checklist / Habit Tracker", layout="wide")

# --- Storage ---
DATA_DIR = Path("checklist_data")
TASKS_DIR = DATA_DIR / "tasks"
LOGS_DIR = DATA_DIR / "logs"
TASKS_DIR.mkdir(parents=True, exist_ok=True)
LOGS_DIR.mkdir(parents=True, exist_ok=True)

# --- 12 Businesses (rename as you like) ---
BUSINESSES = [
    "Agency A", "Agency B", "Brand C", "Brand D", "Ecom Store 1", "Ecom Store 2",
    "Coaching X", "Consulting Y", "Local Biz 1", "Local Biz 2", "Media Project", "Side Venture"
]

# --- Default template (applies to all businesses initially) ---
DEFAULT_TEMPLATE = {
    "Communications": [
        "Check DMs (IG/FB/LinkedIn/TikTok)",
        "Respond to DMs",
        "Check Telegram",
        "Check WhatsApp",
        "Return missed calls / voicemails",
        "Reply to texts",
        "Review & reply to emails",
        "Load/process/organize forms"
    ],
    "Social Media & Marketing": [
        "Post on Instagram",
        "Post on Facebook Page",
        "Engage in Facebook Group (Q&A)",
        "Share on LinkedIn / engage with 3 people",
        "Post on TikTok",
        "YouTube (upload or reply to comments)",
        "Write/update blog",
        "Reddit engagement (1–2 helpful replies)",
        "Track engagement & note top posts"
    ],
    "Email & Lead Nurturing": [
        "Send newsletter / campaign",
        "Segment list (new/active/inactive)",
        "Follow up with warm leads by email",
        "Review open & click rates"
    ],
    "Business Development": [
        "Review yesterday’s metrics",
        "Set today’s Top 3 priorities",
        "Update CRM / sales tracker",
        "Research new prospects / leads",
        "Reach out to 5–10 new leads",
        "Follow up with 3–5 old leads",
        "Send proposals / quotes",
        "Book calls/meetings",
        "Update pipeline stages"
    ],
    "Sales & Revenue": [
        "Check sales dashboard",
        "Send/collect invoices",
        "Upsell/cross-sell outreach",
        "Request reviews/testimonials",
        "Confirm payments/orders",
        "Track daily revenue vs goal"
    ],
    "Networking & Partnerships": [
        "Add 3 new LinkedIn connections",
        "Check affiliate messages",
        "Review/negotiate affiliate deals",
        "Identify 1 collaboration opportunity",
        "Join an industry discussion/thread"
    ],
    "Ads & Promotion": [
        "Review running ads (FB/IG/Google/TikTok)",
        "Test new creative/copy",
        "Pause underperformers",
        "Scale winners",
        "Check ROAS / CPA / conversions"
    ],
    "Operations & Organization": [
        "Review calendar & confirm meetings",
        "Prep decks/scripts/materials",
        "Organize files/docs",
        "Update task/project tool",
        "Set tomorrow’s priorities"
    ],
    "Personal & Growth": [
        "20–30 min learning",
        "Journal insights",
        "Weekly: review long-term goals"
    ]
}

# ---------- Helpers ----------
def tasks_path(business: str) -> Path:
    return TASKS_DIR / f"{business}.json"

def log_path(business: str) -> Path:
    return LOGS_DIR / f"{business}.csv"

def load_tasks(business: str) -> dict:
    p = tasks_path(business)
    if p.exists():
        return json.loads(p.read_text())
    # first-time setup: write default template
    p.write_text(json.dumps(DEFAULT_TEMPLATE, indent=2))
    return json.loads(p.read_text())

def save_tasks(business: str, tasks: dict) -> None:
    tasks_path(business).write_text(json.dumps(tasks, indent=2))

def load_log(business: str) -> pd.DataFrame:
    p = log_path(business)
    if p.exists():
        return pd.read_csv(p, dtype=str)
    return pd.DataFrame(columns=["date", "category", "task", "done", "notes"])

def save_log(business: str, df: pd.DataFrame) -> None:
    df.to_csv(log_path(business), index=False)

def todays_rows(date: datetime.date, tasks: dict) -> pd.DataFrame:
    rows = []
    for cat, items in tasks.items():
        for t in items:
            rows.append({"date": str(date), "category": cat, "task": t, "done": "0", "notes": ""})
    return pd.DataFrame(rows)

# ---------- Sidebar ----------
st.sidebar.title("⚙️ Settings")
business = st.sidebar.selectbox("Select Business", BUSINESSES, index=0)
date = st.sidebar.date_input("Date", datetime.date.today())
st.sidebar.markdown("---")

# Load per-business data
tasks = load_tasks(business)
log_df = load_log(business)

# Ensure today exists in log
if not ((log_df["date"] == str(date)).any() if not log_df.empty else False):
    # append template rows for the date
    log_df = pd.concat([log_df, todays_rows(date, tasks)], ignore_index=True)
    save_log(business, log_df)

# Category filter
all_categories = list(tasks.keys())
selected_cats = st.sidebar.multiselect(
    "Filter categories", ["(All)"] + all_categories, default="(All)"
)
if "(All)" in selected_cats or not selected_cats:
    selected_cats = all_categories

st.sidebar.markdown("---")

# Add custom task
with st.sidebar.expander("➕ Add Custom Task"):
    new_cat = st.selectbox("Category", all_categories + ["(Create new category)"])
    if new_cat == "(Create new category)":
        new_cat_name = st.text_input("New category name").strip()
    else:
        new_cat_name = new_cat

    new_task = st.text_input("Task description").strip()
    if st.button("Add Task"):
        if new_cat_name and new_task:
            # update tasks template
            if new_cat_name not in tasks:
                tasks[new_cat_name] = []
            if new_task not in tasks[new_cat_name]:
                tasks[new_cat_name].append(new_task)
                save_tasks(business, tasks)
                # also add to today’s rows in log
                new_row = pd.DataFrame(
                    [{"date": str(date), "category": new_cat_name, "task": new_task, "done": "0", "notes": ""}]
                )
                log_df = pd.concat([log_df, new_row], ignore_index=True)
                save_log(business, log_df)
                st.success("Task added.")
        else:
            st.warning("Enter a category and task.")

# ---------- Main ----------
st.title("✅ Daily Checklist / Habit Tracker")
st.caption(f"Business: **{business}**  •  Date: **{date}**")

# Build checkboxes from today's rows
today_mask = log_df["date"] == str(date)
view_df = log_df[today_mask & log_df["category"].isin(selected_cats)].copy()

# Keep a working copy in session_state for checkboxes
key_prefix = f"{business}-{date}"
if "checks" not in st.session_state:
    st.session_state.checks = {}

# Render categories/checkboxes
changed = False
for cat in selected_cats:
    cat_df = view_df[view_df["category"] == cat]
    if cat_df.empty:
        continue
    st.subheader(cat)
    for idx, row in cat_df.reset_index().iterrows():
        checkbox_key = f"{key_prefix}-{cat}-{row['task']}"
        current_val = st.session_state.checks.get(checkbox_key, row["done"] == "1")
        new_val = st.checkbox(row["task"], value=current_val, key=checkbox_key)
        if new_val != current_val:
            st.session_state.checks[checkbox_key] = new_val
            changed = True
        # small notes field
        note_key = f"{checkbox_key}-note"
        current_note = st.session_state.get(note_key, row.get("notes", ""))
        new_note = st.text_input("Notes", value=current_note, key=note_key, label_visibility="collapsed")
        if new_note != current_note:
            st.session_state[note_key] = new_note
            changed = True

st.markdown("---")

col1, col2, col3, col4 = st.columns([1,1,1,2])

def sync_to_dataframe():
    """Write session_state checkboxes/notes back to log_df for today's date."""
    global log_df
    # Work on a copy
    df = log_df.copy()
    mask = df["date"] == str(date)
    for i in df[mask].index:
        cat = df.at[i, "category"]
        task = df.at[i, "task"]
        ck = f"{key_prefix}-{cat}-{task}"
        nt = f"{ck}-note"
        df.at[i, "done"] = "1" if st.session_state.get(ck, False) else "0"
        df.at[i, "notes"] = st.session_state.get(nt, "")
    log_df = df
    save_log(business, log_df)

with col1:
    if st.button("💾 Save Progress", use_container_width=True):
        sync_to_dataframe()
        st.success("Progress saved.")

with col2:
    if st.button("☑️ Mark All Done (visible)", use_container_width=True):
        for cat in selected_cats:
            cat_df = view_df[view_df["category"] == cat]
            for _, row in cat_df.iterrows():
                ck = f"{key_prefix}-{cat}-{row['task']}"
                st.session_state.checks[ck] = True
        sync_to_dataframe()
        st.success("Marked visible tasks done.")

with col3:
    if st.button("🔁 Reset (visible)", use_container_width=True):
        for cat in selected_cats:
            cat_df = view_df[view_df["category"] == cat]
            for _, row in cat_df.iterrows():
                ck = f"{key_prefix}-{cat}-{row['task']}"
                st.session_state.checks[ck] = False
        sync_to_dataframe()
        st.info("Reset visible tasks.")

with col4:
    # Export buttons
    sync_to_dataframe()
    # Today's CSV
    todays_export = log_df[log_df["date"] == str(date)].sort_values(["category", "task"])
    st.download_button(
        "⬇️ Download Today (CSV)",
        todays_export.to_csv(index=False).encode("utf-8"),
        file_name=f"{business}_{date}.csv",
        mime="text/csv",
        use_container_width=True
    )

st.markdown("### 📦 Export Full History")
full_export = log_df.sort_values(["date", "category", "task"])
st.download_button(
    "⬇️ Download Full History (CSV)",
    full_export.to_csv(index=False).encode("utf-8"),
    file_name=f"{business}_history.csv",
    mime="text/csv"
)

# ---------- Management tools ----------
with st.expander("🗂️ Manage Template (this business)"):
    st.write("Add/remove tasks permanently for this business. Changes affect new dates going forward.")
    # show editable view of template
    cat_to_edit = st.selectbox("Select category to edit", list(tasks.keys()))
    # remove task
    if tasks.get(cat_to_edit):
        remove_choice = st.selectbox("Remove a task", ["(None)"] + tasks[cat_to_edit])
        if st.button("Remove selected task"):
            if remove_choice != "(None)":
                tasks[cat_to_edit].remove(remove_choice)
                save_tasks(business, tasks)
                st.success("Task removed from template.")
    # rename category
    new_cat_label = st.text_input("Rename category (optional)", value=cat_to_edit)
    if st.button("Rename category"):
        if new_cat_label and new_cat_label != cat_to_edit:
            tasks[new_cat_label] = tasks.pop(cat_to_edit)
            save_tasks(business, tasks)
            st.success("Category renamed. Refresh filters to see it.")

with st.expander("📊 Progress Summary (selected business)"):
    if log_df.empty:
        st.info("No data yet.")
    else:
        # Simple completion table by date
        summary = (
            log_df.assign(done_num=lambda d: d["done"].astype(int))
                 .groupby("date", as_index=False)["done_num"].agg(["sum", "count"])
                 .reset_index()
        )
        summary.columns = ["date", "done", "total"]
        summary["completion_%"] = (summary["done"] / summary["total"] * 100).round(1)
        st.dataframe(summary, use_container_width=True)
