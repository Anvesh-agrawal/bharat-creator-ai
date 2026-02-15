# script-generator/engine.py
# Inter-Communicating Multi-Agent Script Generator
# 6 Agents + Shared Blackboard + Audience Feedback Rewrite Loop

import boto3
import json
import os
from dotenv import load_dotenv
from typing import Dict, List, Optional, Callable

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), '..', '.env'))


class AgentBlackboard:
    """
    Shared communication layer between agents.
    Every agent reads the full blackboard and writes its output back.
    This enables inter-agent communication — each agent sees ALL prior outputs.
    """

    def __init__(self, user_input: Dict):
        self.data = {
            'user_input': user_input,
            'agents': {},
            'conversation': [],  # chronological log of agent interactions
        }

    def write(self, agent_name: str, output: Dict):
        """Agent writes its output to the blackboard"""
        self.data['agents'][agent_name] = output
        self.data['conversation'].append({
            'agent': agent_name,
            'output_summary': self._summarize(output),
        })

    def read_all(self) -> str:
        """Get a formatted summary of ALL agent outputs for context injection"""
        sections = []
        for agent, output in self.data['agents'].items():
            sections.append(f"═══ {agent.upper()} ═══\n{json.dumps(output, indent=2, default=str)}")
        return '\n\n'.join(sections) if sections else 'No agent outputs yet.'

    def read_agent(self, agent_name: str) -> Optional[Dict]:
        """Read a specific agent's output"""
        return self.data['agents'].get(agent_name)

    def get_user_input(self) -> Dict:
        return self.data['user_input']

    def get_full_state(self) -> Dict:
        return self.data

    def _summarize(self, output: Dict) -> str:
        """Create a brief summary of agent output for the conversation log"""
        if isinstance(output, dict):
            keys = list(output.keys())[:3]
            return f"Keys: {', '.join(keys)}"
        return str(output)[:100]


