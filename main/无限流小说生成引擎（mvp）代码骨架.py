# ─────────────────────────────────────────────────────────────────────────────
# Project: InfiniteFlow Novel Engine (MVP)
# Single-file scaffold for canvas. Split into modules by markers if exporting.
# Requires: Python 3.10+
# Quickstart:
#   pip install fastapi uvicorn pydantic python-dotenv
#   uvicorn app:app --reload
# API:
#   POST /generate  -> 生成下一章
#   POST /choose    -> 在上一事件的 choices 中做选择（若有）
#   GET  /state/{session_id} -> 查看会话状态
# ─────────────────────────────────────────────────────────────────────────────

from __future__ import annotations
from typing import List, Dict, Optional, Any, Literal
from dataclasses import dataclass, field
from pydantic import BaseModel
from fastapi import FastAPI, HTTPException
import hashlib, json, random, time

# ============================ models.py ======================================
class Trait(BaseModel):
    name: str
    lvl: int

class Skill(BaseModel):
    name: str
    lvl: int

class Item(BaseModel):
    item: str
    qty: int = 1

class Character(BaseModel):
    id: str
    name: str
    persona: str
    goals: List[str] = []
    traits: Dict[str, int] = {}
    skills: List[Skill] = []
    inventory: List[Item] = []
    taboos: List[str] = []
    style_tags: List[str] = []
    memory_keys: List[str] = []

class Faction(BaseModel):
    name: str
    goal: str
    style: str

class WorldTemplate(BaseModel):
    world_id: str
    title: str
    premise: str
    hard_rules: List[str]
    soft_motifs: List[str] = []
    factions: List[Faction] = []
    starter_hooks: List[str] = []

class ChoiceEffect(BaseModel):
    traits: Dict[str, str] | None = None  # e.g., {"果敢": "+1"}
    risk: Optional[str] = None            # e.g., "+2"
    reputation: Dict[str, str] | None = None
    unlock: Optional[str] = None

class Choice(BaseModel):
    id: str
    desc: str
    effects: ChoiceEffect

class EventTemplate(BaseModel):
    event_id: str
    preconditions: Dict[str, Any]
    beats: List[Dict[str, str]]
    choices: List[Choice] = []
    fail_forward: Optional[str] = None

class SessionState(BaseModel):
    session_id: str
    chapter: int
    current_world: str
    arc: str
    flags: List[str] = []
    recent_events: List[str] = []
    pending_hooks: List[str] = []
    rng_seed: int = 0
    last_choices: List[Choice] = []  # 上一章可供选择的列表

class PlanJSON(BaseModel):
    beats: List[Dict[str, Any]]
    conflicts: List[str]
    foreshadow: List[str]
    checklist_rules: List[str]

class TextPack(BaseModel):
    chapter_text: str
    recap_100: str
    hooks: List[str]
    memory_delta: List[str]

# ============================ store.py =======================================
class InMemoryStore:
    def __init__(self):
        self.sessions: Dict[str, SessionState] = {}
        self.characters: Dict[str, Character] = {}
        self.worlds: Dict[str, WorldTemplate] = {}
        self.events: Dict[str, EventTemplate] = {}
        self.plot_ledgers: Dict[str, Dict[str, str]] = {}  # session_id -> {hook: status}

STORE = InMemoryStore()

# ============================ templates.py ===================================
# 示例世界与事件模板（可扩展/替换为数据库）
STORE.worlds["w_cyber_noir"] = WorldTemplate(
    world_id="w_cyber_noir",
    title="雾城·赛博黑夜",
    premise="巨型财阀统治、街头义体横行、执法AI监控",
    hard_rules=[
        "AI名为AegisNet，不能被随意黑入",
        "能源稀缺，高功耗设备使用有代价",
        "无论成功或失败，故事必须向前推进（fail-forward）",
    ],
    soft_motifs=["雨夜霓虹", "信息不对称", "交易即风险"],
    factions=[
        Faction(name="寒鸦帮", goal="走私义体", style="快狠脏"),
        Faction(name="雾城警备处", goal="维稳", style="程序优先"),
    ],
    starter_hooks=[
        "收到匿名芯片，内含AegisNet黑名单片段",
        "队友失踪，只留下一段加密呼救",
    ],
)

STORE.events["e_interrogation_rain"] = EventTemplate(
    event_id="e_interrogation_rain",
    preconditions={"world_id": "w_cyber_noir", "min_chapter": 1, "required_tags": ["雨夜霓虹"]},
    beats=[
        {"type": "setup", "goal": "营造压迫感与时间限制"},
        {"type": "turn", "goal": "出现反转证据"},
        {"type": "crisis", "goal": "必须在道德/利益间二选一"},
    ],
    choices=[
        Choice(id="A", desc="强硬逼问", effects=ChoiceEffect(traits={"果敢": "+1"}, risk="+2", reputation={"police": "-1"})),
        Choice(id="B", desc="以理服人", effects=ChoiceEffect(traits={"共情": "+1"}, risk="+1", unlock="线索#D-17")),
    ],
    fail_forward="若检定失败，获得‘灰色情报’且引入更强敌对关注",
)

