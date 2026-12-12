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
  OK    document_id = A9XPdRsiHofNaexKtJUcG761nRf
       链接 https://bytedance.feishu.cn/docx/A9XPdRsiHofNaexKtJUcG761nRf

[4/5] 设置共享权限 + 把你加为协作者
  [飞书] 已设置组织内可编辑，文档将出现在你的飞书里并可编辑
  [飞书] 已把你加为协作者（open_id ou_36afd…），文档将出现在你的飞书里
  [飞书] 协作者校验(第1次): 共 2 个协作者，命中 ✓
  [飞书] 原始响应: {'code': 0, 'data': {'items': [{'member_id': 'cli_aaa8550a26389cd2', 'member_type': 'appid', 'perm': 'full_access', 'perm_type': 'container'}, {'member_id': 'ou_36afdeb8f9f6a6a20782af93caa5ef55', 'member_type': 'openid', 'perm': 'full_access', 'perm_type': 'container'}]}, 'msg': 'Success'}

[4.8/5] 测试 Markdown → Block 官方转换接口
  OK    转换成功: 19 个块, 11 个顶层块
        first_level_block_ids = ['57cce444-76f5-49da-9288-691a8e4e6ceb', '741609b2-fb7b-4213-a78a-9bf72a79a3b2', '59d99500-da66-480f-b95b-9d499b2995e2', '0af8bb5e-209e-4cd4-abad-21dee5ba029f', 'f59cdb4c-5e59-4045-a65c-0e9784bfb93a', '59bc2400-d59d-4613-a52b-728c03023d0e', '98d1d4a6-8d0a-40e8-b022-1eb61bd6abbe', 'b334ed2f-b30c-4062-ab54-029bd49a20d2', 'fa00a08e-2358-4bf8-b28f-e8dfd9bb2e69', '2b142e11-4ff6-4c8d-9d17-d20cab5114ed', '97207f83-187a-4c9a-891c-237013760330']
        块: id=57cce444-76f5-49da-9288-691a8e4e6ceb type=4 children=None keys=['block_id', 'block_type', 'heading2', 'parent_id']
        块: id=741609b2-fb7b-4213-a78a-9bf72a79a3b2 type=5 children=None keys=['block_id', 'block_type', 'heading3', 'parent_id']
        块: id=59d99500-da66-480f-b95b-9d499b2995e2 type=6 children=None keys=['block_id', 'block_type', 'heading4', 'parent_id']
        块: id=0af8bb5e-209e-4cd4-abad-21dee5ba029f type=2 children=None keys=['block_id', 'block_type', 'parent_id', 'text']
        块: id=f59cdb4c-5e59-4045-a65c-0e9784bfb93a type=12 children=None keys=['block_id', 'block_type', 'bullet', 'parent_id']
        块: id=59bc2400-d59d-4613-a52b-728c03023d0e type=12 children=None keys=['block_id', 'block_type', 'bullet', 'parent_id']
        原始首块: {"block_id": "57cce444-76f5-49da-9288-691a8e4e6ceb", "block_type": 4, "heading2": {"elements": [{"text_run": {"content": "二级标题", "text_element_style": {"bold": false, "inline_code": false, "italic": false, "strikethrough": false, "underline": false}}}], "style": {"align": 1, "folded": false}}, "parent_id": ""}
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
