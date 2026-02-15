# script-generator/app.py
# Inter-Communicating Multi-Agent Script Generator — Streamlit UI

import streamlit as st
import sys, os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from engine import MultiAgentScriptGenerator

st.set_page_config(
    page_title="Multi-Agent Script Generator | Bharat Creator AI",
    page_icon="🎬", layout="wide"
)

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
    .stApp { font-family: 'Inter', sans-serif; }
    .main-header {
        background: linear-gradient(135deg, #FF6B35 0%, #F7C948 50%, #FF6B35 100%);
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
        font-size: 2.5rem; font-weight: 800; text-align: center; margin-bottom: 0;
    }
    .sub-header { text-align: center; color: #888; font-size: 1rem; margin-bottom: 1.5rem; }
    .stButton > button {
        background: linear-gradient(135deg, #FF6B35, #F7C948) !important;
        color: white !important; border: none !important; border-radius: 12px !important;
        padding: 0.75rem 2rem !important; font-weight: 700 !important; font-size: 1rem !important;
        width: 100% !important;
    }
    .score-high { color: #22c55e; font-weight: 800; font-size: 1.5rem; }
    .score-med { color: #f59e0b; font-weight: 800; font-size: 1.5rem; }
    .score-low { color: #ef4444; font-weight: 800; font-size: 1.5rem; }
</style>
""", unsafe_allow_html=True)

st.markdown('<h1 class="main-header">🎬 Script Generator</h1>', unsafe_allow_html=True)
st.markdown('<p class="sub-header">6 Inter-Communicating AI Agents + Audience Feedback Loop | Bedrock + Gemini</p>', unsafe_allow_html=True)

with st.expander("🧠 How the Agent Pipeline Works", expanded=False):
    st.markdown("""
**Shared Blackboard Architecture** — Every agent reads ALL prior agent outputs, enabling cross-agent communication.

| Step | Agent | Reads From | Writes To |
|------|-------|-----------|-----------|
| 1 | 🧠 Prompt Refiner | User input | Blackboard |
| 2 | 🔍 Researcher (Gemini) | Agent 1 | Blackboard |
| 3 | 📊 Trend Analyst | Agent 1 + 2 | Blackboard |
| 4 | ✅ Fact Checker | ALL agents | Blackboard |
| 5 | ✍️ Script Writer v1 | ALL agents | Blackboard |
| 6 | 👥 Audience Simulator | Script v1 | Blackboard |
| 7 | ✍️ Script Writer v2 | ALL + Audience feedback | Blackboard |

The **Audience Simulator** acts as a real viewer — rating virality, identifying attention drops, and giving rewrite suggestions that Agent 5 uses to create an improved v2.
""")

@st.cache_resource
def load_generator():
    return MultiAgentScriptGenerator()

try:
    generator = load_generator()
except Exception as e:
    st.error(f"⚠️ Init error: {e}")
    st.stop()

# ── Input Section ──
st.markdown("### 📝 Tell us about your content")

raw_topic = st.text_area(
    "What's your video about?",
    placeholder="e.g., Best street food in Mumbai... (be as vague as you want — Agent 1 refines it!)",
    height=80
)

c1, c2 = st.columns(2)
with c1:
    niche = st.selectbox("Content Niche", [n.title() for n in generator.get_available_niches()], index=1)
    platform = st.selectbox("Target Platform", [p.title() for p in generator.get_available_platforms()])
with c2:
    duration = st.selectbox("Video Duration", ['15 seconds', '30 seconds', '60 seconds', '90 seconds', '3 minutes'], index=1)
    language = st.selectbox("Script Language", ['English', 'Hindi', 'Hinglish', 'Tamil', 'Telugu', 'Bengali', 'Marathi'])

context = st.text_input("Specific instructions? (optional)", placeholder="e.g., Target college students, add humor...")

niche_info = generator.get_niche_info(niche.lower())
if niche_info:
    with st.expander(f"📊 Trend insights for {niche}", expanded=False):
        st.markdown(f"**Trending:** {', '.join(niche_info['trending_topics'])}")
        st.markdown(f"**Hashtags:** {' '.join(niche_info['hashtags'])}")
        st.markdown(f"**Best time:** {niche_info['best_time']} | **Tip:** {niche_info['engagement_tip']}")

st.markdown("---")

if st.button("🚀 Launch 6-Agent Pipeline", use_container_width=True):
    if not raw_topic.strip():
        st.warning("Please enter a topic first!")
    else:
        # Agent status placeholders
        agent_steps = [
            ('🧠', 'Agent 1: Prompt Refiner'),
            ('🔍', 'Agent 2: Researcher'),
            ('📊', 'Agent 3: Trend Analyst'),
            ('✅', 'Agent 4: Fact Checker'),
            ('✍️', 'Agent 5: Script Writer (Draft v1)'),
            ('👥', 'Agent 6: Audience Simulator'),
            ('✍️', 'Agent 5: Script Rewrite (Final v2)'),
        ]

        st.markdown("### 🤖 Agent Pipeline — Live")
        placeholders = {}
        for icon, name in agent_steps:
            placeholders[name] = st.empty()
            placeholders[name].markdown(f"⏳ **{icon} {name}** — waiting...")

        try:
            # Run agents manually for live UI updates
            result_state = {}

            # Agent 1
            placeholders['Agent 1: Prompt Refiner'].markdown("🔄 **🧠 Agent 1: Prompt Refiner** — refining your prompt...")
            from engine import AgentBlackboard
            bb = AgentBlackboard({
                'topic': raw_topic, 'niche': niche.lower(), 'platform': platform.lower(),
                'duration': duration, 'language': language, 'context': context
            })
            generator._agent_prompt_refiner(bb)
            placeholders['Agent 1: Prompt Refiner'].markdown("✅ **🧠 Agent 1: Prompt Refiner** — done!")

            # Agent 2
            placeholders['Agent 2: Researcher'].markdown("🔄 **🔍 Agent 2: Researcher** — searching the web via Gemini...")
            generator._agent_researcher(bb)
            placeholders['Agent 2: Researcher'].markdown("✅ **🔍 Agent 2: Researcher** — done!")

            # Agent 3
            placeholders['Agent 3: Trend Analyst'].markdown("🔄 **📊 Agent 3: Trend Analyst** — analyzing trends (reading research)...")
            generator._agent_trend_analyst(bb)
            placeholders['Agent 3: Trend Analyst'].markdown("✅ **📊 Agent 3: Trend Analyst** — done!")

            # Agent 4
            placeholders['Agent 4: Fact Checker'].markdown("🔄 **✅ Agent 4: Fact Checker** — verifying ALL agent outputs...")
            generator._agent_fact_checker(bb)
            placeholders['Agent 4: Fact Checker'].markdown("✅ **✅ Agent 4: Fact Checker** — done!")

            # Agent 5 v1
            placeholders['Agent 5: Script Writer (Draft v1)'].markdown("🔄 **✍️ Agent 5: Script Writer** — drafting v1 from all agents...")
            generator._agent_script_writer(bb, is_rewrite=False)
            placeholders['Agent 5: Script Writer (Draft v1)'].markdown("✅ **✍️ Agent 5: Script Writer (Draft v1)** — done!")

            # Agent 6
            placeholders['Agent 6: Audience Simulator'].markdown("🔄 **👥 Agent 6: Audience Simulator** — watching your script as a viewer...")
            generator._agent_audience_simulator(bb)
            placeholders['Agent 6: Audience Simulator'].markdown("✅ **👥 Agent 6: Audience Simulator** — done!")

            # Agent 5 v2 (rewrite)
            placeholders['Agent 5: Script Rewrite (Final v2)'].markdown("🔄 **✍️ Agent 5: Script Rewrite** — rewriting based on audience feedback...")
            generator._agent_script_writer(bb, is_rewrite=True)
            placeholders['Agent 5: Script Rewrite (Final v2)'].markdown("✅ **✍️ Agent 5: Script Rewrite (Final v2)** — done!")

            state = bb.get_full_state()
            st.success("🎉 All 6 agents completed + audience feedback rewrite!")
            st.markdown("---")

            # ════════════════════════════════════════════
            # AGENT OUTPUTS
            # ════════════════════════════════════════════
            st.markdown("### 🔎 Agent Outputs (Shared Blackboard)")

            with st.expander("🧠 Agent 1: Prompt Refiner", expanded=True):
                a1 = state['agents']['prompt_refiner']
                st.markdown(f"**Master Prompt:** {a1.get('master_prompt', '')}")
                st.markdown(f"**Angle:** {a1.get('content_angle', '')}")
                st.markdown(f"**Target Emotion:** {a1.get('target_emotion', '')} | **Audience:** {a1.get('target_audience', '')}")
                if a1.get('key_points'):
                    st.markdown("**Key Points:** " + ' • '.join(a1['key_points']))

            with st.expander("🔍 Agent 2: Researcher (Gemini Web Search)"):
                a2 = state['agents']['researcher']
                st.markdown(f"**Source:** {a2.get('source', '')}")
                st.markdown(a2.get('research_summary', 'No research available'))

            with st.expander("📊 Agent 3: Trend Analyst (reads Agent 1+2)"):
                a3 = state['agents']['trend_analyst']
                st.markdown(f"**Trending angle:** {a3.get('trending_angle', '')}")
                st.markdown(f"**Format:** {a3.get('recommended_format', '')} | **Style:** {a3.get('content_style', '')}")
                st.markdown(f"**Research Integration:** {a3.get('research_integration', '')}")
                if a3.get('viral_hooks'):
                    st.markdown("**Viral Hooks:**")
                    for i, h in enumerate(a3['viral_hooks'], 1):
                        st.markdown(f"  {i}. {h}")

            with st.expander("✅ Agent 4: Fact Checker (reads ALL)"):
                a4 = state['agents']['fact_checker']
                conf = a4.get('overall_confidence', 'unknown')
                score_cls = 'high' if conf == 'high' else ('med' if conf == 'medium' else 'low')
                st.markdown(f"**Confidence:** <span class='score-{score_cls}'>{conf.upper()}</span> | **Usability:** {a4.get('usability_score', '?')}/10", unsafe_allow_html=True)
                st.markdown(f"**Guidance for Script Writer:** {a4.get('script_writer_guidance', '')}")
                if a4.get('verified_facts'):
                    st.markdown("**Verified Facts:** " + ' • '.join([f"✅ {f}" for f in a4['verified_facts']]))
                if a4.get('flagged_claims'):
                    st.markdown("**Flagged:** " + ' • '.join([f"⚠️ {f}" for f in a4['flagged_claims']]))
                if a4.get('agent_contradictions') and len(a4['agent_contradictions']) > 0:
                    st.markdown("**Agent Contradictions:** " + ' • '.join(a4['agent_contradictions']))

            # ════════════════════════════════════════════
            # AUDIENCE SIMULATOR
            # ════════════════════════════════════════════
            st.markdown("---")
            st.markdown("### 👥 Audience Simulator Feedback")

            a6 = state['agents']['audience_simulator']
            m1, m2, m3, m4 = st.columns(4)
            vs = a6.get('virality_score', 0)
            hr = a6.get('hook_rating', 0)
            aus = a6.get('authenticity_score', 0)
            vs_cls = 'high' if vs >= 7 else ('med' if vs >= 5 else 'low')
            hr_cls = 'high' if hr >= 7 else ('med' if hr >= 5 else 'low')
            aus_cls = 'high' if aus >= 7 else ('med' if aus >= 5 else 'low')
            with m1:
                st.markdown(f"**Virality Score**")
                st.markdown(f"<span class='score-{vs_cls}'>{vs}/10</span>", unsafe_allow_html=True)
            with m2:
                st.markdown(f"**Hook Rating**")
                st.markdown(f"<span class='score-{hr_cls}'>{hr}/10</span>", unsafe_allow_html=True)
            with m3:
                st.markdown(f"**Authenticity**")
                st.markdown(f"<span class='score-{aus_cls}'>{aus}/10</span>", unsafe_allow_html=True)
            with m4:
                st.markdown(f"**Would Share?**")
                share = "✅ Yes" if a6.get('would_share') else "❌ No"
                st.markdown(f"**{share}**")

            st.markdown(f"**💬 First Reaction:** *\"{a6.get('first_reaction', '')}\"*")
            st.markdown(f"**✅ What Works:** {a6.get('what_works', '')}")
            st.markdown(f"**❌ Needs Fixing:** {a6.get('what_needs_fixing', '')}")
            st.markdown(f"**⚡ Attention Drops At:** {a6.get('attention_drop_point', '')}")
            st.markdown(f"**🔗 Shareability:** {a6.get('shareability', '')}")
            st.markdown(f"**💬 Comment Triggers:** {a6.get('comment_triggers', '')}")
            if a6.get('specific_rewrites'):
                st.markdown("**📝 Specific Rewrite Suggestions:**")
                for i, rw in enumerate(a6['specific_rewrites'], 1):
                    st.markdown(f"  {i}. {rw}")
            if a6.get('missing_element'):
                st.info(f"💡 **Missing Element (10x Potential):** {a6['missing_element']}")

            # ════════════════════════════════════════════
            # SCRIPT V1 vs V2 COMPARISON
            # ════════════════════════════════════════════
            st.markdown("---")
            st.markdown("### ✍️ Script: Draft v1 → Final v2 (After Audience Feedback)")

            v1 = state['agents'].get('script_v1', {})
            v2 = state['agents'].get('script_v2', {})

            def render_script(script, version_label, key_prefix):
                """Render a scene-based script with dialogue + visuals"""

                # ── Full Script Text (continuous spoken words) ──
                fst = script.get('full_script_text', '')
                if fst:
                    st.markdown("#### 📖 Complete Script — Just Read This")
                    st.text_area(
                        "Full spoken script", value=fst, height=150,
                        key=f"{key_prefix}_full", label_visibility="collapsed"
                    )
                    st.caption("👆 Copy this and read it on camera. Below is the scene-by-scene breakdown with visual cues.")

                hook = script.get('hook', {})

                # ── Hook ──
                st.markdown(f"#### 🪝 The Hook")
                if isinstance(hook, dict):
                    hc1, hc2 = st.columns([3, 2])
                    with hc1:
                        st.markdown(f"**⏱️ {hook.get('time', '0:00-0:03')}** — *{hook.get('tone', '')}*")
                        st.markdown(f"🎤 **Say:** \"{hook.get('dialogue', '')}\"")
                    with hc2:
                        st.markdown(f"🎬 **Show:** {hook.get('visual', '')}")
                else:
                    st.info(str(hook))

                # ── Scenes ──
                scenes = script.get('scenes', [])
                if scenes:
                    st.markdown("#### 📝 Scene-by-Scene Breakdown")
                    st.caption("🎤 Say = spoken words | 🎬 Show = what viewers see on screen")
                    for i, scene in enumerate(scenes, 1):
                        st.markdown(f"---")
                        sc1, sc2 = st.columns([3, 2])
                        with sc1:
                            st.markdown(f"**Scene {i}** — ⏱️ {scene.get('time', '')} — *{scene.get('tone', '')}*")
                            st.markdown(f"🎤 **Say:** \"{scene.get('dialogue', '')}\"")
                        with sc2:
                            st.markdown(f"🎬 **Show:** {scene.get('visual', '')}")
                else:
                    # Fallback for old format
                    mc = script.get('main_content', '')
                    if mc:
                        st.markdown("#### 📝 Script")
                        st.text_area("script", value=mc, height=200, key=f"{key_prefix}_script", label_visibility="collapsed")

                # ── CTA ──
                st.markdown("---")
                st.markdown("#### 📢 Call to Action")
                cta = script.get('cta', {})
                if isinstance(cta, dict):
                    cc1, cc2 = st.columns([3, 2])
                    with cc1:
                        st.markdown(f"**⏱️ {cta.get('time', 'End')}** — *{cta.get('tone', '')}*")
                        st.markdown(f"🎤 **Say:** \"{cta.get('dialogue', '')}\"")
                    with cc2:
                        st.markdown(f"🎬 **Show:** {cta.get('visual', '')}")
                else:
                    st.success(str(cta))

                # ── Caption + Hashtags ──
                ca, cb = st.columns(2)
                with ca:
                    st.markdown("#### ✍️ Caption")
                    st.code(script.get('caption', ''), language=None)
                with cb:
                    st.markdown("#### 🏷️ Hashtags")
                    ht = script.get('hashtags', [])
                    st.code(' '.join(ht) if isinstance(ht, list) else str(ht), language=None)

            tab1, tab2 = st.tabs(["📜 Final Script (v2 — After Rewrite)", "📝 Draft Script (v1 — Before Feedback)"])

            with tab1:
                render_script(v2, "v2", "v2")
            with tab2:
                render_script(v1, "v1", "v1")

            # Metadata
            st.markdown("---")
            mc = st.columns(4)
            with mc[0]:
                st.metric("⏰ Best Time", v2.get('best_posting_time', 'N/A'))
            with mc[1]:
                st.metric("🎵 Music", (v2.get('music_suggestion', '') or '')[:30])
            with mc[2]:
                st.metric("🖼️ Thumbnail", (v2.get('thumbnail_idea', '') or '')[:30])
            with mc[3]:
                st.metric("🤖 Agents Used", "6 + Rewrite")

            if v2.get('engagement_strategy'):
                st.markdown(f"**📈 Engagement Strategy:** {v2['engagement_strategy']}")

        except Exception as e:
            st.error(f"❌ Pipeline error: {str(e)}")
            import traceback
            st.code(traceback.format_exc())

st.markdown("---")
st.markdown(
    "<p style='text-align:center; color:#666; font-size:0.85rem;'>"
    "Bharat Creator AI — 6 Inter-Communicating Agents + Audience Feedback | Bedrock + Gemini | AI for Bharat 🇮🇳"
    "</p>", unsafe_allow_html=True
)
