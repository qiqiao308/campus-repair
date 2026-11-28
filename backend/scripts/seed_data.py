"""初始化演示数据：账号、楼栋、设施、知识库、工单、代客授权与客服会话。

幂等：已存在管理员账号时直接返回。
"""
from __future__ import annotations

import random
from datetime import datetime, timedelta

from sqlalchemy import select

from app.core.config import get_settings
from app.core.enums import FaultCategory, OperationStatus, OrderStatus, Role, Urgency, WorkStatus
from app.core.security import hash_password
from app.infrastructure.database import SessionLocal
from app.models.agent import RepairKnowledge
from app.models.base import now
from app.models.facility import CampusBuilding, Facility
from app.models.operation import OperationAuditLog, OperationAuthorization, OperationRequest
from app.models.order import RepairEvaluation, RepairOrder, RepairOrderLog, RepairRecord
from app.models.support import SupportMessage, SupportSession
from app.models.user import RepairStaff, User
from app.services.operation_service import _params_hash

PASSWORD = "123456"
RANDOM = random.Random(20261128)

BUILDINGS = [
    ("学生公寓6栋", "生活区", 6, "本科生宿舍，含独立卫浴"),
    ("学生公寓3栋", "生活区", 6, "本科生宿舍"),
    ("博学楼", "教学区", 5, "公共教学楼，含多媒体教室"),
    ("图书馆", "教学区", 4, "藏书 120 万册，含自习区"),
    ("教学楼", "教学区", 6, "基础课教学楼"),
    ("实验楼", "教学区", 5, "专业实验室"),
    ("体育馆", "运动区", 2, "含篮球馆与羽毛球馆"),
]

FACILITIES = [
    ("卫生间水龙头", "供水设施", "学生公寓6栋", "4", "412 卫生间"),
    ("宿舍空调", "电器设备", "学生公寓6栋", "3", "305 房间"),
    ("走廊照明灯", "照明设施", "学生公寓6栋", "2", "走廊东侧"),
    ("宿舍门锁", "门窗设施", "学生公寓6栋", "5", "518 房门"),
    ("多媒体投影仪", "教学设备", "博学楼", "2", "A203 教室"),
    ("教室日光灯", "照明设施", "博学楼", "3", "B301 教室"),
    ("教室空调", "电器设备", "博学楼", "4", "B402 教室"),
    ("自习区台灯", "照明设施", "图书馆", "3", "三层自习区"),
    ("检索区网络端口", "网络设施", "图书馆", "2", "电子检索区"),
    ("阅览室门窗", "门窗设施", "图书馆", "1", "南门"),
    ("阶梯教室投影幕布", "教学设备", "教学楼", "2", "203 教室"),
    ("走廊声控灯", "照明设施", "教学楼", "1", "一层走廊"),
    ("篮球馆照明", "照明设施", "体育馆", "1", "主场馆"),
    ("实验室通风设备", "通风设施", "实验楼", "3", "305 实验室"),
]

