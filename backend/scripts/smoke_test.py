"""端到端冒烟测试：覆盖登录、工单闭环、智能客服、代客授权与客服会话。

前置：后端已启动（默认 http://127.0.0.1:8000），数据库已执行 scripts/init_db.py。
用法：python scripts/smoke_test.py
"""
from __future__ import annotations

import sys

import httpx

BASE = "http://127.0.0.1:8000/api/v1"
PASSWORD = "123456"
passed = 0
failed: list[str] = []


def check(name: str, condition: bool, detail: str = "") -> None:
    global passed
    if condition:
        passed += 1
        print(f"  [PASS] {name}")
    else:
        failed.append(f"{name} {detail}")
        print(f"  [FAIL] {name} {detail}")


def login(client: httpx.Client, username: str) -> dict:
    resp = client.post(f"{BASE}/auth/login", json={"username": username, "password": PASSWORD})
    resp.raise_for_status()
    data = resp.json()
    client.headers.update({"Authorization": f"Bearer {data['access_token']}"})
    return data["user"]


def main() -> int:
    with httpx.Client(timeout=30) as client:
        print("\n== 1. 认证 ==")
        anonymous = httpx.Client(timeout=10)
        check("未登录访问被拒绝", anonymous.get(f"{BASE}/repair-orders").status_code == 401)
        bad = client.post(f"{BASE}/auth/login", json={"username": "student", "password": "wrong"})
        check("错误密码被拒绝", bad.status_code == 401, str(bad.status_code))

        admin_client = httpx.Client(timeout=30)
        admin = login(admin_client, "admin")
        check("管理员登录", admin["role"] == "admin")

        student_client = httpx.Client(timeout=30)
        student = login(student_client, "student")
        check("学生登录", student["role"] == "student")

        repairer_client = httpx.Client(timeout=30)
        login(repairer_client, "repairer1")

        support_client = httpx.Client(timeout=30)
        login(support_client, "support1")

        print("\n== 2. 权限隔离 ==")
        forbidden = student_client.get(f"{BASE}/users", params={"page": 1})
        check("学生不能查看用户列表", forbidden.status_code == 403, str(forbidden.status_code))
        my_orders = student_client.get(f"{BASE}/repair-orders").json()
        check("学生工单列表可用", "items" in my_orders)
        other = student_client.get(f"{BASE}/repair-orders/999999")
        check("不存在的工单返回 404", other.status_code == 404, str(other.status_code))

        print("\n== 3. 设施与字典 ==")
        facilities = student_client.get(f"{BASE}/facilities", params={"page": 1, "size": 5}).json()
        check("设施列表", facilities["total"] >= 10, str(facilities.get("total")))
        options = student_client.get(f"{BASE}/facilities/options").json()
        check("筛选选项含楼栋", len(options["buildings"]) >= 5)
        enums = student_client.get(f"{BASE}/meta/enums").json()
        check("枚举字典", len(enums["fault_categories"]) == 8)

        print("\n== 4. 工单全流程 ==")
        created = student_client.post(
            f"{BASE}/repair-orders",
            json={
                "building": "学生公寓6栋", "floor": "4", "room": "412",
                "fault_category": "供水故障",
                "fault_description": "水龙头持续漏水，关不紧，地面有积水。",
                "urgency": "urgent",
            },
        )
        check("提交报修", created.status_code == 200, created.text[:120])
        order = created.json()
        order_id, order_no = order["id"], order["order_no"]
        check("初始状态待审核", order["status"] == "pending_review")
        check("工单号格式", order_no.startswith("WX"))

        reviewed = admin_client.post(f"{BASE}/repair-orders/{order_id}/review", json={"approved": True, "remark": "信息完整"})
        check("管理员审核通过", reviewed.json().get("status") == "pending_dispatch", reviewed.text[:120])

        staff_list = admin_client.get(f"{BASE}/repair-staff").json()
        check("维修人员列表", len(staff_list) >= 6, str(len(staff_list)))
        staff_id = staff_list[0]["id"]
        dispatched = admin_client.post(f"{BASE}/repair-orders/{order_id}/dispatch", json={"staff_id": staff_id})
        check("派单成功", dispatched.json().get("status") == "pending_accept", dispatched.text[:120])

        accept = repairer_client.post(f"{BASE}/repair-orders/{order_id}/accept")
        if accept.status_code == 403:
            # 指派对象不是当前维修人员时，换用被指派的账号验证
            target_username = next((s["username"] for s in staff_list if s["id"] == staff_id), None)
            repairer_client = httpx.Client(timeout=30)
            login(repairer_client, target_username)
            accept = repairer_client.post(f"{BASE}/repair-orders/{order_id}/accept")
        check("维修人员接单", accept.status_code == 200 and accept.json()["status"] == "processing", accept.text[:120])

        progress = repairer_client.post(
            f"{BASE}/repair-orders/{order_id}/progress",
            json={"content": "已到现场，正在更换阀芯。", "images": []},
        )
        check("更新进度", progress.status_code == 200, progress.text[:120])

        complete = repairer_client.post(
            f"{BASE}/repair-orders/{order_id}/complete",
            json={"content": "更换阀芯并测试，无渗漏。", "images": []},
        )
        check("提交维修结果", complete.json().get("status") == "pending_confirm", complete.text[:120])

        evaluate = student_client.post(
            f"{BASE}/repair-orders/{order_id}/evaluate",
            json={"rating": 5, "tags": ["响应及时"], "content": "处理很快"},
        )
        check("验收评价", evaluate.json().get("status") == "completed", evaluate.text[:120])
        check("评价写入", evaluate.json().get("evaluation", {}).get("rating") == 5)

        reopen = student_client.post(
            f"{BASE}/repair-orders/{order_id}/reopen", json={"reason": "第二天又开始渗水"}
        )
        check("申请重开", reopen.json().get("status") == "processing", reopen.text[:120])

        print("\n== 5. 智能客服（LangGraph） ==")
        chat1 = student_client.post(
            f"{BASE}/agent/chat", json={"message": "宿舍卫生间的水龙头一直漏水，关不紧，想申请维修。"}
        )
        check("意图识别为报修", chat1.json()["info"]["intent"] == "repair", chat1.text[:150])
        check("追问缺失位置", chat1.json()["info"]["stage"] == "collecting", chat1.json()["info"]["stage"])
        session_id = chat1.json()["session_id"]

        chat2 = student_client.post(
            f"{BASE}/agent/chat", json={"session_id": session_id, "message": "学生公寓6栋 412"}
        )
        info2 = chat2.json()["info"]
        check("信息补全", info2["stage"] == "confirm", info2["stage"])
        check("故障分类", info2["fault_category"] == "供水故障", str(info2["fault_category"]))
        draft = chat2.json()["draft"]
        check("草稿包含位置", draft["building"] == "学生公寓6栋" and draft["room"] == "412", str(draft))

        confirm = student_client.post(
            f"{BASE}/agent/repair/confirm", json={"session_id": session_id, "draft": draft}
        )
        check("确认后创建工单", confirm.status_code == 200 and confirm.json()["order_no"], confirm.text[:150])

        knowledge = student_client.post(f"{BASE}/agent/chat", json={"message": "报修流程是怎样的？"})
        check("知识问答", knowledge.json()["info"]["intent"] == "knowledge", knowledge.text[:120])
        check("知识库有召回", len(knowledge.json()["info"]["knowledge"]) > 0)

        query = student_client.post(f"{BASE}/agent/chat", json={"message": "我的报修处理到哪一步了？"})
        check("工单查询意图", query.json()["info"]["intent"] == "query", query.text[:120])
        sessions = student_client.get(f"{BASE}/agent/sessions").json()
        check("会话列表", len(sessions) >= 2, str(len(sessions)))

        print("\n== 6. 代客操作授权 ==")
        lookup = support_client.get(f"{BASE}/users/lookup", params={"keyword": "student"})
        check("客服查找客户", lookup.status_code == 200 and len(lookup.json()) >= 1, lookup.text[:120])
        customer_id = lookup.json()[0]["id"]

        # 清掉演示数据里预置的待授权申请，保证后续新建申请不被去重规则拦截
        for item in student_client.get(f"{BASE}/operation-requests").json()["items"]:
            if item["status"] == "pending":
                student_client.post(f"{BASE}/operation-requests/{item['id']}/authorize")

        op = support_client.post(
            f"{BASE}/operation-requests",
            json={
                "customer_id": customer_id,
                "operation_type": "create_repair",
                "reason": "客户不熟悉表单，电话授权协助提交",
                "params": {
                    "building": "学生公寓6栋", "floor": "4", "room": "408",
                    "fault_category": "照明故障",
                    "fault_description": "宿舍日光灯不亮，已确认不是跳闸。",
                    "urgency": "normal",
                },
            },
        )
        check("客服发起申请", op.status_code == 200, op.text[:200])
        request_id = op.json()["id"]

        unauthorized = support_client.post(f"{BASE}/operation-requests/{request_id}/execute")
        check("未授权时禁止执行", unauthorized.status_code == 409, str(unauthorized.status_code))

        mine = student_client.get(f"{BASE}/operation-requests").json()
        check("客户收到授权请求", any(item["id"] == request_id for item in mine["items"]))
        pending_count = student_client.get(f"{BASE}/operation-requests/pending-count").json()
        check("待授权计数", pending_count["count"] >= 1)

        authorized = student_client.post(f"{BASE}/operation-requests/{request_id}/authorize")
        check("客户同意授权", authorized.json()["status"] == "authorized", authorized.text[:150])

        executed = support_client.post(f"{BASE}/operation-requests/{request_id}/execute")
        check("客服执行成功", executed.status_code == 200 and executed.json()["status"] == "executed",
              executed.text[:200])
        check("执行结果含工单号", "WX" in (executed.json().get("execution_result") or ""))

        again = support_client.post(f"{BASE}/operation-requests/{request_id}/execute")
        check("授权不可重复使用", again.status_code == 409, str(again.status_code))

        logs = admin_client.get(f"{BASE}/operation-audit-logs").json()
        check("审计记录", logs["total"] >= 2, str(logs.get("total")))

        # 拒绝授权
        op2 = support_client.post(
            f"{BASE}/operation-requests",
            json={
                "customer_id": customer_id,
                "operation_type": "query_order",
                "target_id": order_id,
                "reason": "客户电话询问工单进度，授权后由客服查询",
                "params": {},
            },
        )
        if op2.status_code == 200:
            rejected = student_client.post(f"{BASE}/operation-requests/{op2.json()['id']}/reject",
                                           json={"remark": "我自己查就行"})
            check("客户拒绝授权", rejected.json()["status"] == "rejected", rejected.text[:120])

        print("\n== 7. 通知与统计 ==")
        notifications = student_client.get(f"{BASE}/notifications").json()
        check("站内通知", notifications["total"] > 0, str(notifications.get("total")))
        dashboard = admin_client.get(f"{BASE}/statistics/dashboard").json()
        check("统计概览", dashboard["summary"]["total_orders"] > 20, str(dashboard["summary"]))
        check("趋势 7 天", len(dashboard["trend"]) == 7)
        check("故障分布", len(dashboard["fault_distribution"]) >= 4)
        check("工作量排行", len(dashboard["staff_workload"]) >= 5)
        export = admin_client.get(f"{BASE}/statistics/export")
        check("CSV 导出", export.status_code == 200 and "工单编号" in export.text[:200])

        print("\n== 8. 人工客服 ==")
        session = student_client.post(
            f"{BASE}/support/sessions",
            json={"subject": "报修提交失败", "message": "点击提交一直提示网络错误"},
        )
        check("客户申请人工客服", session.status_code == 200, session.text[:150])
        session_id = session.json()["id"]
        claimed = support_client.post(f"{BASE}/support/sessions/{session_id}/claim")
        check("客服接入", claimed.status_code == 200 and claimed.json()["status"] == "active", claimed.text[:120])
        reply = support_client.post(
            f"{BASE}/support/sessions/{session_id}/messages", json={"content": "已收到，请刷新后重试。"}
        )
        check("客服回复", reply.status_code == 200, reply.text[:120])

        print(f"\n结果：{passed} 项通过，{len(failed)} 项失败")
        for item in failed:
            print("  -", item)
        return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
