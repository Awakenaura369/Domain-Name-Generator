import streamlit as st
import requests
import whois
import time

# ─── Page Config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Domain AI",
    page_icon="🌐",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ─── Custom CSS ───────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=DM+Sans:wght@400;600;700;900&display=swap');

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif !important;
    background-color: #080c10 !important;
    color: #ffffff !important;
}

/* Background grid */
.stApp {
    background-color: #080c10 !important;
    background-image:
        linear-gradient(rgba(0,255,136,0.03) 1px, transparent 1px),
        linear-gradient(90deg, rgba(0,255,136,0.03) 1px, transparent 1px) !important;
    background-size: 60px 60px !important;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background: #0d1117 !important;
    border-right: 1px solid rgba(255,255,255,0.06) !important;
}
[data-testid="stSidebar"] * { color: #ffffff !important; }

/* Inputs */
input, textarea, [data-baseweb="input"] input {
    background: rgba(255,255,255,0.04) !important;
    border: 1px solid rgba(255,255,255,0.1) !important;
    border-radius: 10px !important;
    color: #ffffff !important;
    font-family: 'DM Sans', sans-serif !important;
}
input:focus { border-color: rgba(0,255,136,0.5) !important; box-shadow: 0 0 0 2px rgba(0,255,136,0.1) !important; }

/* Buttons */
.stButton > button {
    background: linear-gradient(135deg, #00ff88, #00cc70) !important;
    color: #080c10 !important;
    font-weight: 800 !important;
    border: none !important;
    border-radius: 10px !important;
    padding: 10px 28px !important;
    font-family: 'DM Sans', sans-serif !important;
    letter-spacing: 0.02em !important;
    transition: all 0.2s !important;
}
.stButton > button:hover { transform: translateY(-1px); box-shadow: 0 4px 20px rgba(0,255,136,0.3) !important; }

/* Slider */
[data-testid="stSlider"] .st-bq { background: #00ff88 !important; }

/* Checkbox */
[data-testid="stCheckbox"] label { color: #ffffff !important; }

/* Progress bar */
.stProgress > div > div { background: linear-gradient(90deg, #00ff88, #00ccff) !important; border-radius: 99px !important; }
.stProgress { background: rgba(255,255,255,0.06) !important; border-radius: 99px !important; }

/* Expander */
[data-testid="stExpander"] {
    background: rgba(255,255,255,0.02) !important;
    border: 1px solid rgba(255,255,255,0.07) !important;
    border-radius: 10px !important;
}

/* Divider */
hr { border-color: rgba(255,255,255,0.06) !important; }

/* Success / Error / Info */
[data-testid="stAlert"] { border-radius: 10px !important; }

/* Hide Streamlit branding */
#MainMenu, footer { visibility: hidden; }

/* Domain card */
.domain-card {
    background: rgba(255,255,255,0.03);
    border: 1px solid rgba(255,255,255,0.07);
    border-radius: 16px;
    padding: 20px 24px;
    margin-bottom: 12px;
    transition: border-color 0.2s;
}
.domain-card:hover { border-color: rgba(0,255,136,0.25); }
.domain-name {
    font-family: 'DM Mono', monospace;
    font-size: 20px;
    font-weight: 700;
    letter-spacing: -0.02em;
}
.domain-ext { color: #00ff88; }
.score-bar-bg {
    height: 4px;
    background: rgba(255,255,255,0.08);
    border-radius: 99px;
    margin-top: 8px;
}
.badge {
    display: inline-block;
    padding: 2px 9px;
    border-radius: 99px;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.05em;
    text-transform: uppercase;
    margin-right: 4px;
}
</style>
""", unsafe_allow_html=True)


# ─── Helper Functions ──────────────────────────────────────────────────────────

def evaluate_domain(name: str):
    score = 0
    tags = []

    length = len(name)
    if length <= 5:
        score += 5; tags.append(("Ultra Short", "good"))
    elif length <= 7:
        score += 4; tags.append(("Short", "good"))
    elif length <= 10:
        score += 3; tags.append(("Medium", "neutral"))
    elif length <= 13:
        score += 2; tags.append(("Long", "warn"))
    else:
        score += 1; tags.append(("Too Long", "bad"))

    if any(c.isdigit() for c in name):
        score -= 1; tags.append(("Has Numbers", "bad"))
    if "-" in name:
        score -= 2; tags.append(("Has Hyphens", "bad"))

    vowels = sum(1 for c in name.lower() if c in "aeiou")
    if vowels >= 2:
        score += 1; tags.append(("Pronounceable", "good"))
    if name[-1].lower() in "aeiouy":
        score += 1; tags.append(("Smooth Ending", "good"))

    return max(0, min(score, 10)), tags


def badge_html(label, kind):
    colors = {
        "good":    ("rgba(0,255,136,0.12)",  "rgba(0,255,136,0.35)",  "#00ff88"),
        "neutral": ("rgba(255,255,255,0.06)", "rgba(255,255,255,0.15)", "#aaaaaa"),
        "warn":    ("rgba(255,204,0,0.12)",   "rgba(255,204,0,0.35)",   "#ffcc00"),
        "bad":     ("rgba(255,68,102,0.12)",  "rgba(255,68,102,0.35)",  "#ff4466"),
    }
    bg, border, text = colors.get(kind, colors["neutral"])
    return (f'<span class="badge" style="background:{bg};border:1px solid {border};color:{text}">'
            f'{label}</span>')


def score_bar_html(score):
    pct = int(score / 10 * 100)
    color = "#00ff88" if score >= 7 else "#ffcc00" if score >= 4 else "#ff4466"
    glow  = f"0 0 8px {color}80"
    return (f'<div class="score-bar-bg">'
            f'<div style="height:4px;width:{pct}%;background:{color};border-radius:99px;box-shadow:{glow};transition:width 0.8s"></div>'
            f'</div>')


def domain_card_html(rank, name, score, tags, available):
    domain_full = f"{name}.com"
    badge_str   = " ".join(badge_html(l, k) for l, k in tags)
    bar         = score_bar_html(score)
    buy_url     = f"https://www.namecheap.com/domains/registration/results/?domain={domain_full}"

    avail_badge = ""
    if available is True:
        avail_badge = '<span style="color:#00ff88;font-size:13px;font-weight:700">✅ Available</span>'
    elif available is False:
        avail_badge = '<span style="color:#ff4466;font-size:13px;font-weight:700">❌ Taken</span>'
    else:
        avail_badge = '<span style="color:#aaa;font-size:13px">— Not checked</span>'

    buy_btn = (f'<a href="{buy_url}" target="_blank" style="'
               'display:inline-block;margin-top:6px;padding:5px 14px;border-radius:8px;'
               'background:rgba(0,255,136,0.1);border:1px solid rgba(0,255,136,0.3);'
               'color:#00ff88;font-size:12px;font-weight:700;text-decoration:none;'
               'letter-spacing:0.03em;">Buy →</a>' if available is not False else "")

    rank_str = f"#{str(rank).zfill(2)}"

    return f"""
<div class="domain-card">
  <div style="display:flex;align-items:flex-start;justify-content:space-between;gap:16px">
    <div style="flex:1;min-width:0">
      <div style="display:flex;align-items:center;gap:10px;margin-bottom:8px">
        <span style="font-size:11px;color:rgba(255,255,255,0.2);font-family:monospace;font-weight:700">{rank_str}</span>
        <span class="domain-name">{name}<span class="domain-ext">.com</span></span>
      </div>
      <div style="margin-bottom:8px">{badge_str}</div>
      {bar}
    </div>
    <div style="display:flex;flex-direction:column;align-items:flex-end;gap:4px;flex-shrink:0">
      {avail_badge}
      {buy_btn}
    </div>
  </div>
</div>
"""


def generate_names_groq(keyword: str, count: int, api_key: str):
    prompt = f"""Generate exactly {count} creative, catchy, brandable domain name ideas for the keyword: "{keyword}".

Rules:
- Return ONLY the base domain names (no .com, no explanations, no numbering)
- One name per line
- Short (under 14 characters), memorable, professional
- Mix styles: portmanteau, prefix/suffix combos, creative spellings
- No hyphens if possible, no spaces, lowercase only

Return ONLY the names, one per line, nothing else."""

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    body = {
        "model": "mixtral-8x7b-32768",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.85,
        "max_tokens": 600
    }
    resp = requests.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers=headers, json=body, timeout=30
    )
    resp.raise_for_status()
    text = resp.json()["choices"][0]["message"]["content"].strip()
    names = [
        line.strip().lower().replace(" ", "").strip(".,•-–—1234567890.")
        for line in text.splitlines()
        if line.strip()
    ]
    return [n for n in names if 2 <= len(n) <= 20]


def check_availability(domain: str):
    try:
        w = whois.whois(domain)
        if w.status is None:
            return True
        return False
    except Exception as e:
        err = str(e)
        if "No match" in err or "NOT FOUND" in err or "No entries found" in err:
            return True
        return None


# ─── Sidebar ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## ⚙️ Settings")
    st.markdown("---")

    groq_key = st.secrets.get("GROQ_API_KEY", "") if hasattr(st, "secrets") else ""
    if not groq_key:
        groq_key = st.text_input("🔑 Groq API Key", type="password",
                                  placeholder="gsk_...",
                                  help="Get a free key at console.groq.com")
        if groq_key:
            st.success("Key set ✓")
    else:
        st.success("🔑 Key loaded from secrets ✓")

    st.markdown("---")
    st.markdown("### 🎛️ Options")
    count       = st.slider("Number of suggestions", 5, 20, 12)
    do_check    = st.checkbox("Check availability (slower)", value=True)

    st.markdown("---")
    st.markdown("""
    <div style="font-size:12px;color:rgba(255,255,255,0.35);line-height:1.6">
    Powered by<br>
    <b style="color:rgba(255,255,255,0.6)">Groq × Mixtral</b><br>
    <b style="color:rgba(255,255,255,0.6)">python-whois</b><br>
    <b style="color:rgba(255,255,255,0.6)">Streamlit</b>
    </div>
    """, unsafe_allow_html=True)


# ─── Header ───────────────────────────────────────────────────────────────────
st.markdown("""
<div style="text-align:center;padding:40px 0 36px">
  <div style="display:inline-flex;align-items:center;gap:8px;
              padding:5px 16px;border-radius:99px;
              background:rgba(0,255,136,0.08);border:1px solid rgba(0,255,136,0.2);
              margin-bottom:20px">
    <div style="width:6px;height:6px;border-radius:50%;background:#00ff88;
                box-shadow:0 0 8px #00ff88"></div>
    <span style="font-size:11px;font-weight:700;letter-spacing:0.1em;
                 color:#00ff88;text-transform:uppercase">AI Domain Generator</span>
  </div>
  <h1 style="font-size:clamp(32px,5vw,52px);font-weight:900;
             letter-spacing:-0.04em;line-height:1.05;margin:0 0 12px;
             background:linear-gradient(135deg,#fff 0%,rgba(255,255,255,0.55) 100%);
             -webkit-background-clip:text;-webkit-text-fill-color:transparent">
    Find your perfect<br>
    <span style="background:linear-gradient(90deg,#00ff88,#00ccff);
                 -webkit-background-clip:text;-webkit-text-fill-color:transparent">
      domain name.
    </span>
  </h1>
  <p style="color:rgba(255,255,255,0.35);font-size:15px;margin:0">
    Instant brandable suggestions · Powered by Groq AI
  </p>
</div>
""", unsafe_allow_html=True)


# ─── Input Row ────────────────────────────────────────────────────────────────
col_input, col_btn = st.columns([5, 1])
with col_input:
    keyword = st.text_input("", placeholder="Enter a keyword… e.g. metal, cloud, swift, pulse",
                             label_visibility="collapsed")
with col_btn:
    st.markdown("<div style='margin-top:4px'></div>", unsafe_allow_html=True)
    go = st.button("Generate →", use_container_width=True)


# ─── Generation ───────────────────────────────────────────────────────────────
if go:
    if not groq_key:
        st.error("⚠️ Add your Groq API key in the sidebar first.")
        st.stop()
    if not keyword.strip():
        st.warning("Please enter a keyword.")
        st.stop()

    st.markdown("---")

    with st.spinner("🤖 Generating names with Groq..."):
        try:
            names = generate_names_groq(keyword.strip(), count, groq_key)
        except Exception as e:
            st.error(f"Groq API error: {e}")
            st.stop()

    if not names:
        st.warning("No names generated. Try a different keyword.")
        st.stop()

    st.markdown(f"### 📋 Results — {len(names)} suggestions for **{keyword}**")

    results = []
    progress = st.progress(0)
    status   = st.empty()

    for i, name in enumerate(names):
        domain = f"{name}.com"
        status.markdown(f"<span style='color:rgba(255,255,255,0.4);font-size:13px'>Checking {domain}…</span>",
                        unsafe_allow_html=True)

        available = None
        if do_check:
            available = check_availability(domain)
            time.sleep(0.4)

        score, tags = evaluate_domain(name)
        results.append({"name": name, "score": score, "tags": tags, "available": available})
        progress.progress((i + 1) / len(names))

    status.empty()
    progress.empty()

    # Sort: available first, then by score
    results.sort(key=lambda x: (x["available"] is False, -x["score"]))

    # Render cards
    for rank, r in enumerate(results, 1):
        html = domain_card_html(rank, r["name"], r["score"], r["tags"], r["available"])
        st.markdown(html, unsafe_allow_html=True)

    # Summary
    if do_check:
        avail_count = sum(1 for r in results if r["available"] is True)
        st.markdown("---")
        st.markdown(f"""
        <div style="text-align:center;padding:16px 0;color:rgba(255,255,255,0.35);font-size:13px">
          ✅ <b style="color:#00ff88">{avail_count}</b> available out of {len(results)} suggestions
        </div>
        """, unsafe_allow_html=True)


# ─── Footer ───────────────────────────────────────────────────────────────────
st.markdown("""
<div style="text-align:center;padding:40px 0 0;color:rgba(255,255,255,0.2);font-size:12px">
  Built with Streamlit · Groq · python-whois
</div>
""", unsafe_allow_html=True)
