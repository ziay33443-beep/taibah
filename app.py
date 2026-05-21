# -*- coding: utf-8 -*-
"""
منفذ طيبة البصرة - نظام متكامل
Flask + SQLite + ngrok
"""
from flask import Flask, render_template_string, request, jsonify, redirect, url_for
import sqlite3, os, sys
from pathlib import Path
from datetime import date, datetime

# ── مسار قاعدة البيانات ──────────────────────────────────────────────────────
BASE_DIR = Path(__file__).parent
DB_PATH  = BASE_DIR / "taibah.db"

app = Flask(__name__)

# ── قاعدة البيانات ───────────────────────────────────────────────────────────
def get_db():
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    conn = get_db()
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS settings (
        key   TEXT PRIMARY KEY,
        value TEXT
    );

    CREATE TABLE IF NOT EXISTS debts (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        name        TEXT NOT NULL,
        amount      REAL NOT NULL DEFAULT 0,
        paid        REAL NOT NULL DEFAULT 0,
        remaining   REAL NOT NULL DEFAULT 0,
        date        TEXT NOT NULL,
        notes       TEXT,
        created_at  TEXT DEFAULT (datetime('now','localtime'))
    );

    CREATE TABLE IF NOT EXISTS debt_payments (
        id       INTEGER PRIMARY KEY AUTOINCREMENT,
        debt_id  INTEGER NOT NULL,
        amount   REAL NOT NULL,
        date     TEXT NOT NULL,
        notes    TEXT,
        created_at TEXT DEFAULT (datetime('now','localtime')),
        FOREIGN KEY(debt_id) REFERENCES debts(id)
    );

    CREATE TABLE IF NOT EXISTS profits (
        id     INTEGER PRIMARY KEY AUTOINCREMENT,
        amount REAL NOT NULL,
        date   TEXT NOT NULL,
        notes  TEXT,
        created_at TEXT DEFAULT (datetime('now','localtime'))
    );

    CREATE TABLE IF NOT EXISTS inventory (
        id        INTEGER PRIMARY KEY AUTOINCREMENT,
        cash      REAL NOT NULL DEFAULT 0,
        card      REAL NOT NULL DEFAULT 0,
        debts_val REAL NOT NULL DEFAULT 0,
        total     REAL NOT NULL DEFAULT 0,
        mador     REAL NOT NULL DEFAULT 0,
        diff      REAL NOT NULL DEFAULT 0,
        status    TEXT NOT NULL DEFAULT 'مطابق',
        date      TEXT NOT NULL,
        notes     TEXT,
        created_at TEXT DEFAULT (datetime('now','localtime'))
    );

    INSERT OR IGNORE INTO settings VALUES('mador','346260000');
    INSERT OR IGNORE INTO settings VALUES('shop_name','منفذ طيبة البصرة');
    """)
    conn.commit()
    conn.close()

def get_setting(key, default=""):
    conn = get_db()
    r = conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    conn.close()
    return r[0] if r else default

def set_setting(key, value):
    conn = get_db()
    conn.execute("INSERT OR REPLACE INTO settings VALUES(?,?)", (key, value))
    conn.commit()
    conn.close()

def fmt(n):
    try:
        return f"{float(n or 0):,.0f}"
    except:
        return "0"

def today():
    return date.today().strftime("%Y-%m-%d")

# ════════════════════════════════════════════════════════════════════════════
# HTML Template
# ════════════════════════════════════════════════════════════════════════════
HTML = """
<!DOCTYPE html>
<html dir="rtl" lang="ar">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="apple-mobile-web-app-title" content="طيبة البصرة">
<meta name="theme-color" content="#1e40af">
<title>منفذ طيبة البصرة</title>
<style>
  @import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700;900&display=swap');
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { font-family: 'Cairo', sans-serif; background: #0f172a; color: #e2e8f0; direction: rtl; }

  /* ── Top Bar ── */
  .topbar { background: linear-gradient(135deg,#1e40af,#1d4ed8); padding: 14px 24px;
            display:flex; justify-content:space-between; align-items:center;
            box-shadow:0 4px 20px rgba(0,0,0,0.4); position:sticky; top:0; z-index:100; }
  .topbar h1 { font-size:20px; font-weight:900; color:#fff; }
  .topbar .date { font-size:13px; color:#93c5fd; }

  /* ── Nav ── */
  .nav { display:flex; gap:8px; padding:16px 24px; background:#0f172a;
         border-bottom:1px solid #1e293b; flex-wrap:wrap; }
  .nav a { padding:9px 18px; border-radius:10px; text-decoration:none; font-weight:700;
           font-size:13px; transition:all 0.2s; color:#94a3b8; background:#1e293b; }
  .nav a:hover, .nav a.active { background:#1d4ed8; color:#fff; }

  /* ── Content ── */
  .content { padding:24px; max-width:1100px; margin:0 auto; }

  /* ── Cards ── */
  .cards { display:grid; grid-template-columns:repeat(auto-fit,minmax(220px,1fr)); gap:16px; margin-bottom:24px; }
  .card { background:#1e293b; border-radius:16px; padding:20px;
          border:1px solid #334155; transition:transform 0.2s; }
  .card:hover { transform:translateY(-2px); }
  .card .icon { font-size:28px; margin-bottom:8px; }
  .card .val { font-size:24px; font-weight:900; }
  .card .lbl { font-size:12px; color:#64748b; margin-top:4px; }
  .card.green .val { color:#10b981; }
  .card.red .val { color:#ef4444; }
  .card.blue .val { color:#3b82f6; }
  .card.gold .val { color:#f59e0b; }
  .card.purple .val { color:#8b5cf6; }

  /* ── Section ── */
  .section { background:#1e293b; border-radius:16px; padding:24px;
             border:1px solid #334155; margin-bottom:20px; }
  .section h2 { font-size:17px; font-weight:900; color:#f1f5f9; margin-bottom:18px;
                padding-bottom:10px; border-bottom:1px solid #334155; }

  /* ── Form ── */
  .form-grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(200px,1fr)); gap:14px; }
  .form-group { display:flex; flex-direction:column; gap:6px; }
  .form-group label { font-size:12px; color:#94a3b8; font-weight:700; }
  .form-group input, .form-group select, .form-group textarea {
    background:#0f172a; border:1px solid #334155; border-radius:8px;
    color:#e2e8f0; padding:10px 12px; font-family:'Cairo',sans-serif;
    font-size:14px; outline:none; transition:border 0.2s; }
  .form-group input:focus, .form-group select:focus { border-color:#3b82f6; }

  /* ── Buttons ── */
  .btn { padding:10px 20px; border:none; border-radius:10px; font-family:'Cairo',sans-serif;
         font-weight:700; font-size:14px; cursor:pointer; transition:all 0.2s; }
  .btn:hover { opacity:0.85; transform:translateY(-1px); }
  .btn-primary { background:#1d4ed8; color:#fff; }
  .btn-success { background:#059669; color:#fff; }
  .btn-danger  { background:#dc2626; color:#fff; }
  .btn-warning { background:#d97706; color:#fff; }
  .btn-sm { padding:6px 12px; font-size:12px; border-radius:8px; }
  .btn-group { display:flex; gap:10px; margin-top:16px; flex-wrap:wrap; }

  /* ── Table ── */
  .table-wrap { overflow-x:auto; }
  table { width:100%; border-collapse:collapse; font-size:13px; }
  th { background:#0f172a; color:#94a3b8; padding:10px 14px; text-align:right;
       font-weight:700; border-bottom:1px solid #334155; }
  td { padding:10px 14px; border-bottom:1px solid #1e293b; color:#cbd5e1; }
  tr:hover td { background:#0f172a; }
  .badge { padding:3px 10px; border-radius:20px; font-size:11px; font-weight:700; }
  .badge-green  { background:#064e3b; color:#10b981; }
  .badge-red    { background:#7f1d1d; color:#ef4444; }
  .badge-yellow { background:#78350f; color:#f59e0b; }

  /* ── Alert ── */
  .alert { padding:14px 18px; border-radius:12px; margin-bottom:16px; font-weight:700; }
  .alert-success { background:#064e3b; color:#10b981; border:1px solid #065f46; }
  .alert-danger  { background:#7f1d1d; color:#ef4444; border:1px solid #991b1b; }
  .alert-info    { background:#1e3a5f; color:#60a5fa; border:1px solid #1d4ed8; }

  /* ── Diff Box ── */
  .diff-box { border-radius:14px; padding:20px; text-align:center; margin-top:16px; }
  .diff-box .diff-val { font-size:36px; font-weight:900; }
  .diff-box .diff-lbl { font-size:14px; margin-top:6px; }
  .diff-pos { background:#064e3b; border:2px solid #10b981; }
  .diff-pos .diff-val { color:#10b981; }
  .diff-neg { background:#7f1d1d; border:2px solid #ef4444; }
  .diff-neg .diff-val { color:#ef4444; }
  .diff-zero { background:#1e3a5f; border:2px solid #3b82f6; }
  .diff-zero .diff-val { color:#3b82f6; }

  /* ── Modal ── */
  .modal-bg { display:none; position:fixed; inset:0; background:rgba(0,0,0,0.7);
              z-index:200; align-items:center; justify-content:center; backdrop-filter:blur(4px); }
  .modal-bg.show { display:flex; }
  .modal { background:#1e293b; border-radius:18px; padding:28px; width:90%; max-width:480px;
           border:1px solid #334155; }
  .modal h3 { font-size:16px; font-weight:900; color:#f1f5f9; margin-bottom:18px; }
  .modal-btns { display:flex; gap:10px; margin-top:20px; }

  /* ── Mobile iPhone ── */
  @media(max-width:640px) {
    .topbar { padding:10px 14px; }
    .topbar h1 { font-size:14px; }
    .topbar .date { font-size:11px; }

    /* Nav بار سفلي على المبايل */
    .nav {
      position: fixed; bottom: 0; left: 0; right: 0;
      padding: 8px 6px 20px 6px;
      background: #0f172a;
      border-top: 1px solid #1e293b;
      border-bottom: none;
      justify-content: space-around;
      z-index: 100;
      gap: 4px;
    }
    .nav a {
      display: flex; flex-direction: column; align-items: center;
      padding: 6px 8px; font-size: 10px; border-radius: 10px;
      flex: 1; text-align: center; gap: 2px;
    }
    .nav a::before { font-size: 20px; display: block; }
    .nav a[href="/"]::before        { content: "📊"; }
    .nav a[href="/inventory"]::before { content: "💰"; }
    .nav a[href="/debts"]::before   { content: "📋"; }
    .nav a[href="/profits"]::before { content: "📈"; }
    .nav a[href="/settings"]::before { content: "⚙️"; }

    /* محتوى فوق Nav بار */
    .content { padding: 12px 10px 100px 10px; }

    /* بطاقات عمودين */
    .cards { grid-template-columns: 1fr 1fr; gap: 10px; margin-bottom: 16px; }
    .card { padding: 14px 12px; border-radius: 12px; }
    .card .icon { font-size: 22px; margin-bottom: 4px; }
    .card .val { font-size: 18px; }
    .card .lbl { font-size: 11px; }

    /* Section */
    .section { padding: 16px 12px; border-radius: 12px; margin-bottom: 14px; }
    .section h2 { font-size: 15px; margin-bottom: 14px; }

    /* Form */
    .form-grid { grid-template-columns: 1fr; gap: 10px; }
    .form-group input, .form-group select {
      padding: 12px; font-size: 16px; border-radius: 10px;
    }
    .form-group label { font-size: 13px; }

    /* أزرار أكبر */
    .btn { padding: 13px 18px; font-size: 15px; border-radius: 12px; }
    .btn-sm { padding: 9px 14px; font-size: 13px; }
    .btn-group { gap: 8px; }

    /* جدول على المبايل */
    table { font-size: 12px; }
    th, td { padding: 8px 8px; }

    /* Modal */
    .modal { padding: 20px 16px; border-radius: 16px; width: 95%; }
    .modal h3 { font-size: 15px; }
    .modal-btns { flex-direction: column; }
    .modal-btns .btn { width: 100%; text-align: center; }

    /* diff box */
    .diff-box .diff-val { font-size: 28px; }

    /* grid عمود واحد على المبايل */
    div[style*="grid-template-columns:2fr 1fr"],
    div[style*="grid-template-columns:1fr 1fr"] {
      display: block !important;
    }
    div[style*="grid-template-columns:2fr 1fr"] > div,
    div[style*="grid-template-columns:1fr 1fr"] > div {
      margin-bottom: 14px;
    }
  }

  /* iPhone safe area */
  @supports (padding-bottom: env(safe-area-inset-bottom)) {
    @media(max-width:640px) {
      .nav { padding-bottom: calc(12px + env(safe-area-inset-bottom)); }
    }
  }
</style>
</head>
<body>

<div class="topbar">
  <h1>🏪 منفذ طيبة البصرة</h1>
  <span class="date">📅 {{ today }}</span>
</div>

<div class="nav">
  <a href="/" class="{{ 'active' if page=='home' }}">📊 الرئيسية</a>
  <a href="/inventory" class="{{ 'active' if page=='inventory' }}">💰 جرد الفلوس</a>
  <a href="/debts" class="{{ 'active' if page=='debts' }}">📋 المديونية</a>
  <a href="/profits" class="{{ 'active' if page=='profits' }}">📈 الأرباح</a>
  <a href="/settings" class="{{ 'active' if page=='settings' }}">⚙️ الإعدادات</a>
</div>

<div class="content">
  {% if msg %}
  <div class="alert alert-{{ msg_type }}">{{ msg }}</div>
  {% endif %}

  {{ body | safe }}
</div>

</body>
</html>
"""

# ─── صفحة بناء مساعدة ────────────────────────────────────────────────────────
def render(page, body, msg="", msg_type="success"):
    return render_template_string(HTML,
        page=page, body=body,
        today=datetime.now().strftime("%Y/%m/%d  %H:%M"),
        msg=msg, msg_type=msg_type)

# ════════════════════════════════════════════════════════════════════════════
# الرئيسية
# ════════════════════════════════════════════════════════════════════════════
@app.route("/")
def home():
    conn  = get_db()
    mador = float(get_setting("mador", "346260000"))

    # آخر جرد
    last_inv = conn.execute(
        "SELECT * FROM inventory ORDER BY id DESC LIMIT 1").fetchone()

    # إجمالي المديونية
    total_debts = conn.execute(
        "SELECT COALESCE(SUM(remaining),0) as t FROM debts WHERE remaining > 0"
    ).fetchone()["t"]

    # أرباح اليوم
    today_profit = conn.execute(
        "SELECT COALESCE(SUM(amount),0) as t FROM profits WHERE date=?", (today(),)
    ).fetchone()["t"]

    # إجمالي الأرباح
    total_profit = conn.execute(
        "SELECT COALESCE(SUM(amount),0) as t FROM profits").fetchone()["t"]

    # آخر 5 أرباح
    last_profits = conn.execute(
        "SELECT * FROM profits ORDER BY date DESC, id DESC LIMIT 5").fetchall()

    # آخر 5 مديونيات
    last_debts = conn.execute(
        "SELECT * FROM debts WHERE remaining > 0 ORDER BY id DESC LIMIT 5").fetchall()

    conn.close()

    diff_val = float(last_inv["diff"]) if last_inv else 0
    diff_class = "diff-pos" if diff_val > 0 else ("diff-neg" if diff_val < 0 else "diff-zero")
    diff_label = "زيادة ✅" if diff_val > 0 else ("نقص ❌" if diff_val < 0 else "مطابق ✔️")

    body = f"""
    <div class="cards">
      <div class="card blue">
        <div class="icon">💼</div>
        <div class="val">{fmt(mador)}</div>
        <div class="lbl">المدور</div>
      </div>
      <div class="card {'green' if diff_val >= 0 else 'red'}">
        <div class="icon">{'✅' if diff_val >= 0 else '❌'}</div>
        <div class="val">{fmt(abs(diff_val))}</div>
        <div class="lbl">{'زيادة' if diff_val > 0 else ('نقص' if diff_val < 0 else 'مطابق')} - آخر جرد</div>
      </div>
      <div class="card red">
        <div class="icon">📋</div>
        <div class="val">{fmt(total_debts)}</div>
        <div class="lbl">إجمالي المديونية</div>
      </div>
      <div class="card green">
        <div class="icon">📈</div>
        <div class="val">{fmt(today_profit)}</div>
        <div class="lbl">ربح اليوم</div>
      </div>
      <div class="card gold">
        <div class="icon">💰</div>
        <div class="val">{fmt(total_profit)}</div>
        <div class="lbl">إجمالي الأرباح</div>
      </div>
    </div>

    <div style="display:grid;grid-template-columns:1fr 1fr;gap:16px;">
      <div class="section">
        <h2>📈 آخر الأرباح</h2>
        <table>
          <tr><th>التاريخ</th><th>المبلغ</th><th>ملاحظات</th></tr>
          {''.join(f"<tr><td>{r['date']}</td><td style='color:#10b981;font-weight:700'>{fmt(r['amount'])}</td><td>{r['notes'] or '—'}</td></tr>" for r in last_profits) or '<tr><td colspan=3 style="text-align:center;color:#475569">لا توجد أرباح</td></tr>'}
        </table>
        <div style="margin-top:12px">
          <a href="/profits" class="btn btn-success btn-sm">عرض الكل</a>
        </div>
      </div>
      <div class="section">
        <h2>📋 المديونية النشطة</h2>
        <table>
          <tr><th>الاسم</th><th>المتبقي</th></tr>
          {''.join(f"<tr><td>{r['name']}</td><td style='color:#ef4444;font-weight:700'>{fmt(r['remaining'])}</td></tr>" for r in last_debts) or '<tr><td colspan=2 style="text-align:center;color:#475569">لا توجد مديونيات</td></tr>'}
        </table>
        <div style="margin-top:12px">
          <a href="/debts" class="btn btn-danger btn-sm">عرض الكل</a>
        </div>
      </div>
    </div>
    """
    return render("home", body)


# ════════════════════════════════════════════════════════════════════════════
# جرد الفلوس
# ════════════════════════════════════════════════════════════════════════════
@app.route("/inventory", methods=["GET","POST"])
def inventory():
    conn  = get_db()
    mador = float(get_setting("mador","346260000"))
    msg   = ""
    msg_type = "success"
    result_html = ""

    if request.method == "POST":
        action = request.form.get("action")

        if action == "calc":
            cash      = float(request.form.get("cash","0").replace(",","") or 0)
            card      = float(request.form.get("card","0").replace(",","") or 0)
            debts_val = float(request.form.get("debts_val","0").replace(",","") or 0)
            notes     = request.form.get("notes","")
            inv_date  = request.form.get("inv_date", today())

            total = cash + card + debts_val
            diff  = total - mador
            status = "زيادة" if diff > 0 else ("نقص" if diff < 0 else "مطابق")

            conn.execute("""
                INSERT INTO inventory(cash,card,debts_val,total,mador,diff,status,date,notes)
                VALUES(?,?,?,?,?,?,?,?,?)
            """, (cash, card, debts_val, total, mador, diff, status, inv_date, notes))
            conn.commit()

            diff_class = "diff-pos" if diff > 0 else ("diff-neg" if diff < 0 else "diff-zero")
            sign = "+" if diff > 0 else ""
            result_html = f"""
            <div style="margin-top:20px">
            <div class="section">
              <h2>📊 نتيجة الجرد</h2>
              <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-bottom:16px;">
                <div class="card"><div class="lbl">نقد فعلي</div><div class="val blue">{fmt(cash)}</div></div>
                <div class="card"><div class="lbl">بطاقة</div><div class="val purple">{fmt(card)}</div></div>
                <div class="card"><div class="lbl">مديونية</div><div class="val red">{fmt(debts_val)}</div></div>
                <div class="card"><div class="lbl">المجموع</div><div class="val gold">{fmt(total)}</div></div>
              </div>
              <div style="display:grid;grid-template-columns:1fr 1fr;gap:16px;">
                <div class="card blue"><div class="lbl">المدور</div><div class="val">{fmt(mador)}</div></div>
                <div class="{diff_class} diff-box">
                  <div class="diff-val">{sign}{fmt(abs(diff))}</div>
                  <div class="diff-lbl">{status}</div>
                </div>
              </div>
            </div>
            </div>
            """
            msg = "تم حفظ نتيجة الجرد ✅"

        elif action == "delete":
            inv_id = request.form.get("inv_id")
            conn.execute("DELETE FROM inventory WHERE id=?", (inv_id,))
            conn.commit()
            msg = "تم حذف الجرد"
            msg_type = "danger"

    # سجل الجرد
    records = conn.execute(
        "SELECT * FROM inventory ORDER BY date DESC, id DESC").fetchall()
    conn.close()

    # إجمالي المديونية الحالية
    conn2 = get_db()
    total_debts_now = conn2.execute(
        "SELECT COALESCE(SUM(remaining),0) as t FROM debts WHERE remaining > 0"
    ).fetchone()["t"]
    conn2.close()

    rows = ""
    for r in records:
        diff_v = float(r["diff"])
        diff_cl = ("color:#10b981" if diff_v > 0 else ("color:#ef4444" if diff_v < 0 else "color:#3b82f6"))
        sign = "+" if diff_v > 0 else ""
        rows += f"""
        <tr>
          <td>{r['date']}</td>
          <td>{fmt(r['cash'])}</td>
          <td>{fmt(r['card'])}</td>
          <td>{fmt(r['debts_val'])}</td>
          <td style='font-weight:700;color:#f59e0b'>{fmt(r['total'])}</td>
          <td style='font-weight:700;color:#3b82f6'>{fmt(r['mador'])}</td>
          <td style='font-weight:900;{diff_cl}'>{sign}{fmt(abs(diff_v))}</td>
          <td><span class="badge {'badge-green' if diff_v >= 0 else 'badge-red'}">{r['status']}</span></td>
          <td>{r['notes'] or '—'}</td>
          <td>
            <form method="post" style="display:inline" onsubmit="return confirm('حذف هذا الجرد؟')">
              <input type="hidden" name="action" value="delete">
              <input type="hidden" name="inv_id" value="{r['id']}">
              <button class="btn btn-danger btn-sm">حذف</button>
            </form>
          </td>
        </tr>"""

    body = f"""
    {result_html}
    <div class="section">
      <h2>💰 جرد الفلوس الفعلي</h2>
      <div style="background:#0f172a;border-radius:12px;padding:16px;margin-bottom:16px;">
        <div style="font-size:13px;color:#94a3b8;margin-bottom:8px">المدور الحالي:
          <span style="color:#3b82f6;font-weight:900;font-size:18px"> {fmt(mador)} </span>
          | إجمالي المديونية المسجلة:
          <span style="color:#ef4444;font-weight:700"> {fmt(total_debts_now)} </span>
        </div>
      </div>
      <form method="post">
        <input type="hidden" name="action" value="calc">
        <div class="form-grid">
          <div class="form-group">
            <label>💵 نقد فعلي</label>
            <input type="number" name="cash" placeholder="0" min="0" step="any" required>
          </div>
          <div class="form-group">
            <label>💳 فلوس بالبطاقة</label>
            <input type="number" name="card" placeholder="0" min="0" step="any">
          </div>
          <div class="form-group">
            <label>📋 مديونية</label>
            <input type="number" name="debts_val" placeholder="0" min="0" step="any" value="{fmt(total_debts_now).replace(',','')}">
          </div>
          <div class="form-group">
            <label>📅 تاريخ الجرد</label>
            <input type="date" name="inv_date" value="{today()}">
          </div>
          <div class="form-group">
            <label>📝 ملاحظات</label>
            <input type="text" name="notes" placeholder="اختياري">
          </div>
        </div>
        <div class="btn-group">
          <button type="submit" class="btn btn-primary">🔍 احتساب الجرد</button>
        </div>
      </form>
    </div>

    <div class="section">
      <h2>📅 سجل الجرد</h2>
      <div class="table-wrap">
        <table>
          <tr>
            <th>التاريخ</th><th>نقد</th><th>بطاقة</th><th>مديونية</th>
            <th>المجموع</th><th>المدور</th><th>الفرق</th><th>الحالة</th>
            <th>ملاحظات</th><th>إجراء</th>
          </tr>
          {rows or '<tr><td colspan=10 style="text-align:center;color:#475569;padding:20px">لا توجد سجلات</td></tr>'}
        </table>
      </div>
    </div>
    """
    return render("inventory", body, msg, msg_type)


# ════════════════════════════════════════════════════════════════════════════
# المديونية
# ════════════════════════════════════════════════════════════════════════════
@app.route("/debts", methods=["GET","POST"])
def debts():
    conn = get_db()
    msg  = ""
    msg_type = "success"

    if request.method == "POST":
        action = request.form.get("action")

        if action == "add":
            name   = request.form.get("name","").strip()
            amount = float(request.form.get("amount","0").replace(",","") or 0)
            notes  = request.form.get("notes","")
            d_date = request.form.get("debt_date", today())
            if name and amount > 0:
                conn.execute("""
                    INSERT INTO debts(name,amount,paid,remaining,date,notes)
                    VALUES(?,?,0,?,?,?)
                """, (name, amount, amount, d_date, notes))
                conn.commit()
                msg = f"تم إضافة مديونية {name} ✅"
            else:
                msg = "الاسم والمبلغ مطلوبان"
                msg_type = "danger"

        elif action == "pay":
            debt_id   = int(request.form.get("debt_id"))
            pay_amount = float(request.form.get("pay_amount","0").replace(",","") or 0)
            pay_notes  = request.form.get("pay_notes","")
            pay_date   = request.form.get("pay_date", today())
            debt = conn.execute("SELECT * FROM debts WHERE id=?", (debt_id,)).fetchone()
            if debt and pay_amount > 0:
                new_paid = float(debt["paid"]) + pay_amount
                new_rem  = max(0, float(debt["remaining"]) - pay_amount)
                conn.execute("UPDATE debts SET paid=?,remaining=? WHERE id=?",
                             (new_paid, new_rem, debt_id))
                conn.execute("""
                    INSERT INTO debt_payments(debt_id,amount,date,notes)
                    VALUES(?,?,?,?)
                """, (debt_id, pay_amount, pay_date, pay_notes))
                conn.commit()
                msg = f"تم تسجيل تسديد {fmt(pay_amount)} ✅"

        elif action == "edit":
            debt_id = int(request.form.get("debt_id"))
            name    = request.form.get("name","").strip()
            amount  = float(request.form.get("amount","0").replace(",","") or 0)
            paid    = float(request.form.get("paid","0").replace(",","") or 0)
            notes   = request.form.get("notes","")
            remaining = max(0, amount - paid)
            conn.execute("""
                UPDATE debts SET name=?,amount=?,paid=?,remaining=?,notes=?
                WHERE id=?
            """, (name, amount, paid, remaining, notes, debt_id))
            conn.commit()
            msg = "تم التعديل ✅"

        elif action == "delete":
            debt_id = int(request.form.get("debt_id"))
            conn.execute("DELETE FROM debt_payments WHERE debt_id=?", (debt_id,))
            conn.execute("DELETE FROM debts WHERE id=?", (debt_id,))
            conn.commit()
            msg = "تم الحذف"
            msg_type = "danger"

    debts_list = conn.execute(
        "SELECT * FROM debts ORDER BY remaining DESC, id DESC").fetchall()

    total_debt = sum(float(d["remaining"]) for d in debts_list if float(d["remaining"]) > 0)
    conn.close()

    rows = ""
    for d in debts_list:
        rem   = float(d["remaining"])
        paid  = float(d["paid"])
        pct   = int(paid / float(d["amount"]) * 100) if float(d["amount"]) > 0 else 0
        status_cl = "badge-green" if rem <= 0 else "badge-red"
        status_txt = "مكتمل ✅" if rem <= 0 else "متبقي"
        rows += f"""
        <tr>
          <td style="font-weight:700">{d['name']}</td>
          <td style="color:#f59e0b;font-weight:700">{fmt(d['amount'])}</td>
          <td style="color:#10b981;font-weight:700">{fmt(paid)}</td>
          <td style="color:{'#ef4444' if rem > 0 else '#10b981'};font-weight:900">{fmt(rem)}</td>
          <td>{d['date']}</td>
          <td>
            <div style="background:#0f172a;border-radius:20px;height:8px;width:80px;overflow:hidden">
              <div style="background:#10b981;height:8px;width:{pct}%"></div>
            </div>
            <span style="font-size:11px;color:#64748b">{pct}%</span>
          </td>
          <td>{d['notes'] or '—'}</td>
          <td>
            <button class="btn btn-success btn-sm" onclick="showPay({d['id']},'{d['name']}',{rem})">💳 تسديد</button>
            <button class="btn btn-warning btn-sm" onclick="showEdit({d['id']},'{d['name']}',{d['amount']},{paid},'{d['notes'] or ''}')">✏️</button>
            <form method="post" style="display:inline" onsubmit="return confirm('حذف مديونية {d['name']}؟')">
              <input type="hidden" name="action" value="delete">
              <input type="hidden" name="debt_id" value="{d['id']}">
              <button class="btn btn-danger btn-sm">🗑️</button>
            </form>
          </td>
        </tr>"""

    body = f"""
    <div class="cards">
      <div class="card red">
        <div class="icon">📋</div>
        <div class="val">{fmt(total_debt)}</div>
        <div class="lbl">إجمالي المديونية المتبقية</div>
      </div>
    </div>

    <div class="section">
      <h2>➕ إضافة مديونية</h2>
      <form method="post">
        <input type="hidden" name="action" value="add">
        <div class="form-grid">
          <div class="form-group"><label>👤 اسم المدين *</label><input type="text" name="name" placeholder="الاسم" required></div>
          <div class="form-group"><label>💰 المبلغ *</label><input type="number" name="amount" placeholder="0" min="1" step="any" required></div>
          <div class="form-group"><label>📅 التاريخ</label><input type="date" name="debt_date" value="{today()}"></div>
          <div class="form-group"><label>📝 ملاحظات</label><input type="text" name="notes" placeholder="اختياري"></div>
        </div>
        <div class="btn-group"><button type="submit" class="btn btn-danger">➕ إضافة مديونية</button></div>
      </form>
    </div>

    <div class="section">
      <h2>📋 قائمة المديونيات</h2>
      <div class="table-wrap">
        <table>
          <tr><th>الاسم</th><th>المبلغ</th><th>المسدد</th><th>المتبقي</th><th>التاريخ</th><th>نسبة</th><th>ملاحظات</th><th>إجراءات</th></tr>
          {rows or '<tr><td colspan=8 style="text-align:center;color:#475569;padding:20px">لا توجد مديونيات</td></tr>'}
        </table>
      </div>
    </div>

    <!-- نافذة التسديد -->
    <div class="modal-bg" id="pay-modal">
      <div class="modal">
        <h3>💳 تسديد مديونية - <span id="pay-name"></span></h3>
        <form method="post">
          <input type="hidden" name="action" value="pay">
          <input type="hidden" name="debt_id" id="pay-debt-id">
          <div class="form-group" style="margin-bottom:12px">
            <label>المتبقي: <span id="pay-remaining" style="color:#ef4444;font-weight:700"></span></label>
          </div>
          <div class="form-group" style="margin-bottom:12px">
            <label>مبلغ التسديد *</label>
            <input type="number" name="pay_amount" placeholder="0" min="1" step="any" required>
          </div>
          <div class="form-group" style="margin-bottom:12px">
            <label>تاريخ التسديد</label>
            <input type="date" name="pay_date" value="{today()}">
          </div>
          <div class="form-group" style="margin-bottom:12px">
            <label>ملاحظات</label>
            <input type="text" name="pay_notes" placeholder="اختياري">
          </div>
          <div class="modal-btns">
            <button type="submit" class="btn btn-success">✅ تأكيد التسديد</button>
            <button type="button" class="btn btn-warning" onclick="closeModal('pay-modal')">إلغاء</button>
          </div>
        </form>
      </div>
    </div>

    <!-- نافذة التعديل -->
    <div class="modal-bg" id="edit-modal">
      <div class="modal">
        <h3>✏️ تعديل المديونية</h3>
        <form method="post">
          <input type="hidden" name="action" value="edit">
          <input type="hidden" name="debt_id" id="edit-debt-id">
          <div class="form-group" style="margin-bottom:12px">
            <label>الاسم</label><input type="text" name="name" id="edit-name">
          </div>
          <div class="form-group" style="margin-bottom:12px">
            <label>المبلغ الأصلي</label><input type="number" name="amount" id="edit-amount" step="any">
          </div>
          <div class="form-group" style="margin-bottom:12px">
            <label>المسدد</label><input type="number" name="paid" id="edit-paid" step="any">
          </div>
          <div class="form-group" style="margin-bottom:12px">
            <label>ملاحظات</label><input type="text" name="notes" id="edit-notes">
          </div>
          <div class="modal-btns">
            <button type="submit" class="btn btn-warning">💾 حفظ التعديل</button>
            <button type="button" class="btn btn-danger" onclick="closeModal('edit-modal')">إلغاء</button>
          </div>
        </form>
      </div>
    </div>

    <script>
    function showPay(id, name, rem) {{
      document.getElementById('pay-debt-id').value = id;
      document.getElementById('pay-name').textContent = name;
      document.getElementById('pay-remaining').textContent = rem.toLocaleString('ar');
      document.getElementById('pay-modal').classList.add('show');
    }}
    function showEdit(id, name, amount, paid, notes) {{
      document.getElementById('edit-debt-id').value = id;
      document.getElementById('edit-name').value = name;
      document.getElementById('edit-amount').value = amount;
      document.getElementById('edit-paid').value = paid;
      document.getElementById('edit-notes').value = notes;
      document.getElementById('edit-modal').classList.add('show');
    }}
    function closeModal(id) {{
      document.getElementById(id).classList.remove('show');
    }}
    </script>
    """
    return render("debts", body, msg, msg_type)


# ════════════════════════════════════════════════════════════════════════════
# الأرباح
# ════════════════════════════════════════════════════════════════════════════
@app.route("/profits", methods=["GET","POST"])
def profits():
    conn = get_db()
    msg  = ""
    msg_type = "success"

    if request.method == "POST":
        action = request.form.get("action")

        if action == "add":
            amount = float(request.form.get("amount","0").replace(",","") or 0)
            notes  = request.form.get("notes","")
            p_date = request.form.get("profit_date", today())
            if amount > 0:
                conn.execute("INSERT INTO profits(amount,date,notes) VALUES(?,?,?)",
                             (amount, p_date, notes))
                conn.commit()
                msg = f"تم إضافة ربح {fmt(amount)} ✅"
            else:
                msg = "المبلغ يجب أن يكون أكبر من صفر"
                msg_type = "danger"

        elif action == "edit":
            pid    = int(request.form.get("profit_id"))
            amount = float(request.form.get("amount","0").replace(",","") or 0)
            notes  = request.form.get("notes","")
            p_date = request.form.get("profit_date", today())
            conn.execute("UPDATE profits SET amount=?,date=?,notes=? WHERE id=?",
                         (amount, p_date, notes, pid))
            conn.commit()
            msg = "تم التعديل ✅"

        elif action == "delete":
            pid = int(request.form.get("profit_id"))
            conn.execute("DELETE FROM profits WHERE id=?", (pid,))
            conn.commit()
            msg = "تم الحذف"
            msg_type = "danger"

    all_profits = conn.execute(
        "SELECT * FROM profits ORDER BY date DESC, id DESC").fetchall()

    # إحصاءات
    total   = sum(float(p["amount"]) for p in all_profits)
    today_p = sum(float(p["amount"]) for p in all_profits if p["date"] == today())

    # تجميع شهري
    monthly = {}
    for p in all_profits:
        m = p["date"][:7]
        monthly[m] = monthly.get(m, 0) + float(p["amount"])

    conn.close()

    rows = ""
    for p in all_profits:
        rows += f"""
        <tr>
          <td style="font-weight:700;color:#10b981">{fmt(p['amount'])}</td>
          <td>{p['date']}</td>
          <td>{p['notes'] or '—'}</td>
          <td>
            <button class="btn btn-warning btn-sm" onclick="showEditProfit({p['id']},{p['amount']},'{p['date']}','{p['notes'] or ''}')">✏️ تعديل</button>
            <form method="post" style="display:inline" onsubmit="return confirm('حذف هذا الربح؟')">
              <input type="hidden" name="action" value="delete">
              <input type="hidden" name="profit_id" value="{p['id']}">
              <button class="btn btn-danger btn-sm">🗑️</button>
            </form>
          </td>
        </tr>"""

    monthly_rows = "".join(
        f"<tr><td style='font-weight:700'>{m}</td><td style='color:#10b981;font-weight:900'>{fmt(v)}</td></tr>"
        for m, v in sorted(monthly.items(), reverse=True)[:6]
    )

    body = f"""
    <div class="cards">
      <div class="card green"><div class="icon">📈</div><div class="val">{fmt(today_p)}</div><div class="lbl">ربح اليوم</div></div>
      <div class="card gold"><div class="icon">💰</div><div class="val">{fmt(total)}</div><div class="lbl">إجمالي الأرباح</div></div>
    </div>

    <div class="section">
      <h2>➕ إضافة ربح يومي</h2>
      <form method="post">
        <input type="hidden" name="action" value="add">
        <div class="form-grid">
          <div class="form-group"><label>💰 مبلغ الربح *</label><input type="number" name="amount" placeholder="0" min="1" step="any" required></div>
          <div class="form-group"><label>📅 التاريخ</label><input type="date" name="profit_date" value="{today()}"></div>
          <div class="form-group"><label>📝 ملاحظات</label><input type="text" name="notes" placeholder="اختياري"></div>
        </div>
        <div class="btn-group"><button type="submit" class="btn btn-success">➕ إضافة الربح</button></div>
      </form>
    </div>

    <div style="display:grid;grid-template-columns:2fr 1fr;gap:16px;">
      <div class="section">
        <h2>📈 سجل الأرباح</h2>
        <div class="table-wrap">
          <table>
            <tr><th>المبلغ</th><th>التاريخ</th><th>ملاحظات</th><th>إجراءات</th></tr>
            {rows or '<tr><td colspan=4 style="text-align:center;color:#475569;padding:20px">لا توجد أرباح</td></tr>'}
          </table>
        </div>
      </div>
      <div class="section">
        <h2>📅 ملخص شهري</h2>
        <table>
          <tr><th>الشهر</th><th>الإجمالي</th></tr>
          {monthly_rows or '<tr><td colspan=2 style="text-align:center;color:#475569">—</td></tr>'}
        </table>
      </div>
    </div>

    <!-- نافذة التعديل -->
    <div class="modal-bg" id="edit-profit-modal">
      <div class="modal">
        <h3>✏️ تعديل الربح</h3>
        <form method="post">
          <input type="hidden" name="action" value="edit">
          <input type="hidden" name="profit_id" id="ep-id">
          <div class="form-group" style="margin-bottom:12px">
            <label>المبلغ</label><input type="number" name="amount" id="ep-amount" step="any">
          </div>
          <div class="form-group" style="margin-bottom:12px">
            <label>التاريخ</label><input type="date" name="profit_date" id="ep-date">
          </div>
          <div class="form-group" style="margin-bottom:12px">
            <label>ملاحظات</label><input type="text" name="notes" id="ep-notes">
          </div>
          <div class="modal-btns">
            <button type="submit" class="btn btn-warning">💾 حفظ</button>
            <button type="button" class="btn btn-danger" onclick="document.getElementById('edit-profit-modal').classList.remove('show')">إلغاء</button>
          </div>
        </form>
      </div>
    </div>

    <script>
    function showEditProfit(id, amount, date, notes) {{
      document.getElementById('ep-id').value = id;
      document.getElementById('ep-amount').value = amount;
      document.getElementById('ep-date').value = date;
      document.getElementById('ep-notes').value = notes;
      document.getElementById('edit-profit-modal').classList.add('show');
    }}
    </script>
    """
    return render("profits", body, msg, msg_type)


# ════════════════════════════════════════════════════════════════════════════
# الإعدادات
# ════════════════════════════════════════════════════════════════════════════
@app.route("/settings", methods=["GET","POST"])
def settings():
    msg = ""
    msg_type = "success"

    if request.method == "POST":
        mador = request.form.get("mador","").replace(",","")
        shop  = request.form.get("shop_name","").strip()
        if mador:
            set_setting("mador", mador)
        if shop:
            set_setting("shop_name", shop)
        msg = "تم حفظ الإعدادات ✅"

    mador = get_setting("mador", "346260000")
    shop  = get_setting("shop_name", "منفذ طيبة البصرة")

    body = f"""
    <div class="section">
      <h2>⚙️ إعدادات النظام</h2>
      <form method="post">
        <div class="form-grid">
          <div class="form-group">
            <label>🏪 اسم المنفذ</label>
            <input type="text" name="shop_name" value="{shop}">
          </div>
          <div class="form-group">
            <label>💼 المدور الأساسي</label>
            <input type="number" name="mador" value="{mador}" step="any">
          </div>
        </div>
        <div class="btn-group">
          <button type="submit" class="btn btn-primary">💾 حفظ الإعدادات</button>
        </div>
      </form>
    </div>

    <div class="section">
      <h2>ℹ️ معلومات النظام</h2>
      <div style="color:#94a3b8;font-size:14px;line-height:2">
        <div>🏪 اسم المنفذ: <strong style="color:#f1f5f9">{shop}</strong></div>
        <div>💼 المدور: <strong style="color:#3b82f6">{fmt(float(mador))}</strong></div>
        <div>📅 تاريخ اليوم: <strong style="color:#f1f5f9">{today()}</strong></div>
        <div>🗄️ قاعدة البيانات: <strong style="color:#10b981">taibah.db</strong></div>
      </div>
    </div>
    """
    return render("settings", body, msg, msg_type)


# ════════════════════════════════════════════════════════════════════════════
# تشغيل السيرفر
# ════════════════════════════════════════════════════════════════════════════
init_db()

if __name__ == "__main__":
    import os
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