STORE.events["e_midnight_chase"] = EventTemplate(
    event_id="e_midnight_chase",
    preconditions={"world_id": "w_cyber_noir", "min_chapter": 1},
    beats=[
        {"type": "setup", "goal": "夜色追逐，摩托与无人机"},
        {"type": "turn", "goal": "目标突然分叉，出现诱饵"},
        {"type": "crisis", "goal": "能量不足，必须取舍"},
    ],
    choices=[
        Choice(id="C", desc="追主目标", effects=ChoiceEffect(risk="+2")),
        Choice(id="D", desc="抓诱饵以换情报", effects=ChoiceEffect(unlock="情报#X-9", risk="+1")),
    ],
)

# ============================ llm.py (mock) ==================================
class LLMProvider:
    def plan(self, character: Character, world: WorldTemplate, session: SessionState, templates: List[EventTemplate]) -> PlanJSON:
        # 轻量 mock：基于模板和规则生成结构化 JSON
        chosen = templates[0] if templates else None
        beats = chosen.beats if chosen else [{"type":"setup","goal":"制造悬念"}]
        return PlanJSON(
            beats=beats,
            conflicts=["能源不足", "警方监察"],
            foreshadow=["匿名芯片背后有人操控"],
            checklist_rules=world.hard_rules[:3]
        )

    def write(self, plan: PlanJSON, character: Character, world: WorldTemplate, session: SessionState) -> TextPack:
        # 轻量 mock：拼接出一段可读文本（真实实现接大模型）
        text = [f"【第{session.chapter}章】{world.title} · 雨夜"]
        text.append(f"主角{character.name}在霓虹巷口止步，能量读数在红区闪烁。")
        for b in plan.beats:
            text.append(f"[{b['type']}] {b['goal']}")
        text.append("他想起‘AegisNet不可被随意黑入’，于是改变方案：用代价换时间。")
        recap = "能量告急之际，线索初现，风险上升。"
        hooks = ["48小时后的匿名交易", "黑名单片段来源未明"]
        memory_delta = ["与警备处发生轻度对抗", "获得灰色情报"]
        return TextPack(chapter_text="\n".join(text), recap_100=recap, hooks=hooks, memory_delta=memory_delta)

LLM = LLMProvider()

# ============================ constraint.py ==================================
class ConstraintGuard:
    @staticmethod
    def enforce_character_consistency(character: Character, text: str) -> None:
        # 简化：若文本出现明显违禁词，报错（真实实现做更细规则）
        for taboo in character.taboos:
            if taboo in text:
                raise ValueError(f"违反角色禁忌: {taboo}")

    @staticmethod
    def enforce_world_rules(world: WorldTemplate, text: str) -> None:
        # 示例：如果文本声称“轻松黑入AegisNet”，则警告（这里简单正则/包含检测）
        if "轻松黑入AegisNet" in text:
            raise ValueError("违反世界硬规则：AegisNet不可被随意黑入")

# ============================ scoring.py =====================================
class RuleScorer:
    METRICS = ["信息差显性度", "冲突升级", "角色能动性", "代价与后果", "悬念强度"]

    @staticmethod
    def score(text: str) -> int:
        # 极简规则：依据关键字给分
        s = 0
        if "能量" in text: s += 2
        if "对抗" in text or "追逐" in text: s += 2
        if "代价" in text: s += 2
        if "悬念" in text or "未明" in text: s += 2
        return min(s, 10)

# ============================ resolver.py ====================================
class Resolver:
    @staticmethod
    def apply_choice(session: SessionState, choice_id: str) -> Dict[str, Any]:
        c = next((c for c in session.last_choices if c.id == choice_id), None)
        if not c:
            raise HTTPException(status_code=400, detail="无效的选择ID或当前无可选项")
        # 更新 flags 简化表示
        effects = c.effects.dict()
        session.flags.append(f"choice::{choice_id}")
        return effects

    @staticmethod
    def resolve_after_write(session: SessionState, plan: PlanJSON, text: TextPack, chosen_event: Optional[EventTemplate]):
        # 更新基础状态
        if chosen_event:
            session.recent_events.append(chosen_event.event_id)
        session.pending_hooks.extend(text.hooks)
        # 设置下一章可选项（来自事件模板）
        session.last_choices = chosen_event.choices if chosen_event else []

# ============================ template_bank.py ================================
class TemplateBank:
    @staticmethod
    def pick(world_id: str, chapter: int, flags: List[str]) -> List[EventTemplate]:
        # 非严格筛选：按章节与世界过滤，并随机选2个
        candidates = [e for e in STORE.events.values() if e.preconditions.get("world_id") == world_id and e.preconditions.get("min_chapter", 1) <= chapter]
        random.shuffle(candidates)
        return candidates[:2] or candidates