class MultiAgentScriptGenerator:
    """
    6-Agent Inter-Communicating Script Generator with Audience Feedback Loop.

    Architecture:
        Shared Blackboard — all agents read/write to a central context
        Agent 1 (Prompt Refiner)   → Vague prompt → master prompt
        Agent 2 (Researcher)       → Web research via Gemini (reads blackboard)
        Agent 3 (Trend Analyst)    → Niche trends (reads research + blackboard)
        Agent 4 (Fact Checker)     → Validates ALL findings (reads full blackboard)
        Agent 5 (Script Writer)    → Draft script v1 from ALL agents
        Agent 6 (Audience Sim)     → Simulates viewer, rates & critiques script
        Agent 5 (Round 2)          → Rewrites script using audience feedback
    """

    TRENDS_DATA = {
        'food': {
            'trending_topics': ['Indian street food ASMR', 'regional thali challenges', 'hidden gem dhabas',
                'homemade recipes with a twist', 'food festivals across India', 'midnight cravings'],
            'hashtags': ['#streetfood', '#indianfood', '#foodie', '#foodreels', '#desikhana', '#foodblogger'],
            'optimal_format': 'Reels 15-30s with sizzling audio', 'best_time': '7-9 PM IST',
            'engagement_tip': 'Start with a sizzling close-up. Reveal final dish within 3 seconds.',
        },
        'tech': {
            'trending_topics': ['AI tools nobody talks about', 'coding tutorials', 'gadgets under ₹5000',
                'tech career tips', 'productivity hacks', 'open source projects'],
            'hashtags': ['#coding', '#tech', '#ai', '#learntocode', '#devlife', '#techreels'],
            'optimal_format': 'Carousel or 60-sec screen recording', 'best_time': '9-11 AM IST',
            'engagement_tip': 'Problem-solution hook in first 2 sec. Show real screen recordings.',
        },
        'fitness': {
            'trending_topics': ['home workouts no equipment', 'Indian diet plans', 'transformation stories',
                'yoga for beginners', 'desi bodybuilding', 'mental health awareness'],
            'hashtags': ['#fitness', '#homeworkout', '#wellness', '#fitindia', '#yoga', '#transformation'],
            'optimal_format': '15-45 sec transformation clip', 'best_time': '6-8 AM IST',
            'engagement_tip': 'Before/after hook. Use motivational music.',
        },
        'education': {
            'trending_topics': ['study hacks for board exams', 'competitive exam tips', 'skill-based learning',
                'career guidance after 12th', 'free online courses', 'memory techniques'],
            'hashtags': ['#education', '#studytips', '#learning', '#students', '#examprep', '#edutok'],
            'optimal_format': 'Carousel or 60-sec explainer', 'best_time': '4-6 PM IST',
            'engagement_tip': 'Start with a relatable student problem.',
        },
        'business': {
            'trending_topics': ['startup stories from India', 'side hustles for students', 'digital marketing',
                'entrepreneurship lessons', 'freelancing in India', 'personal branding'],
            'hashtags': ['#business', '#startup', '#entrepreneur', '#sidehustle', '#hustle', '#growthmindset'],
            'optimal_format': '30-60 sec talking head with text overlay', 'best_time': '10 AM-12 PM IST',
            'engagement_tip': 'Share specific numbers and results.',
        },
        'entertainment': {
            'trending_topics': ['Bollywood memes', 'regional movie reviews', 'celebrity gossip',
                'stand-up comedy clips', 'behind the scenes', 'trending dialogues'],
            'hashtags': ['#bollywood', '#entertainment', '#memes', '#comedy', '#trending', '#viral'],
            'optimal_format': '15-30 sec meme or sketch', 'best_time': '8-11 PM IST',
            'engagement_tip': 'Use trending audio. Relatable humor wins.',
        },
        'lifestyle': {
            'trending_topics': ['morning routines', 'room makeovers on budget', 'travel vlogs India',
                'skincare routines', 'aesthetic daily life', 'minimalism in India'],
            'hashtags': ['#lifestyle', '#aesthetic', '#dailyroutine', '#travelindia', '#skincare', '#vlog'],
            'optimal_format': '30-60 sec aesthetic montage', 'best_time': '12-2 PM / 7-9 PM IST',
            'engagement_tip': 'Aesthetics matter — good lighting, smooth transitions.',
        },
    }

    PLATFORM_SPECS = {
        'instagram': {
            'optimal_caption': '125-150 chars', 'hashtag_count': '8-12',
            'video_length': '15-60s Reels', 'tone': 'casual, emoji-friendly, Gen-Z slang ok',
            'content_types': ['Reels', 'Carousel', 'Stories'],
        },
        'youtube': {
            'optimal_caption': '200-300 chars', 'hashtag_count': '3-5',
            'video_length': '8-15 min or 30-60s Shorts', 'tone': 'informative, conversational',
            'content_types': ['Shorts', 'Long-form', 'Live'],
        },
        'linkedin': {
            'optimal_caption': '150-200 chars', 'hashtag_count': '3-5',
            'video_length': '30-90s', 'tone': 'professional, value-driven',
            'content_types': ['Post', 'Article', 'Carousel', 'Video'],
        },
        'twitter': {
            'optimal_caption': '200-280 chars', 'hashtag_count': '1-2',
            'video_length': '15-45s', 'tone': 'punchy, hot-take energy',
            'content_types': ['Tweet', 'Thread', 'Video Tweet'],
        },
    }

    def __init__(self):
        self.bedrock = boto3.client(
            'bedrock-runtime',
            region_name=os.getenv('AWS_BEDROCK_REGION', 'us-east-1')
        )
        self.model_id = os.getenv('BEDROCK_MODEL_CLAUDE', 'us.amazon.nova-pro-v1:0')

        gemini_key = os.getenv('GEMINI_API_KEY')
        self.gemini_client = None
        if gemini_key:
            from google import genai
            self.gemini_client = genai.Client(api_key=gemini_key)

    # ── LLM Calls ──

    def _call_bedrock(self, prompt: str, max_tokens: int = 2048) -> str:
        response = self.bedrock.converse(
            modelId=self.model_id,
            messages=[{"role": "user", "content": [{"text": prompt}]}],
            inferenceConfig={"maxTokens": max_tokens, "temperature": 0.7}
        )
        return response['output']['message']['content'][0]['text']

    def _call_gemini(self, prompt: str) -> str:
        if not self.gemini_client:
            return "Research unavailable — Gemini API key not configured."
        try:
            from google.genai import types
            response = self.gemini_client.models.generate_content(
                model='gemini-2.0-flash',
                contents=prompt,
                config=types.GenerateContentConfig(
                    tools=[types.Tool(google_search=types.GoogleSearch())],
                )
            )
            return response.text.strip()
        except Exception as e:
            print(f"⚠️ Gemini error: {e}")
            return f"Research error: {str(e)}"

    def _parse_json(self, text: str) -> Dict:
        if '```json' in text:
            text = text.split('```json')[1].split('```')[0].strip()
        elif '```' in text:
            text = text.split('```')[1].split('```')[0].strip()
        return json.loads(text)

    # ══════════════════════════════════════════════════════════
    # AGENT 1: PROMPT REFINER
    # ══════════════════════════════════════════════════════════
    def _agent_prompt_refiner(self, bb: AgentBlackboard) -> Dict:
        ui = bb.get_user_input()
        prompt = f"""You are AGENT 1: PROMPT REFINER. Transform a vague content idea into a razor-sharp creative brief.

USER INPUT: "{ui['topic']}"
Niche: {ui['niche']} | Platform: {ui['platform']} | Duration: {ui['duration']} | Language: {ui['language']}
{f"Creator notes: {ui.get('context', '')}" if ui.get('context') else ''}

Transform this into a detailed, specific creative brief. Think about: What's the unique angle?
What specific points should be covered? What emotion should this evoke?

OUTPUT ONLY VALID JSON (no markdown fences):
{{
  "master_prompt": "Detailed, specific version with clear angle (2-3 sentences)",
  "content_angle": "The unique perspective/hook",
  "key_points": ["3-5 specific points to cover"],
  "target_emotion": "Primary emotion (curiosity, FOMO, excitement, etc.)",
  "hook_direction": "Direction for the opening hook",
  "target_audience": "Specific audience segment",
  "research_queries": ["2-3 things to research"]
}}"""
        result = self._parse_json(self._call_bedrock(prompt))
        bb.write('prompt_refiner', result)
        return result

    # ══════════════════════════════════════════════════════════
    # AGENT 2: RESEARCHER (Gemini + Web Search)
    # ══════════════════════════════════════════════════════════
    def _agent_researcher(self, bb: AgentBlackboard) -> Dict:
        refiner = bb.read_agent('prompt_refiner')
        queries = refiner.get('research_queries', [refiner.get('master_prompt', '')])

        prompt = f"""Research this topic for a viral social media script targeted at Indian audiences:

TOPIC: {refiner.get('master_prompt', '')}
ANGLE: {refiner.get('content_angle', '')}
TARGET AUDIENCE: {refiner.get('target_audience', '')}

RESEARCH AREAS:
{chr(10).join(f'- {q}' for q in queries)}

Provide:
1. 3-5 specific FACTS or STATISTICS (with dates if possible)
2. Recent news/developments (last 6 months)
3. Popular opinions or debates in India on this topic
4. 2-3 real examples, case studies, or names to reference

Keep factual, specific, concise. Max 300 words. Focus on what an Indian audience finds interesting."""

        research_text = self._call_gemini(prompt)
        result = {
            'research_summary': research_text,
            'queries_used': queries,
            'source': 'Gemini Web Search'
        }
        bb.write('researcher', result)
        return result

    # ══════════════════════════════════════════════════════════
    # AGENT 3: TREND ANALYST (reads research from blackboard)
    # ══════════════════════════════════════════════════════════
    def _agent_trend_analyst(self, bb: AgentBlackboard) -> Dict:
        ui = bb.get_user_input()
        refiner = bb.read_agent('prompt_refiner')
        researcher = bb.read_agent('researcher')
        trends = self.TRENDS_DATA.get(ui['niche'].lower(), self.TRENDS_DATA['food'])
        pspec = self.PLATFORM_SPECS.get(ui['platform'].lower(), self.PLATFORM_SPECS['instagram'])

        prompt = f"""You are AGENT 3: TREND ANALYST. You specialize in Indian social media virality patterns.

You have access to outputs from previous agents:

═══ FROM AGENT 1 (PROMPT REFINER) ═══
Master Prompt: {refiner.get('master_prompt', '')}
Content Angle: {refiner.get('content_angle', '')}
Target Audience: {refiner.get('target_audience', '')}

═══ FROM AGENT 2 (RESEARCHER) ═══
{researcher.get('research_summary', 'No research yet')[:500]}

═══ KNOWN NICHE TRENDS ({ui['niche'].upper()}) ═══
Trending: {', '.join(trends['trending_topics'])}
Hashtags: {', '.join(trends['hashtags'])}
Format: {trends['optimal_format']} | Best time: {trends['best_time']}
Tip: {trends['engagement_tip']}

═══ PLATFORM ({ui['platform'].upper()}) ═══
Video: {pspec['video_length']} | Tone: {pspec['tone']} | Types: {', '.join(pspec['content_types'])}

YOUR JOB: Using the research findings AND niche data, analyze how to position this content for maximum virality. Consider what the researcher found and build on it.

OUTPUT ONLY VALID JSON (no markdown fences):
{{
  "trending_angle": "How to ride current trends with this topic",
  "recommended_format": "Best format for this content",
  "hashtags": ["10-12 optimized hashtags"],
  "best_posting_time": "Recommended time with reasoning",
  "content_style": "Style guidelines (transitions, music, pacing)",
  "viral_hooks": ["3 potential viral hooks for the first 3 seconds"],
  "engagement_strategy": "Post-publish engagement tactics",
  "research_integration": "How to weave the research findings into the content naturally"
}}"""
        result = self._parse_json(self._call_bedrock(prompt))
        bb.write('trend_analyst', result)
        return result

    # ══════════════════════════════════════════════════════════
    # AGENT 4: FACT CHECKER (reads full blackboard)
    # ══════════════════════════════════════════════════════════
    def _agent_fact_checker(self, bb: AgentBlackboard) -> Dict:
        all_context = bb.read_all()

        prompt = f"""You are AGENT 4: FACT CHECKER. You review ALL outputs from previous agents to ensure accuracy.

YOUR JOB: Review all agent outputs, identify inaccuracies, and provide a reliability assessment.

═══ ALL AGENT OUTPUTS SO FAR ═══
{all_context}

TASKS:
1. Cross-reference claims from the Researcher and Trend Analyst
2. Flag any claims that seem inaccurate, outdated, or unverifiable
3. Rate overall reliability
4. Identify the STRONGEST usable facts
5. Note any contradictions between agents
6. Provide guidance to the Script Writer on what to use safely

OUTPUT ONLY VALID JSON (no markdown fences):
{{
  "overall_confidence": "high/medium/low",
  "verified_facts": ["facts safe to use in the script"],
  "flagged_claims": ["claims that need softening or removal"],
  "agent_contradictions": ["any contradictions between agents, or empty list"],
  "corrections": ["safer alternative phrasings"],
  "usability_score": 8,
  "script_writer_guidance": "Specific guidance for Agent 5 on how to use all this data safely and effectively"
}}"""
        result = self._parse_json(self._call_bedrock(prompt))
        bb.write('fact_checker', result)
        return result

    # ══════════════════════════════════════════════════════════
    # AGENT 5: SCRIPT WRITER (reads full blackboard)
    # ══════════════════════════════════════════════════════════
    def _agent_script_writer(self, bb: AgentBlackboard, is_rewrite: bool = False) -> Dict:
        ui = bb.get_user_input()
        all_context = bb.read_all()

        audience_feedback_section = ""
        if is_rewrite:
            audience = bb.read_agent('audience_simulator')
            audience_feedback_section = f"""

═══ CRITICAL: AUDIENCE SIMULATOR FEEDBACK ═══
This is your REWRITE round. The audience simulator has reviewed your draft and provided feedback.
You MUST address every piece of feedback below:

Virality Score: {audience.get('virality_score', 'N/A')}/10
Hook Rating: {audience.get('hook_rating', 'N/A')}/10

WHAT WORKS: {audience.get('what_works', '')}
WHAT NEEDS FIXING: {audience.get('what_needs_fixing', '')}
WHERE ATTENTION DROPS: {audience.get('attention_drop_point', '')}
SPECIFIC REWRITES: {json.dumps(audience.get('specific_rewrites', []))}
SHAREABILITY FEEDBACK: {audience.get('shareability', '')}
COMMENT TRIGGERS: {audience.get('comment_triggers', '')}

REWRITE RULES:
- Fix EVERY issue the audience simulator raised
- Keep what the audience said works
- Make the hook stronger based on their rating
- Address the attention drop point specifically
- Add the comment triggers they suggested
"""

        round_label = "REWRITE (Round 2)" if is_rewrite else "DRAFT (Round 1)"

        lang = ui['language']

        # Build language enforcement block
        lang_block = ""
        if lang.lower() in ['hinglish', 'hindi']:
            lang_block = f"""
═══ LANGUAGE: {lang.upper()} — MANDATORY ═══
ALL dialogue MUST be written in {lang}. This is NON-NEGOTIABLE.
DO NOT write dialogue in English. The creator will speak in {lang}.

{"HINGLISH EXAMPLE (mix of Hindi + English naturally):" if lang.lower() == "hinglish" else "HINDI EXAMPLE:"}
{"- 'Bhai, yeh 5 AI tools tere college life ko completely change kar denge!'" if lang.lower() == "hinglish" else "- 'भाई, ये 5 AI टूल्स तुम्हारी कॉलेज लाइफ बदल देंगे!'"}
{"- 'First tool hai Notion AI — notes banana itna easy kabhi nahi tha!'" if lang.lower() == "hinglish" else "- 'पहला टूल है Notion AI — नोट्स बनाना इतना आसान कभी नहीं था!'"}
{"- 'Aur last mein ek tool hai jo tere assignments ko 10x better karega'" if lang.lower() == "hinglish" else "- 'और आखिर में एक टूल है जो तुम्हारे assignments को 10 गुना बेहतर बनाएगा'"}

Write ALL dialogue in this exact style. English words for tech terms are fine, but the sentence structure and flow must be in {lang}.
"""
        elif lang.lower() != 'english':
            lang_block = f"""
═══ LANGUAGE: {lang.upper()} — MANDATORY ═══
ALL dialogue MUST be written in {lang}. This is NON-NEGOTIABLE.
DO NOT write dialogue in English. Write naturally in {lang} as a native speaker would talk.
English words for tech terms (AI, app, tool, etc.) are acceptable, but sentences must be in {lang}.
"""

        prompt = f"""You are AGENT 5: SCRIPT WRITER — {round_label}
You write ACTUAL SPOKEN SCRIPTS — the real words a creator will say on camera.

═══ ALL AGENT OUTPUTS ═══
{all_context}
{audience_feedback_section}

═══ REQUIREMENTS ═══
Platform: {ui['platform']} | Duration: {ui['duration']} | Language: {lang}
{lang_block}

═══ WHAT A GOOD SCRIPT LOOKS LIKE ═══
A proper script has the EXACT WORDS to speak, not just [TIMESTAMP] [VISUAL] markers.
BAD (just labels):  "[TIMESTAMP: 0:03-0:08] Tool 1: AI note-taking app [VISUAL: screen recording]"
GOOD (actual dialogue): "Pehla tool hai Notion AI — bhai iske notes feature se mera GPA literally 2 grade badhh gaya!"

The "dialogue" field = SPOKEN WORDS. What the creator reads and says on camera. Full sentences. Natural speech.
The "visual" field = what viewers SEE on screen (b-roll, text overlay, camera angle).
These are SEPARATE. Do not mix them.

═══ ABSOLUTE RULES ═══
1. DIALOGUE must be REAL SPOKEN SENTENCES in {lang} — not descriptions, not labels, not timestamps
2. Write 4-6 scenes that cover the full {ui['duration']} duration
3. Use VERIFIED facts only (follow Agent 4's guidance)
4. Write the hook as a question, shocking stat, or bold claim that stops scrolling
5. Every second counts — zero filler, no generic intros ("hey guys welcome back")
6. CTA must be specific ("comment neeche apna favorite tool" not just "follow karo")
{"7. THIS IS A REWRITE — fix every issue the audience simulator raised" if is_rewrite else ""}

OUTPUT FORMAT — VALID JSON ONLY (no markdown fences, no code blocks):
{{
  "hook": {{
    "time": "0:00 - 0:03",
    "dialogue": "The exact {lang} words to say out loud — the scroll-stopping opener",
    "visual": "What should be shown on screen (camera angle, text overlay, b-roll)",
    "tone": "Delivery style (excited, shocked, whispering, fast-paced, etc.)"
  }},
  "scenes": [
    {{
      "time": "0:03 - 0:08",
      "dialogue": "Full spoken sentences in {lang}. This is what the creator reads and says.",
      "visual": "Camera angle, on-screen text, b-roll, or action",
      "tone": "Delivery style"
    }},
    {{
      "time": "0:08 - 0:15",
      "dialogue": "Next spoken lines in {lang}...",
      "visual": "Visual direction...",
      "tone": "Delivery style..."
    }}
  ],
  "cta": {{
    "time": "last 3-5 seconds",
    "dialogue": "Exact {lang} words for the call to action",
    "visual": "What to show (follow button, comment prompt, etc.)",
    "tone": "Delivery style"
  }},
  "full_script_text": "The complete script as one continuous paragraph in {lang} — everything the creator says from start to finish, no visual cues, just the spoken words",
  "caption": "Engaging {lang} caption with a question to boost comments",
  "hashtags": ["optimized", "hashtags"],
  "best_posting_time": "Recommended time",
  "thumbnail_idea": "Thumbnail description",
  "music_suggestion": "Music recommendation",
  "engagement_strategy": "Post-publish engagement plan"
}}"""
        result = self._parse_json(self._call_bedrock(prompt, max_tokens=3000))
        key = 'script_v2' if is_rewrite else 'script_v1'
        bb.write(key, result)
        return result

    # ══════════════════════════════════════════════════════════
    # AGENT 6: AUDIENCE SIMULATOR (reads draft script)
    # ══════════════════════════════════════════════════════════
    def _agent_audience_simulator(self, bb: AgentBlackboard) -> Dict:
        ui = bb.get_user_input()
        script_v1 = bb.read_agent('script_v1')
        refiner = bb.read_agent('prompt_refiner')

        prompt = f"""You are AGENT 6: AUDIENCE SIMULATOR.
You are simulating a real {ui['platform'].title()} user from India who belongs to the target audience.

TARGET AUDIENCE: {refiner.get('target_audience', 'Young Indian social media users')}
TARGET EMOTION: {refiner.get('target_emotion', 'curiosity')}
PLATFORM: {ui['platform'].title()}

You are scrolling your feed and this content appears. React HONESTLY as a real viewer would.

═══ THE SCRIPT TO EVALUATE ═══
HOOK ({script_v1.get('hook', {}).get('time', '0:00-0:03') if isinstance(script_v1.get('hook'), dict) else '0:00-0:03'}):
Dialogue: "{script_v1.get('hook', {}).get('dialogue', str(script_v1.get('hook', ''))) if isinstance(script_v1.get('hook'), dict) else script_v1.get('hook', '')}"
Visual: {script_v1.get('hook', {}).get('visual', '') if isinstance(script_v1.get('hook'), dict) else ''}

SCENES:
{chr(10).join([f"Scene {i+1} ({s.get('time', '')}): \"{s.get('dialogue', '')}\" | Visual: {s.get('visual', '')} | Tone: {s.get('tone', '')}" for i, s in enumerate(script_v1.get('scenes', []))]) if script_v1.get('scenes') else script_v1.get('main_content', '')}

CTA ({script_v1.get('cta', {}).get('time', 'end') if isinstance(script_v1.get('cta'), dict) else 'end'}):
Dialogue: "{script_v1.get('cta', {}).get('dialogue', str(script_v1.get('cta', ''))) if isinstance(script_v1.get('cta'), dict) else script_v1.get('cta', '')}"

CAPTION: {script_v1.get('caption', '')}

═══ EVALUATE AS A REAL VIEWER ═══
Think about:
- Would the hook make you STOP scrolling? Why or why not?
- At what point would you lose interest and swipe away?
- Would you share this with a friend? Save it? Comment?
- Does it feel authentic or like AI-generated content?
- What would make you engage MORE?

OUTPUT ONLY VALID JSON (no markdown fences):
{{
  "virality_score": 7,
  "hook_rating": 8,
  "first_reaction": "Your gut reaction in 1 sentence as the target audience member",
  "would_stop_scrolling": true,
  "what_works": "What genuinely works and should be kept (be specific)",
  "what_needs_fixing": "What falls flat or feels off (be brutally honest)",
  "attention_drop_point": "The EXACT moment attention would drop and why",
  "would_share": false,
  "shareability": "Why you would/wouldn't share, and what would change your mind",
  "would_comment": false,
  "comment_triggers": "What specific elements would make you comment, and suggestions to add them",
  "authenticity_score": 7,
  "authenticity_note": "Does this feel real or AI-generated? What gives it away?",
  "specific_rewrites": [
    "Specific suggestion 1 — with exact replacement text",
    "Specific suggestion 2 — with exact replacement text",
    "Specific suggestion 3 — with exact replacement text"
  ],
  "missing_element": "One thing that would 10x the engagement if added"
}}"""
        result = self._parse_json(self._call_bedrock(prompt, max_tokens=2048))
        bb.write('audience_simulator', result)
        return result

    # ══════════════════════════════════════════════════════════
    # ORCHESTRATOR — Full pipeline with feedback loop
    # ══════════════════════════════════════════════════════════
    def generate_script(
        self,
        topic: str,
        niche: str,
        platform: str = 'instagram',
        duration: str = '30 seconds',
        language: str = 'English',
        additional_context: str = '',
        progress_callback: Optional[Callable] = None
    ) -> Dict:
        """
        Run the full 6-agent pipeline with audience feedback rewrite loop.
        Returns the complete blackboard state including both script rounds.
        """
        def update(agent, status, data=None):
            if progress_callback:
                progress_callback(agent, status, data)

        # Initialize blackboard with user input
        bb = AgentBlackboard({
            'topic': topic, 'niche': niche, 'platform': platform,
            'duration': duration, 'language': language, 'context': additional_context
        })

        # ── Round 1: All agents build context ──

        update('🧠 Agent 1: Prompt Refiner', 'running')
        self._agent_prompt_refiner(bb)
        update('🧠 Agent 1: Prompt Refiner', 'done', bb.read_agent('prompt_refiner'))

        update('🔍 Agent 2: Researcher', 'running')
        self._agent_researcher(bb)
        update('🔍 Agent 2: Researcher', 'done', bb.read_agent('researcher'))

        update('📊 Agent 3: Trend Analyst', 'running')
        self._agent_trend_analyst(bb)
        update('📊 Agent 3: Trend Analyst', 'done', bb.read_agent('trend_analyst'))

        update('✅ Agent 4: Fact Checker', 'running')
        self._agent_fact_checker(bb)
        update('✅ Agent 4: Fact Checker', 'done', bb.read_agent('fact_checker'))

        update('✍️ Agent 5: Script Writer (Draft v1)', 'running')
        self._agent_script_writer(bb, is_rewrite=False)
        update('✍️ Agent 5: Script Writer (Draft v1)', 'done', bb.read_agent('script_v1'))

        # ── Audience Feedback Loop ──

        update('👥 Agent 6: Audience Simulator', 'running')
        self._agent_audience_simulator(bb)
        update('👥 Agent 6: Audience Simulator', 'done', bb.read_agent('audience_simulator'))

        # ── Round 2: Rewrite with audience feedback ──

        update('✍️ Agent 5: Script Rewrite (Final v2)', 'running')
        self._agent_script_writer(bb, is_rewrite=True)
        update('✍️ Agent 5: Script Rewrite (Final v2)', 'done', bb.read_agent('script_v2'))

        return bb.get_full_state()

    # ── Utility ──
    def get_available_niches(self) -> List[str]:
        return list(self.TRENDS_DATA.keys())

    def get_available_platforms(self) -> List[str]:
        return list(self.PLATFORM_SPECS.keys())

    def get_niche_info(self, niche: str) -> Optional[Dict]:
        return self.TRENDS_DATA.get(niche.lower())

    def get_platform_info(self, platform: str) -> Optional[Dict]:
        return self.PLATFORM_SPECS.get(platform.lower())
