"""LangGraph 节点实现。

每个节点只负责一件事，通过 tools / 业务服务访问数据；
模型不可用时全部走规则引擎，保证流程可演示、可测试。
"""
from __future__ import annotations

import re
from typing import Any

from sqlalchemy.orm import Session

from app.agent import rules, tools
from app.agent.llm import LLMClient
from app.agent.prompts import INTENT_SYSTEM, KNOWLEDGE_SYSTEM, intent_prompt
from app.agent.state import AgentState
from app.core.enums import FaultCategory, Urgency
from app.models.user import User

INTENT_LABELS = {
    "repair": "自然语言报修",
    "query": "工单查询",
    "knowledge": "维修知识问答",
    "human": "转人工客服",
    "greeting": "问候",
}

FAULT_KEYWORDS = re.compile(
    r"(漏水|渗水|不亮|坏了|损坏|故障|无法|不能|关不紧|打不开|不出水|没反应|堵塞|跳闸|异响|松动|脱落|冒烟|不制冷|断网|模糊)"
)
CATEGORY_VALUES = {item.value for item in FaultCategory}


class AgentNodes:
    def __init__(self, db: Session, user: User, buildings: list[str], llm: LLMClient):
        self.db = db
        self.user = user
        self.buildings = buildings
        self.llm = llm

    # ---------- 意图 ----------
    def understand(self, state: AgentState) -> dict[str, Any]:
        message = state["message"]
        intent = rules.detect_intent(message)
        llm_entities: dict[str, Any] = {}

        if self.llm.available:
            data = self.llm.chat_json(
                INTENT_SYSTEM, intent_prompt(message, state.get("history") or [], self.buildings)
            )
            if data:
                candidate = data.get("intent")
                if candidate in INTENT_LABELS:
                    intent = candidate
                llm_entities = data

        # 已有报修草稿时，用户往往只补充"6 栋 412"这类短信息，
        # 模型和规则都可能误判为知识问答/问候，这里按上下文纠偏。
        has_draft = bool(state.get("fault_description") or state.get("building") or state.get("room"))
        if has_draft and intent in ("knowledge", "greeting") \
                and rules.looks_like_repair_continuation(message):
            intent = "repair"

        # 提到"我的任务 / 维修订单 / 工单"时按查询处理，避免模型判成知识问答
        if intent in ("knowledge", "greeting") and re.search(r"(我的|查|看|有几).{0,4}(任务|订单|工单|维修单|待办)", message):
            intent = "query"

        # 模型偶尔把"在吗""谢谢"这类短句判成工单查询，导致答非所问：
        # 没有工单实体又很短时，回退到问候/知识，而不是去查"我的报修记录"。
        if intent == "query" and len(message.strip()) <= 8 \
                and not re.search(r"(工单|报修|进度|任务|编号|订单|维修单|待办|WX|查)", message, re.I):
            intent = "greeting" if re.search(r"(在吗|在么|你好|您好|hi|hello|谢谢)", message, re.I) else "knowledge"

        return {
            "intent": intent,
            "intent_label": INTENT_LABELS.get(intent, "维修咨询"),
            "llm_entities": llm_entities,
        }

    def route(self, state: AgentState) -> str:
        intent = state.get("intent") or "knowledge"
        return intent if intent in ("repair", "query", "knowledge", "human", "greeting") else "knowledge"

    # ---------- 报修信息提取 ----------
    def extract(self, state: AgentState) -> dict[str, Any]:
        message = state["message"]
        previous = {
            "building": state.get("building"),
            "floor": state.get("floor"),
            "room": state.get("room"),
            "facility_name": state.get("facility_name"),
            "fault_category": state.get("fault_category"),
            "fault_description": state.get("fault_description"),
            "urgency": state.get("urgency"),
            "images": state.get("images") or [],
        }
        merged = tools.extract_repair_info(message, self.buildings, previous)

        # 用户只回答了位置时，不要把"6 栋 412"当成故障描述
        if previous.get("fault_description") and not FAULT_KEYWORDS.search(message):
            merged["fault_description"] = previous["fault_description"]

        # 模型抽取的字段仅用于补空缺，楼栋必须能对应到校园台账
        llm_entities = state.get("llm_entities") or {}
        if not merged.get("building") and llm_entities.get("building"):
            candidate = str(llm_entities["building"]).strip()
            if any(name in candidate or candidate in name for name in self.buildings):
                merged["building"] = candidate
        if not merged.get("room") and llm_entities.get("room"):
            room = str(llm_entities["room"]).strip()
            if re.fullmatch(r"\d{2,4}", room):
                merged["room"] = room
        if not merged.get("fault_category") and llm_entities.get("fault_category") in CATEGORY_VALUES:
            merged["fault_category"] = llm_entities["fault_category"]
        if not merged.get("fault_description") and llm_entities.get("fault_description"):
            merged["fault_description"] = str(llm_entities["fault_description"])[:200]

        return merged

    def check(self, state: AgentState) -> dict[str, Any]:
        completion, missing = tools.compute_completion(state)
        if not state.get("fault_category") and state.get("fault_description"):
            category = tools.classify_fault(state["fault_description"])
            return {"completion": min(completion + 20, 100),
                    "missing_fields": [m for m in missing if m != "故障分类"],
                    "fault_category": category}
        return {"completion": completion, "missing_fields": missing}

    def after_check(self, state: AgentState) -> str:
        return "ask" if state.get("missing_fields") else "enrich"

    def ask(self, state: AgentState) -> dict[str, Any]:
        missing = state.get("missing_fields") or []
        questions: list[str] = []
        if "楼栋" in missing and "房间号" in missing:
            questions.append("请问具体是哪栋楼、哪个房间？")
        elif "楼栋" in missing:
            questions.append("请问具体是哪一栋楼？")
        elif "房间号" in missing:
            questions.append("请问在哪个房间（或第几层）？")
        if "故障描述" in missing:
            questions.append("能再具体描述一下故障现象吗？例如是一直漏水还是偶尔漏水、是否影响正常使用。")

        draft = tools.build_draft(state)
        return {
            "stage": "collecting",
            "reply": "我来帮你整理报修信息。" + "".join(questions),
            "draft": draft,
            "quick_replies": ["学生公寓6栋 412", "博学楼 203", "图书馆 3 层"] if "楼栋" in missing else ["一直漏水，关不紧", "偶尔出现，不影响使用"],
        }

    def enrich(self, state: AgentState) -> dict[str, Any]:
        category = state.get("fault_category") or tools.classify_fault(state.get("fault_description") or "")
        knowledge = tools.search_repair_knowledge(
            self.db, f"{state.get('fault_description', '')} {state.get('facility_name', '')}", category, limit=1
        )
        suggestion = knowledge[0]["content"] if knowledge else rules.CATEGORY_TIPS.get(category, "")
        return {
            "fault_category": category,
            "suggestion": suggestion,
            "repair_suggestion": suggestion,
            "retrieved_knowledge": knowledge,
            "missing_fields": [],
            "completion": 100,
        }

    def confirm(self, state: AgentState) -> dict[str, Any]:
        draft = tools.build_draft(state)
        return {
            "stage": "confirm",
            "reply": "报修信息已经整理好了，请确认无误后提交；如需修改可以直接告诉我。",
            "draft": draft,
            "quick_replies": ["确认提交", "修改信息"],
        }

    # ---------- 其他意图 ----------
    def query(self, state: AgentState) -> dict[str, Any]:
        message = state.get("message", "")

        # 客服 / 管理员：没有个人报修记录，按工单号查询或引导到客服工作台
        if self.user.role in ("support", "admin"):
            match = re.search(r"WX\d{6,}", message)
            if match:
                detail = tools.query_order_detail(self.db, self.user, match.group(0))
                if detail:
                    reply = (
                        f"工单 {detail['order_no']}：{detail['status']}｜{detail['location']}｜"
                        f"{detail['fault_category']}，提交于 {detail['submit_time']}。"
                    )
                else:
                    reply = "没有找到这个工单号，请确认编号是否正确。"
            else:
                reply = (
                    "客服账号没有个人报修记录。请把工单编号（例如 WX202611280001）发给我，"
                    "我可以帮你查询进度；需要代客户报修或修改信息，请在「客服工作台」发起代客操作申请。"
                )
            return {"stage": "answered", "reply": reply, "quick_replies": ["代客操作怎么授权", "报修流程"]}

        result = tools.query_repair_orders(self.db, self.user, limit=5)
        orders = result["orders"]

        if result["scope"] == "assigned":
            if not orders:
                reply = "你当前没有指派给自己的维修任务。新的派单会通过站内通知提醒你。"
            else:
                lines = [
                    f"• {item['order_no']}｜{item['status_label']}｜{item['location']}｜"
                    f"{item['fault_category']}｜报修人 {item['reporter_name'] or '—'}"
                    for item in orders
                ]
                reply = (
                    f"你名下最近的 {len(orders)} 个维修任务：\n"
                    + "\n".join(lines)
                    + "\n可到「我的任务」查看详情并接单。"
                )
            return {"stage": "answered", "reply": reply, "quick_replies": ["我的任务", "维修流程"]}

        if not orders:
            reply = "你还没有报修记录。如果需要报修，直接描述故障位置和现象即可，我来帮你整理。"
        else:
            lines = [
                f"• {item['order_no']}｜{item['status_label']}｜{item['location']}｜{item['fault_category']}"
                for item in orders
            ]
            reply = "我查到你最近的报修工单：\n" + "\n".join(lines) + "\n如需查看完整记录，可以在「我的工单」中打开。"
        return {"stage": "answered", "reply": reply, "quick_replies": ["我要报修", "报修流程"]}

    def knowledge(self, state: AgentState) -> dict[str, Any]:
        message = state["message"]
        category = rules.classify_fault(message) if FAULT_KEYWORDS.search(message) else None
        entries = tools.search_repair_knowledge(self.db, message, category, limit=2)
        if not entries:
            if self.user.role == "repairer":
                reply = (
                    "知识库里暂时没有相关规定。你可以让我查名下任务（直接说“我的任务”）、"
                    "说明维修流程，或描述故障现象查处理方法。"
                )
                quick = ["我的任务", "维修流程"]
            elif self.user.role in ("support", "admin"):
                reply = "知识库里暂时没有相关规定。你可以把工单编号发给我查询进度，或到「客服工作台」处理客户咨询。"
                quick = ["怎么查询工单进度", "报修流程"]
            else:
                reply = "知识库里暂时没有相关规定，建议转人工客服确认，或直接描述故障让我帮你整理报修。"
                quick = ["转人工客服", "我要报修"]
            return {
                "stage": "answered",
                "reply": reply,
                "retrieved_knowledge": [],
                "quick_replies": quick,
            }

        context = "\n".join(f"【{item['title']}】{item['content']}" for item in entries)
        answer = None
        if self.llm.available:
            answer = self.llm.chat_text(KNOWLEDGE_SYSTEM, f"知识库内容：\n{context}\n\n用户问题：{message}")
        if not answer:
            answer = f"关于「{entries[0]['title']}」：{entries[0]['content']}"
            if len(entries) > 1:
                answer += f"\n另外：{entries[1]['content']}"
        quick = ["我的任务", "维修流程"] if self.user.role == "repairer" else (
            ["怎么查询工单进度", "报修流程"] if self.user.role in ("support", "admin")
            else ["我要报修", "转人工客服"]
        )
        return {
            "stage": "answered",
            "reply": answer,
            "retrieved_knowledge": entries,
            "quick_replies": quick,
        }

    def human(self, state: AgentState) -> dict[str, Any]:
        if self.user.role == "repairer":
            return {
                "stage": "answered",
                "reply": (
                    "维修人员账号不需要转接人工客服。处理工单时如果遇到派单、权限问题，请联系管理员；"
                    "我也可以帮你查询名下任务或维修知识。"
                ),
                "quick_replies": ["我的任务", "维修流程"],
            }
        if self.user.role in ("support", "admin"):
            return {
                "stage": "answered",
                "reply": "客服 / 管理员账号无需转接人工客服，直接在「客服工作台」接入客户会话即可。",
                "quick_replies": ["报修流程"],
            }
        return {
            "stage": "handoff",
            "handoff": True,
            "reply": "已为你提交人工客服申请，客服接入后会在这里回复你。",
            "quick_replies": ["进入人工客服"],
        }

    def greet(self, state: AgentState) -> dict[str, Any]:
        name = self.user.real_name or "同学"
        if self.user.role == "repairer":
            return {
                "stage": "answered",
                "reply": (
                    f"你好，{name}师傅！我是校园维修助手小维。"
                    "我可以帮你查看名下的维修任务、说明处理流程与维修知识；报修由学生发起。"
                ),
                "quick_replies": ["我的任务", "维修流程", "常见故障处理"],
            }
        if self.user.role in ("support", "admin"):
            return {
                "stage": "answered",
                "reply": (
                    f"你好，{name}！我是校园维修助手小维。"
                    "把工单编号发给我，我可以帮你查询进度；需要代客户操作，请在「客服工作台」发起授权申请。"
                ),
                "quick_replies": ["代客操作怎么授权", "报修流程"],
            }
        return {
            "stage": "answered",
            "reply": f"你好，{name}！我是校园维修助手小维。你可以直接描述故障（例如“宿舍卫生间水龙头一直漏水”），我帮你整理报修信息；也可以问我报修进度或维修流程。",
            "quick_replies": ["水龙头漏水怎么报修", "我的报修到哪一步了", "报修流程"],
        }
