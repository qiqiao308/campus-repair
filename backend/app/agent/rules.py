"""本地规则引擎：无大模型密钥时的兜底实现。

规则引擎保证系统在没有外部模型服务时依然可演示完整流程，
同时也用于对模型输出做基本校验与修正。
"""
from __future__ import annotations

import re

from app.core.enums import FaultCategory, Urgency

#: 设施关键词 -> (设施名, 故障分类)
FACILITY_RULES: list[tuple[tuple[str, ...], str, str]] = [
    (("水龙头", "龙头", "水管", "下水", "马桶", "洗手池", "漏水", "停水", "水压"), "水龙头", FaultCategory.WATER.value),
    (("灯", "照明", "灯管", "灯泡", "不亮", "跳闸", "插座", "开关", "断电"), "照明灯具", FaultCategory.LIGHTING.value),
    (("门", "窗", "门锁", "玻璃", "把手", "关不上", "锁坏"), "门窗", FaultCategory.DOOR_WINDOW.value),
    (("空调", "风扇", "制冷", "暖气", "通风"), "空调", FaultCategory.HVAC.value),
    (("网络", "网线", "wifi", "WiFi", "路由", "断网", "网口"), "网络端口", FaultCategory.NETWORK.value),
    (("投影", "电脑", "显示器", "音响", "话筒", "多媒体", "屏幕"), "多媒体设备", FaultCategory.ELECTRIC.value),
    (("桌", "椅", "凳子", "柜", "床", "黑板"), "课桌椅", FaultCategory.FURNITURE.value),
    (("电梯", "消防", "灭火器"), "楼宇设施", FaultCategory.OTHER.value),
]

BUILDING_PATTERN = re.compile(
    r"([\u4e00-\u9fa5A-Za-z0-9]{1,10}?(?:栋|幢|号楼|楼|馆|堂|中心|场|苑|公寓))"
)
FLOOR_PATTERN = re.compile(r"(?:([0-9]{1,2}|地下[一二三1-3]|负[一二三1-3])\s*(?:层|楼))")
ROOM_PATTERN = re.compile(r"(?:([0-9]{3,4})\s*(?:室|房间|房|宿舍)?)")
URGENT_WORDS = ("紧急", "很急", "特别急", "尽快", "马上", "严重", "危险", "漏电", "大量")
LOW_WORDS = ("不急", "有空", "方便时", "什么时候都行")


def detect_intent(message: str) -> str:
    text = message.strip()
    if re.search(r"(人工|真人|客服|转人工|找人处理)", text):
        return "human"
    if re.search(r"(进度|到哪|处理到|怎么样了|查询|查一下|我的报修|我的工单|工单状态|工单号|我的任务|维修任务|待接单|维修订单|订单|维修单|待办)", text):
        return "query"
    # 疑问句优先判为知识问答，但明确表达"我要报修/申请维修"时仍走报修流程
    if re.search(r"(怎么|如何|多久|流程|收费|注意|规定|是什么|能不能|可不可以|什么时候)", text):
        if not re.search(r"(帮我|申请|我要|想|需要|提交|安排|直接)[^，。]{0,8}(修|报修)", text):
            return "knowledge"
    if re.search(r"(报修|申请维修|帮我修|需要维修|提交维修|安排人修)", text):
        return "repair"
    if re.search(r"([\u4e00-\u9fa5]{0,6}(漏水|不亮|坏了|故障|无法|关不紧|打不开|不出水|没反应|损坏))", text):
        return "repair"
    if re.search(r"(你好|您好|hi|hello|在吗|在么)", text, re.I):
        return "greeting"
    return "knowledge"


def looks_like_repair_continuation(message: str) -> bool:
    """判断一句话是否像"报修流程中的补充回答"（补位置、补房间号等）。

    仅在已有报修上下文时使用，避免把普通闲聊强行拉回报修流程。
    """
    text = message.strip()
    if not text or len(text) > 30:
        return False
    if re.search(r"(怎么|如何|流程|收费|规定|是什么|能不能|可不可以|为什么)", text):
        return False
    return bool(re.search(r"\d{2,4}", text) or re.search(r"(栋|幢|楼|层|室|房间|宿舍|公寓|馆|楼)", text))


