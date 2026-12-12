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
  OK    document_id = AbFedxtvPo7HQBxTsZmcDfb0n3d
       链接 https://bytedance.feishu.cn/docx/AbFedxtvPo7HQBxTsZmcDfb0n3d

[4/5] 设置共享权限 + 把你加为协作者
  [飞书] 已设置组织内可编辑，文档将出现在你的飞书里并可编辑
  [飞书] 已把你加为协作者（open_id ou_36afd…），文档将出现在你的飞书里
  [飞书] 协作者校验(第1次): 共 2 个协作者，命中 ✓
  [飞书] 原始响应: {'code': 0, 'data': {'items': [{'member_id': 'ou_36afdeb8f9f6a6a20782af93caa5ef55', 'member_type': 'openid', 'perm': 'full_access', 'perm_type': 'container'}, {'member_id': 'cli_aaa8550a26389cd2', 'member_type': 'appid', 'perm': 'full_access', 'perm_type': 'container'}]}, 'msg': 'Success'}

[4.8/5] 测试 Markdown → Block 官方转换接口
  OK    转换成功: 19 个块, 11 个顶层块
        first_level_block_ids = ['c236d933-d6de-48c7-9551-ca7e9201c568', 'b7a339d7-96cc-4da9-8668-0eb3f9250ef4', '9eac7473-d91e-4d53-8001-12ec0cbbf215', 'e879ca2d-15be-4ccc-946e-16c60f1e65ad', 'e6f6c44d-f1e1-485f-8ad4-fbf9cd8635c1', 'fa3f72e4-1af9-4f28-b82e-685553d6bf6d', '9d7bc230-d107-43a0-baa8-e8290671c742', 'eef3f6e0-ab28-4a3b-98e3-1a82472d8b26', '601135c2-236c-48af-925d-0235f11101cd', '69eb4e95-af34-46aa-a544-37e39724db4e', '723d7603-cafd-4475-bff9-50d1f0f43813']
        块: id=c236d933-d6de-48c7-9551-ca7e9201c568 type=4 children=None keys=['block_id', 'block_type', 'heading2', 'parent_id']
        块: id=b7a339d7-96cc-4da9-8668-0eb3f9250ef4 type=5 children=None keys=['block_id', 'block_type', 'heading3', 'parent_id']
        块: id=9eac7473-d91e-4d53-8001-12ec0cbbf215 type=6 children=None keys=['block_id', 'block_type', 'heading4', 'parent_id']
        块: id=e879ca2d-15be-4ccc-946e-16c60f1e65ad type=2 children=None keys=['block_id', 'block_type', 'parent_id', 'text']
        块: id=e6f6c44d-f1e1-485f-8ad4-fbf9cd8635c1 type=12 children=None keys=['block_id', 'block_type', 'bullet', 'parent_id']
        块: id=fa3f72e4-1af9-4f28-b82e-685553d6bf6d type=12 children=None keys=['block_id', 'block_type', 'bullet', 'parent_id']
        原始首块: {"block_id": "c236d933-d6de-48c7-9551-ca7e9201c568", "block_type": 4, "heading2": {"elements": [{"text_run": {"content": "二级标题", "text_element_style": {"bold": false, "inline_code": false, "italic": false, "strikethrough": false, "underline": false}}}], "style": {"align": 1, "folded": false}}, "parent_id": ""}
        行内样式已应用 6 处; 残留 Markdown 标记 0 处
  [飞书] descendants 插入失败: code=1770041 msg=open schema mismatch
        children_id=['tmp_block_0', 'tmp_block_1', 'tmp_block_2', 'tmp_block_3', 'tmp_block_4'] 块数=19
        → 改用 children 接口逐块写入（行内样式同样保留）
  [飞书] 平层写入完成: 10 个块
  OK    已插入文档 10 个块
        读回文档共 11 个块
        读回后残留 Markdown 标记: 0 处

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