# ============================ memory.py ======================================
class MemoryStore:
    @staticmethod
    def recap_update(session_id: str, recap: str, hooks: List[str]):
        ledger = STORE.plot_ledgers.setdefault(session_id, {})
        for h in hooks:
            ledger[h] = ledger.get(h, "queued")

# ============================ engine.py ======================================
class NarrativeEngine:
    def __init__(self):
        self.llm = LLM

    def generate_chapter(self, session: SessionState, character: Character, world: WorldTemplate) -> Dict[str, Any]:
        templates = TemplateBank.pick(world.world_id, session.chapter, session.flags)
        chosen_event = templates[0] if templates else None
        plan = self.llm.plan(character, world, session, templates)
        text_pack = self.llm.write(plan, character, world, session)
        # 约束校验
        ConstraintGuard.enforce_character_consistency(character, text_pack.chapter_text)
        ConstraintGuard.enforce_world_rules(world, text_pack.chapter_text)
        # 评分与可能的重写（这里仅演示一次）
        score = RuleScorer.score(text_pack.chapter_text)
        if score < 6:
            text_pack = self.llm.write(plan, character, world, session)
        # 结算
        Resolver.resolve_after_write(session, plan, text_pack, chosen_event)
        MemoryStore.recap_update(session.session_id, text_pack.recap_100, text_pack.hooks)
        session.chapter += 1
        return {
            "plan": plan.dict(),
            "text_pack": text_pack.dict(),
            "session": session.dict(),
            "score": score,
        }

ENGINE = NarrativeEngine()

# ============================ seeds & helpers ================================

def seed_demo():
    # 放一个默认角色与会话
    char = Character(
        id="char_demo",
        name="林观海",
        persona="冷静克制、有工程思维的穿越者",
        goals=["寻找母体世界未竟之谜", "守护队友"],
        traits={"理性": 8, "共情": 6, "果敢": 7},
        skills=[Skill(name="系统建模", lvl=2), Skill(name="临场说服", lvl=1)],
        inventory=[Item(item="多功能军刀", qty=1)],
        taboos=["不无故伤害无辜", "不背叛同伴"],
        style_tags=["硬核推演", "克制表达"],
        memory_keys=["初见导师", "失败副本教训#42"],
    )
    STORE.characters[char.id] = char

    sess = SessionState(
        session_id="s_demo",
        chapter=1,
        current_world="w_cyber_noir",
        arc="追踪黑名单源头",
        flags=["AegisNet怀疑度:低"],
        recent_events=[],
        pending_hooks=[],
        rng_seed=random.randint(1, 1_000_000),
        last_choices=[],
    )
    STORE.sessions[sess.session_id] = sess

seed_demo()

# ============================ api.py (FastAPI) ===============================
app = FastAPI(title="InfiniteFlow Novel Engine (MVP)")

class GenerateReq(BaseModel):
    session_id: str = "s_demo"
    character_id: str = "char_demo"

@app.post("/generate")
def generate(req: GenerateReq):
    session = STORE.sessions.get(req.session_id)
    character = STORE.characters.get(req.character_id)
    if not session or not character:
        raise HTTPException(404, "session 或 character 不存在")
    world = STORE.worlds.get(session.current_world)
    if not world:
        raise HTTPException(404, "world 模板不存在")
    result = ENGINE.generate_chapter(session, character, world)
    return result

class ChooseReq(BaseModel):
    session_id: str
    choice_id: str

@app.post("/choose")
def choose(req: ChooseReq):
    session = STORE.sessions.get(req.session_id)
    if not session:
        raise HTTPException(404, "session 不存在")
    effects = Resolver.apply_choice(session, req.choice_id)
    return {"effects": effects, "session": session.dict()}

@app.get("/state/{session_id}")
def get_state(session_id: str):
    session = STORE.sessions.get(session_id)
    if not session:
        raise HTTPException(404, "session 不存在")
    ledger = STORE.plot_ledgers.get(session_id, {})
    return {"session": session.dict(), "plot_ledger": ledger}

# ─────────────────────────────────────────────────────────────────────────────
# 说明：
# 1) 这是一个最小可跑的单文件骨架：逻辑层清晰可拆分到独立模块。
# 2) LLMProvider 目前为 mock；接入真实大模型时，在 plan()/write() 中替换为双段 Prompt。
# 3) 模板库仅示例两个事件；实际请批量补齐（每世界>=10）。
# 4) 可将 InMemoryStore 替换为 Postgres/Redis，并把 world/event/character/session 落表。
# 5) 评分器 RuleScorer 为规则版 v0，可加入偏好学习或小型RM。
# 6) 下一步：在 plan.beats 中补充分镜字段（景别/机位/运动/时长），输出分镜表用于图/视频生成。
# ─────────────────────────────────────────────────────────────────────────────
