================================================================
飞书权限自检 —— 验证『文档能否出现在你的飞书里』
================================================================

[1/5] 检查环境变量
  OK    FEISHU_APP_ID = cli_aa…(长度20)
  OK    FEISHU_APP_SECRET = f0c7cJ…(长度32)
  OK    FEISHU_USER_OPEN_ID = ou_36a…(长度35)

[2/5] 获取 tenant_access_token
  OK    token 获取成功

[3/5] 创建测试文档
  [飞书] 文档创建成功: 自检-可删除
  OK    document_id = K2Scd8dRHoLSn8xEeFhcitpPnHP
       链接 https://bytedance.feishu.cn/docx/K2Scd8dRHoLSn8xEeFhcitpPnHP

[4/5] 设置共享权限 + 把你加为协作者
  [飞书] 已设置组织内可编辑，文档将出现在你的飞书里并可编辑
  [飞书] 已把你加为协作者（open_id ou_36afd…），文档将出现在你的飞书里
  [飞书] 协作者校验(第1次): 共 2 个协作者，命中 ✓
  [飞书] 原始响应: {'code': 0, 'data': {'items': [{'member_id': 'ou_36afdeb8f9f6a6a20782af93caa5ef55', 'member_type': 'openid', 'perm': 'full_access', 'perm_type': 'container'}, {'member_id': 'cli_aaa8550a26389cd2', 'member_type': 'appid', 'perm': 'full_access', 'perm_type': 'container'}]}, 'msg': 'Success'}

[4.8/5] 测试 Markdown → Block 官方转换接口
  OK    转换成功: 19 个块, 11 个顶层块
        first_level_block_ids = ['181353b2-b3c9-40d1-89ef-ddcb55885187', 'b5a375ad-d21d-447f-a10e-e5f8112a3fe4', 'cab7197b-9d0e-422b-b833-246608eff3ea', '2d07c41b-5ac9-47ad-92a4-7431ac375a7c', '63a03803-a242-4f55-b1f3-84fd4064ee55', 'f074efdb-d347-43ff-a4b4-5f392ad7ec9e', '382bc0e8-b136-4176-8fa1-3bb964bcac0f', '876762ff-90c6-4005-b0e3-31913fe02b32', '965e3be1-94c5-45bf-8de6-dc62fe4734e9', 'd19d76c3-490d-4465-990d-4b55d751313b', 'fac0690c-852e-4973-ab55-fc45b0b71f68']
        块: id=181353b2-b3c9-40d1-89ef-ddcb55885187 type=4 children=None keys=['block_id', 'block_type', 'heading2', 'parent_id']
        块: id=b5a375ad-d21d-447f-a10e-e5f8112a3fe4 type=5 children=None keys=['block_id', 'block_type', 'heading3', 'parent_id']
        块: id=cab7197b-9d0e-422b-b833-246608eff3ea type=6 children=None keys=['block_id', 'block_type', 'heading4', 'parent_id']
        块: id=2d07c41b-5ac9-47ad-92a4-7431ac375a7c type=2 children=None keys=['block_id', 'block_type', 'parent_id', 'text']
        块: id=63a03803-a242-4f55-b1f3-84fd4064ee55 type=12 children=None keys=['block_id', 'block_type', 'bullet', 'parent_id']
        块: id=f074efdb-d347-43ff-a4b4-5f392ad7ec9e type=12 children=None keys=['block_id', 'block_type', 'bullet', 'parent_id']
        原始首块: {"block_id": "181353b2-b3c9-40d1-89ef-ddcb55885187", "block_type": 4, "heading2": {"elements": [{"text_run": {"content": "二级标题", "text_element_style": {"bold": false, "inline_code": false, "italic": false, "strikethrough": false, "underline": false}}}], "style": {"align": 1, "folded": false}}, "parent_id": ""}
        行内样式已应用 6 处; 残留 Markdown 标记 0 处
  [飞书] 插入块失败(批 0): code=1770001 msg=invalid param
        children_id=['181353b2-b3c9-40d1-89ef-ddcb55885187', 'b5a375ad-d21d-447f-a10e-e5f8112a3fe4', 'cab7197b-9d0e-422b-b833-246608eff3ea', '2d07c41b-5ac9-47ad-92a4-7431ac375a7c', '63a03803-a242-4f55-b1f3-84fd4064ee55'] 块数=19
        首块={"block_id": "181353b2-b3c9-40d1-89ef-ddcb55885187", "block_type": 4, "heading2": {"elements": [{"text_run": {"content": "二级标题", "text_element_style": {"bold": false, "inline_code": false, "italic": false, "strikethrough": false, "underline": false}}}], "style": {"align": 1, "folded": false}}}
  OK    已插入文档 0 个顶层块

[4.9/5] 测试机器人消息推送（兜底通道）
  [飞书] 已通过机器人消息推送文档链接（手机端会收到通知，点开即达）

================================================================
自检结论
================================================================
✓ 协作者已加入 + 机器人消息可送达 —— 双通道都通，
  新文档既在『与我共享』里，手机端也会直接收到通知。

明细: 共享权限=OK  协作者=OK  消息推送=OK  Markdown转换=OK
================================================================

[5/5] 清理测试文档
  OK    测试文档已删除
