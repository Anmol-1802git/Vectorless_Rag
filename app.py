"""
app.py – VectorLess SCM Knowledge Explorer (Streamlit)
Run:  streamlit run app.py
"""
import streamlit as st
from retrieval_engine import VectorlessEngine

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="SCM VectorLess Explorer",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ───────────────────────────────────────────────────────────────
st.markdown("""
<style>
.main { background: #f8fafc; }

[data-testid="stSidebar"] { background: #1e293b; color: #e2e8f0; }
[data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3, [data-testid="stSidebar"] label,
[data-testid="stSidebar"] p { color: #e2e8f0 !important; }

.result-card {
    background: white;
    border-left: 4px solid #3b82f6;
    border-radius: 8px;
    padding: 16px 20px;
    margin-bottom: 14px;
    box-shadow: 0 1px 4px rgba(0,0,0,.08);
}
.result-card.unit        { border-left-color: #8b5cf6; }
.result-card.section     { border-left-color: #3b82f6; }
.result-card.subsection  { border-left-color: #10b981; }

.result-title   { font-size: 1.05rem; font-weight: 700; color: #1e293b; }
.result-path    { font-size: 0.78rem; color: #64748b; margin-bottom: 6px; }
.result-score   { font-size: 0.75rem; color: #94a3b8; float: right; }
.result-snippet { font-size: 0.88rem; color: #374151; line-height: 1.6; }

.stButton > button {
    text-align: left; width: 100%;
    border-radius: 6px; border: 1px solid #e2e8f0;
    background: white; color: #1e293b;
    font-size: 0.85rem; padding: 6px 12px; margin-bottom: 2px;
}
.stButton > button:hover { background: #eff6ff; border-color: #3b82f6; }

.badge {
    display: inline-block; padding: 2px 8px;
    border-radius: 12px; font-size: 0.7rem; font-weight: 600; margin-left: 6px;
}
.badge-unit       { background:#ede9fe; color:#6d28d9; }
.badge-section    { background:#dbeafe; color:#1d4ed8; }
.badge-subsection { background:#d1fae5; color:#065f46; }
</style>
""", unsafe_allow_html=True)

# ── Load engine (cached) ─────────────────────────────────────────────────────
@st.cache_resource(show_spinner="📚 Building knowledge tree from PDF…")
def load_engine():
    return VectorlessEngine()

engine = load_engine()
tree   = engine.get_tree()

# ── Sidebar – Tree Navigator ─────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 📦 SCM Knowledge Tree")
    st.markdown("---")

    for u_idx, unit in enumerate(tree["units"]):
        with st.expander(f"📘 Unit {unit['number']}: {unit['title']}", expanded=False):
            # Unit-level button — key uses u_idx to guarantee uniqueness
            if st.button(
                f"📘 {unit['title']}",
                key=f"sidebar_unit_{u_idx}"
            ):
                st.session_state["selected_node_id"] = unit["id"]
                st.session_state["view"] = "node"

            for s_idx, sec in enumerate(unit.get("sections", [])):
                _, col2 = st.columns([0.08, 0.92])
                with col2:
                    if st.button(
                        f"📄 {sec['id']} {sec['title']}",
                        key=f"sidebar_sec_{u_idx}_{s_idx}"
                    ):
                        st.session_state["selected_node_id"] = sec["id"]
                        st.session_state["view"] = "node"

                    for ss_idx, ss in enumerate(sec.get("subsections", [])):
                        col4 = st.container()
                        with col4:
                            if st.button(
                                f"🔹 {ss['id']} {ss['title']}",
                                key=f"sidebar_ss_{u_idx}_{s_idx}_{ss_idx}"
                            ):
                                st.session_state["selected_node_id"] = ss["id"]
                                st.session_state["view"] = "node"

    st.markdown("---")
    st.markdown("**ℹ️ About**")
    st.markdown(
        "VectorLess RAG – no embeddings, no vector DB.  \n"
        "Uses **BM25 + title-boost** over a hierarchical node tree  \n"
        "parsed directly from the PDF."
    )

# ── Main area ────────────────────────────────────────────────────────────────
st.title("📦 Supply Chain Management – VectorLess Explorer")
st.markdown(
    "Search the 300-page SCM textbook using **pure keyword retrieval** "
    "(BM25 + structural node tree). No vectors, no embeddings."
)

tab_search, tab_browse, tab_tree = st.tabs(["🔍 Search", "📖 Browse Node", "🌳 Tree Overview"])