KNOWLEDGE = [
    ("如何提交报修", "报修流程", "报修,提交,流程,怎么报修",
     "在客户端点击「提交报修」，选择楼栋与房间、填写故障描述并上传照片即可；也可以直接对智能客服描述故障，由小维帮你整理后确认提交。提交后工单进入待审核，管理员审核通过后安排维修人员。"),
    ("工单状态含义", "报修流程", "状态,含义,待审核,待派单,维修中,待验收",
     "待审核：管理员正在核实报修信息；待派单：审核已通过，等待分配维修人员；待接单：已指派维修人员，等待接单；维修中：维修人员已上门处理；待验收：维修完成，等待你确认并评价；已完成：验收通过，工单归档。"),
    ("报修后多久上门", "服务说明", "多久,上门,时间,响应",
     "一般故障在审核通过后 24 小时内安排上门；漏水、漏电等紧急情况会优先处理。具体上门时间以维修人员电话联系为准。"),
    ("水龙头漏水怎么处理", "故障处理", "水龙头,漏水,关不紧,阀门",
     "先关闭该卫生间或区域的进水阀门，避免积水扩大；不要强行拧动已损坏的阀芯。随后提交报修，注明「持续漏水」或「偶尔漏水」，便于维修人员准备配件。"),
    ("灯具不亮的排查", "故障处理", "灯,不亮,照明,跳闸,开关",
     "先确认是否整层或整栋停电；若只有单灯不亮，可检查开关是否跳闸、灯管是否松动。涉及高处灯具或配电箱，请不要自行拆卸，直接报修。"),
    ("门窗损坏注意事项", "故障处理", "门,窗,门锁,玻璃,关不上",
     "门锁损坏时请保管好贵重物品，不要强行撬动；玻璃破裂请远离现场并设置提醒，报修时选择「门窗故障」，紧急情况可转人工客服。"),
    ("网络故障自查", "故障处理", "网络,断网,wifi,网口",
     "可先重启路由器、更换网口或重新认证校园网账号；宿舍整体断网可先询问同楼层同学。确认是端口故障后再报修，注明房间号与端口位置。"),
    ("空调故障报修", "故障处理", "空调,不制冷,异响,遥控",
     "先检查电源与遥控器电池，确认是否設定为制冷模式；外机异响或漏水请立即停机并报修，不要自行拆开面板。"),
    ("维修收费说明", "服务说明", "收费,费用,免费,配件",
     "校园公共设施的正常维修不收取人工费；因人为损坏需要更换配件的，按学校物资采购价收取材料费，维修人员会提前告知并征得同意。"),
    ("报修信息填写建议", "报修流程", "信息,描述,照片,位置",
     "报修时尽量写清「哪栋楼、哪个房间、什么设施、什么现象、是否影响使用」，并上传现场照片，可显著减少往返沟通。"),
    ("如何申请重新处理", "服务说明", "重开,重新处理,没修好,验收",
     "如果维修结果未解决问题，可在工单详情点击「申请重开」并说明原因，工单会回到维修中状态；也可以在验收时选择低分并提交评价，管理员会跟进。"),
    ("如何投诉维修服务", "服务说明", "投诉,态度,超时,服务",
     "在工单详情点击「投诉」，填写具体问题后提交。管理员会核实处理，并在工单中记录处理结果；投诉不会影响后续报修权利。"),
]

DESCRIPTIONS = {
    FaultCategory.WATER.value: [
        "卫生间水龙头一直漏水，关不紧，地面已经积水。",
        "洗手池下水管渗水，柜子里都是水。",
        "宿舍马桶冲水后不停进水，声音很大。",
    ],
    FaultCategory.LIGHTING.value: [
        "教室后排日光灯闪烁，影响自习。",
        "走廊声控灯不亮，晚上回宿舍看不清路。",
        "自习区台灯无法开启，插座有电。",
    ],
    FaultCategory.DOOR_WINDOW.value: [
        "宿舍门锁卡住，钥匙插进去转不动。",
        "教室窗户把手脱落，关不严。",
        "图书馆南门闭门器失灵，门会自动弹开。",
    ],
    FaultCategory.ELECTRIC.value: [
        "教室投影仪无法开机，指示灯不亮。",
        "宿舍空调开机后不制冷，只出风。",
        "多媒体讲台电脑频繁死机。",
    ],
    FaultCategory.NETWORK.value: [
        "图书馆检索区网口没有信号，换网线也不行。",
        "宿舍无线网络频繁掉线，无法正常上课。",
    ],
    FaultCategory.HVAC.value: [
        "教室空调异响，制冷效果很差。",
        "实验室通风设备不工作，气味很重。",
    ],
    FaultCategory.FURNITURE.value: [
        "教室课桌桌面松动，写字摇晃。",
        "图书馆椅子靠背断裂，存在安全隐患。",
    ],
    FaultCategory.OTHER.value: [
        "篮球馆照明灯一半不亮，影响训练。",
        "电梯门开合异常，有异响。",
    ],
}

STAFF_SEED = [
    ("repairer1", "王建国", "水电维修", "学生公寓6栋、学生公寓3栋", 4.9),
    ("repairer2", "李国强", "电器维修", "博学楼、教学楼", 4.8),
    ("repairer3", "张伟", "综合维修", "图书馆、实验楼", 4.7),
    ("repairer4", "赵磊", "门窗家具", "全校", 4.6),
    ("repairer5", "刘洋", "网络弱电", "图书馆、博学楼", 4.8),
    ("repairer6", "陈晨", "空调制冷", "全校", 4.5),
]