def detect_facility(message: str) -> tuple[str | None, str | None]:
    for keywords, facility, category in FACILITY_RULES:
        if any(word in message for word in keywords):
            return facility, category
    return None, None


def detect_building(message: str, known_buildings: list[str]) -> str | None:
    # 优先匹配已知楼栋全名，避免"6 栋"被识别成"栋"
    for name in sorted(known_buildings, key=len, reverse=True):
        if name in message:
            return name
        short = name.replace("学生公寓", "").replace("宿舍", "")
        if short and short in message:
            return name
    match = BUILDING_PATTERN.search(message)
    if match:
        return match.group(1)
    # "6 栋 412" 这类口语
    loose = re.search(r"(\d{1,2})\s*栋", message)
    if loose:
        for name in known_buildings:
            if f"{loose.group(1)}栋" in name.replace(" ", ""):
                return name
        return f"{loose.group(1)}栋"
    return None


def detect_floor(message: str) -> str | None:
    match = FLOOR_PATTERN.search(message)
    if not match:
        return None
    return match.group(1)


def detect_room(message: str) -> str | None:
    # 先去掉"6 栋"这类楼栋编号，避免把 6 当成房间
    cleaned = re.sub(r"\d{1,2}\s*栋", " ", message)
    match = ROOM_PATTERN.search(cleaned)
    if match:
        return match.group(1)
    return None


def detect_urgency(message: str) -> str:
    if any(word in message for word in URGENT_WORDS):
        return Urgency.URGENT.value
    if any(word in message for word in LOW_WORDS):
        return Urgency.LOW.value
    return Urgency.NORMAL.value


def classify_fault(message: str) -> str:
    _, category = detect_facility(message)
    if category:
        return category
    rules = [
        (("水", "漏", "堵"), FaultCategory.WATER.value),
        (("电", "灯", "亮"), FaultCategory.LIGHTING.value),
        (("门", "窗", "锁"), FaultCategory.DOOR_WINDOW.value),
        (("网", "信号"), FaultCategory.NETWORK.value),
        (("空调", "冷", "热"), FaultCategory.HVAC.value),
        (("桌", "椅", "柜"), FaultCategory.FURNITURE.value),
    ]
    for words, category in rules:
        if any(word in message for word in words):
            return category
    return FaultCategory.OTHER.value


def clean_description(message: str) -> str:
    text = message.strip()
    text = re.sub(r"^(你好|您好|请问|我想|我要|帮我|麻烦|想申请|申请)", "", text).strip()
    text = re.sub(r"(谢谢|麻烦了|辛苦了)[!！。]*$", "", text).strip()
    return text[:200] or message.strip()


CATEGORY_TIPS = {
    FaultCategory.WATER.value: "先关闭该区域进水阀门，避免积水扩大；若涉及公共管道，请勿自行拆装。",
    FaultCategory.LIGHTING.value: "请先确认是否整层停电；若仅单灯不亮，可先检查开关与灯管是否松动。",
    FaultCategory.DOOR_WINDOW.value: "请勿强行开关，注意保管好个人物品，维修人员会尽快上门处理。",
    FaultCategory.ELECTRIC.value: "若设备有异味或冒烟，请立即断电并远离，不要自行拆卸。",
    FaultCategory.NETWORK.value: "可先重启路由器或更换网口测试，仍不通再报修。",
    FaultCategory.HVAC.value: "请先检查遥控器电池与电源，如仍无反应再安排检修。",
    FaultCategory.FURNITURE.value: "请勿继续使用已损坏的家具，避免划伤或倾倒。",
    FaultCategory.OTHER.value: "请保持现场安全，维修人员会联系您确认上门时间。",
}