# ── TAB 1: Search ────────────────────────────────────────────────────────────
with tab_search:
    col_q, col_k = st.columns([4, 1])
    with col_q:
        query = st.text_input(
            "Enter your question or keywords:",
            placeholder="e.g. What is EOQ? / lean management principles / demand forecasting",
            label_visibility="collapsed",
            key="main_search_input"
        )
    with col_k:
        top_k = st.selectbox("Results", [3, 5, 8, 10], index=1,
                             label_visibility="collapsed", key="top_k_select")

    # Quick-search chips
    st.markdown("**Quick searches:**")
    chips = [
        "EOQ formula", "lean management", "demand forecasting",
        "supply chain phases", "TQM principles", "inventory control",
        "logistics", "MRP", "batch production", "global competition"
    ]
    cols = st.columns(5)
    chip_query = None
    for i, chip in enumerate(chips):
        if cols[i % 5].button(chip, key=f"chip_{i}"):
            chip_query = chip

    # Use chip query if clicked, else use text input
    active_query = chip_query if chip_query else query

    if active_query:
        with st.spinner("Searching…"):
            results = engine.search(active_query, top_k=top_k)

        if not results:
            st.warning("No results found. Try different keywords.")
        else:
            st.markdown(f"**{len(results)} result(s) for:** `{active_query}`")
            st.markdown("---")
            for r_idx, r in enumerate(results):
                badge_cls   = f"badge-{r['level']}"
                card_cls    = r["level"]
                level_label = r["level"].capitalize()

                st.markdown(f"""
<div class="result-card {card_cls}">
  <span class="result-score">Score: {r['score']}</span>
  <div class="result-title">
    {r['title']}
    <span class="badge {badge_cls}">{level_label}</span>
  </div>
  <div class="result-path">📍 {r['path']}</div>
  <div class="result-snippet">{r['snippet']}</div>
</div>
""", unsafe_allow_html=True)

                with st.expander(f"📄 Full content – {r['title']}"):
                    st.markdown(r["content"] or "_No content available._")
                    if st.button(
                        f"📌 Pin this node",
                        key=f"pin_{r_idx}_{r['id']}"
                    ):
                        st.session_state["selected_node_id"] = r["id"]
                        st.session_state["view"] = "node"
                        st.success("Node pinned – switch to 'Browse Node' tab.")

# ── TAB 2: Browse Node ───────────────────────────────────────────────────────
with tab_browse:
    node_id = st.session_state.get("selected_node_id", None)
    if node_id is None:
        st.info("👈 Click any node in the sidebar tree, or pin a search result.")
    else:
        node = engine.get_node_by_id(node_id)
        if node is None:
            st.error("Node not found.")
        else:
            badge_cls = f"badge-{node['level']}"
            st.markdown(
                f"### {node['title']} "
                f"<span class='badge {badge_cls}'>{node['level'].capitalize()}</span>",
                unsafe_allow_html=True
            )
            st.markdown(f"**Path:** {node['path']}")
            st.markdown("---")
            if node["content"]:
                st.markdown(node["content"])
            else:
                st.info("No body text for this node (it may be a container node).")

            # Related search
            st.markdown("---")
            st.markdown("**🔗 Related nodes (auto-search by title):**")
            related = engine.search(node["title"], top_k=4)
            related = [r for r in related if r["id"] != node_id][:3]
            for r in related:
                st.markdown(f"- **{r['title']}** ({r['level']}) – {r['path']}")

# ── TAB 3: Tree Overview ─────────────────────────────────────────────────────
with tab_tree:
    st.markdown("### 🌳 Full Knowledge Tree")
    st.markdown(f"**Book:** {tree['title']}")

    total_sec = sum(len(u.get('sections', [])) for u in tree['units'])
    total_ss  = sum(
        len(s.get('subsections', []))
        for u in tree['units']
        for s in u.get('sections', [])
    )
    col1, col2, col3 = st.columns(3)
    col1.metric("Units", len(tree['units']))
    col2.metric("Sections", total_sec)
    col3.metric("Sub-sections", total_ss)

    st.markdown("---")
    for unit in tree["units"]:
        with st.expander(
            f"📘 Unit {unit['number']}: {unit['title']} "
            f"({len(unit.get('sections', []))} sections)"
        ):
            for sec in unit.get("sections", []):
                subs = sec.get("subsections", [])
                st.markdown(f"**{sec['id']} {sec['title']}** ({len(subs)} sub-sections)")
                for ss in subs:
                    st.markdown(
                        f"&nbsp;&nbsp;&nbsp;&nbsp;🔹 `{ss['id']}` {ss['title']}",
                        unsafe_allow_html=True
                    )