STUDENTS = [
    ("student", "林晓", "13800005678"),
    ("zhangsan", "张生", "13811112222"),
    ("lisi", "李四", "13922223333"),
    ("wangwu", "王五", "13733334444"),
    ("zhaoliu", "赵六", "13644445555"),
]


def _user(db, username: str, real_name: str, role: str, phone: str | None = None) -> User:
    user = User(
        username=username,
        password_hash=hash_password(PASSWORD),
        real_name=real_name,
        phone=phone,
        role=role,
        status="active",
    )
    db.add(user)
    db.flush()
    return user


def seed() -> None:
    db = SessionLocal()
    try:
        if db.scalar(select(User.id).where(User.username == "admin")):
            print("[seed] 已存在初始化数据，跳过")
            return

        # ---------- 账号 ----------
        admin = _user(db, "admin", "周敏", Role.ADMIN.value, "13800000001")
        support = _user(db, "support1", "苏晓", Role.SUPPORT.value, "13800000002")
        _user(db, "support2", "何静", Role.SUPPORT.value, "13800000003")

        students = [_user(db, username, name, Role.STUDENT.value, phone) for username, name, phone in STUDENTS]

        staff_list = []
        for username, name, skill, area, rating in STAFF_SEED:
            user = _user(db, username, name, Role.REPAIRER.value, f"1390000{STAFF_SEED.index((username, name, skill, area, rating)) + 100:04d}")
            staff = RepairStaff(
                user_id=user.id,
                skill_type=skill,
                work_status=WorkStatus.ON_DUTY.value,
                rating=rating,
                completed_count=0,
                service_area=area,
            )
            db.add(staff)
            db.flush()
            staff_list.append((staff, user))

        # ---------- 楼栋与设施 ----------
        for name, area, floors, desc in BUILDINGS:
            db.add(CampusBuilding(name=name, campus_area=area, floors=floors, description=desc))
        facilities = []
        for name, category, building, floor, location in FACILITIES:
            facility = Facility(
                facility_name=name, category=category, building=building,
                floor=floor, location=location, status="normal",
            )
            db.add(facility)
            facilities.append(facility)
        db.flush()

        # ---------- 知识库 ----------
        for title, category, keywords, content in KNOWLEDGE:
            db.add(RepairKnowledge(title=title, category=category, keywords=keywords, content=content))

        # ---------- 工单 ----------
        statuses_plan = (
            [OrderStatus.PENDING_REVIEW.value] * 5
            + [OrderStatus.PENDING_DISPATCH.value] * 6
            + [OrderStatus.PENDING_ACCEPT.value] * 5
            + [OrderStatus.PROCESSING.value] * 8
            + [OrderStatus.PENDING_CONFIRM.value] * 5
            + [OrderStatus.COMPLETED.value] * 12
            + [OrderStatus.REJECTED.value] * 2
            + [OrderStatus.CANCELLED.value] * 1
        )

        categories = list(DESCRIPTIONS.keys())
        created_orders: list[RepairOrder] = []
        for index, status in enumerate(statuses_plan):
            days_ago = RANDOM.randint(0, 9)
            submit = (now() - timedelta(days=days_ago)).replace(
                hour=RANDOM.randint(8, 20), minute=RANDOM.randint(0, 59), second=0, microsecond=0
            )
            facility = RANDOM.choice(facilities)
            category = facility.category if facility.category in DESCRIPTIONS else RANDOM.choice(categories)
            category_map = {
                "供水设施": FaultCategory.WATER.value,
                "照明设施": FaultCategory.LIGHTING.value,
                "门窗设施": FaultCategory.DOOR_WINDOW.value,
                "电器设备": FaultCategory.ELECTRIC.value,
                "网络设施": FaultCategory.NETWORK.value,
                "通风设施": FaultCategory.HVAC.value,
                "教学设备": FaultCategory.ELECTRIC.value,
            }
            category = category_map.get(facility.category, category)
            description = RANDOM.choice(DESCRIPTIONS[category])
            urgency = RANDOM.choices(
                [Urgency.LOW.value, Urgency.NORMAL.value, Urgency.URGENT.value], weights=[2, 6, 2]
            )[0]
            student = RANDOM.choice(students)
            order = RepairOrder(
                order_no=f"WX{submit.strftime('%Y%m%d')}{index + 1001:04d}",
                user_id=student.id,
                facility_id=facility.id,
                building=facility.building,
                floor=facility.floor,
                room=facility.location.split(" ")[0][:10] or facility.location,
                fault_category=category,
                fault_description=description,
                urgency=urgency,
                images=[],
                status=status,
                source="agent" if index % 7 == 0 else "web",
                submit_time=submit,
                appointment_time=None,
            )
            db.add(order)
            db.flush()
            created_orders.append(order)

            db.add(
                RepairOrderLog(
                    order_id=order.id, operator_id=student.id, operator_name=student.real_name,
                    action="submit", to_status=status, remark=description[:60], created_at=submit,
                )
            )

            if status in (OrderStatus.REJECTED.value, OrderStatus.CANCELLED.value):
                if status == OrderStatus.REJECTED.value:
                    order.reject_reason = "报修信息不完整，请补充具体位置后重新提交"
                    db.add(RepairOrderLog(
                        order_id=order.id, operator_id=admin.id, operator_name=admin.real_name,
                        action="review_reject", from_status=OrderStatus.PENDING_REVIEW.value,
                        to_status=status, remark=order.reject_reason,
                        created_at=submit + timedelta(hours=1),
                    ))
                else:
                    order.cancel_reason = "问题已自行处理"
                    db.add(RepairOrderLog(
                        order_id=order.id, operator_id=student.id, operator_name=student.real_name,
                        action="cancel", from_status=OrderStatus.PENDING_REVIEW.value,
                        to_status=status, remark=order.cancel_reason,
                        created_at=submit + timedelta(hours=2),
                    ))
                continue

            if status == OrderStatus.PENDING_REVIEW.value:
                continue

            db.add(RepairOrderLog(
                order_id=order.id, operator_id=admin.id, operator_name=admin.real_name,
                action="review_approve", from_status=OrderStatus.PENDING_REVIEW.value,
                to_status=OrderStatus.PENDING_DISPATCH.value, remark="审核通过",
                created_at=submit + timedelta(hours=1),
            ))

            if status == OrderStatus.PENDING_DISPATCH.value:
                continue

            staff, staff_user = staff_list[index % len(staff_list)]
            order.repair_staff_id = staff.id
            order.dispatch_time = submit + timedelta(hours=2)
            db.add(RepairOrderLog(
                order_id=order.id, operator_id=admin.id, operator_name=admin.real_name,
                action="dispatch", from_status=OrderStatus.PENDING_DISPATCH.value,
                to_status=OrderStatus.PENDING_ACCEPT.value,
                remark=f"指派给 {staff_user.real_name}", created_at=submit + timedelta(hours=2),
            ))

            if status == OrderStatus.PENDING_ACCEPT.value:
                continue

            order.accept_time = submit + timedelta(hours=3)
            db.add(RepairOrderLog(
                order_id=order.id, operator_id=staff_user.id, operator_name=staff_user.real_name,
                action="accept", from_status=OrderStatus.PENDING_ACCEPT.value,
                to_status=OrderStatus.PROCESSING.value, remark="已接单",
                created_at=submit + timedelta(hours=3),
            ))

            if status == OrderStatus.PROCESSING.value:
                db.add(RepairRecord(
                    order_id=order.id, staff_id=staff.id, record_type="progress",
                    content="已到现场确认故障，正在准备配件。", images=[],
                    created_at=submit + timedelta(hours=5),
                ))
                continue

            order.finish_time = submit + timedelta(hours=RANDOM.randint(4, 28))
            db.add(RepairRecord(
                order_id=order.id, staff_id=staff.id, record_type="result",
                content="已完成维修并现场测试，故障已排除。", images=[],
                created_at=order.finish_time,
            ))
            db.add(RepairOrderLog(
                order_id=order.id, operator_id=staff_user.id, operator_name=staff_user.real_name,
                action="complete", from_status=OrderStatus.PROCESSING.value,
                to_status=OrderStatus.PENDING_CONFIRM.value, remark="提交维修结果",
                created_at=order.finish_time,
            ))

            if status == OrderStatus.PENDING_CONFIRM.value:
                continue

            rating = RANDOM.choices([5, 4, 3], weights=[7, 2, 1])[0]
            order.rating = rating
            order.status = OrderStatus.COMPLETED.value
            db.add(RepairEvaluation(
                order_id=order.id, user_id=student.id, staff_id=staff.id, rating=rating,
                tags=["响应及时", "服务专业"] if rating >= 4 else ["沟通顺畅"],
                content="师傅上门很快，问题解决了。" if rating >= 4 else "维修及时，但等待时间略长。",
                created_at=order.finish_time + timedelta(hours=2),
            ))
            staff.completed_count += 1
            db.add(RepairOrderLog(
                order_id=order.id, operator_id=student.id, operator_name=student.real_name,
                action="evaluate", from_status=OrderStatus.PENDING_CONFIRM.value,
                to_status=OrderStatus.COMPLETED.value, remark=f"评价 {rating} 星",
                created_at=order.finish_time + timedelta(hours=2),
            ))

        # ---------- 代客操作示例 ----------
        target_student = students[0]
        pending_params = {
            "building": "学生公寓6栋",
            "floor": "4",
            "room": "415",
            "fault_category": FaultCategory.WATER.value,
            "fault_description": "卫生间水龙头持续漏水，关不紧，已用盆接水。",
            "urgency": Urgency.NORMAL.value,
        }
        pending_request = OperationRequest(
            request_no=f"OP{now().strftime('%Y%m%d')}1001",
            customer_id=target_student.id,
            operator_id=support.id,
            operation_type="create_repair",
            target_id=None,
            operation_params=pending_params,
            reason="客户反映不熟悉报修表单，授权后由客服代为提交",
            status=OperationStatus.PENDING.value,
        )
        db.add(pending_request)

        # 已执行的示例：修改待审核工单的描述
        editable = next((o for o in created_orders if o.status == OrderStatus.PENDING_REVIEW.value), None)
        if editable:
            executed_params = {"fault_description": editable.fault_description + "（已补充：影响正常使用）"}
            executed = OperationRequest(
                request_no=f"OP{now().strftime('%Y%m%d')}1002",
                customer_id=editable.user_id,
                operator_id=support.id,
                operation_type="update_order",
                target_id=editable.id,
                operation_params=executed_params,
                reason="客户口述补充故障影响，授权客服修改工单描述",
                status=OperationStatus.EXECUTED.value,
                authorized_at=now() - timedelta(days=1, hours=2),
                executed_at=now() - timedelta(days=1, hours=1),
                execution_result=f"已协助修改工单 {editable.order_no}",
            )
            db.add(executed)
            db.flush()
            db.add(OperationAuthorization(
                request_id=executed.id,
                customer_id=editable.user_id,
                authorized=True,
                scope={
                    "operation_type": "update_order",
                    "target_id": editable.id,
                    "params_hash": _params_hash(executed_params),
                    "one_time": True,
                },
                authorized_at=now() - timedelta(days=1, hours=2),
                expires_at=now() - timedelta(days=1, hours=1, minutes=30),
                revoked_at=now() - timedelta(days=1, hours=1),
            ))
            db.add(OperationAuditLog(
                request_id=executed.id,
                operator_id=support.id,
                customer_id=editable.user_id,
                operation_type="update_order",
                operation_result="success",
                before_data={"order_no": editable.order_no, "fault_description": editable.fault_description},
                after_data={"order_no": editable.order_no, "fault_description": executed_params["fault_description"]},
                detail=f"已协助修改工单 {editable.order_no}",
                created_at=now() - timedelta(days=1, hours=1),
            ))

        # ---------- 人工客服会话 ----------
        session = SupportSession(
            customer_id=students[2].id,
            status="queued",
            subject="报修页面提交失败，想请客服帮忙",
            last_message="我点提交一直提示网络错误，能帮我看一下吗？",
        )
        db.add(session)
        db.flush()
        db.add(SupportMessage(
            session_id=session.id, sender_id=students[2].id, sender_role="student",
            content="我点提交一直提示网络错误，能帮我看一下吗？",
        ))

        db.commit()
        print("[seed] 初始化完成：账号 admin/student/repairer1/support1，密码 123456")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
