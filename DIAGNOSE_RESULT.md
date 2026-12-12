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
  OK    document_id = QBj5dAXoTocSXPxU0v3c86fZnSf
       链接 https://bytedance.feishu.cn/docx/QBj5dAXoTocSXPxU0v3c86fZnSf

[4/5] 设置共享权限 + 把你加为协作者
  [飞书] 已设置组织内可编辑，文档将出现在你的飞书里并可编辑
  [飞书] 已把你加为协作者（open_id ou_36afd…），文档将出现在你的飞书里
  [飞书] 协作者校验(第1次): 共 2 个协作者，命中 ✓
  [飞书] 原始响应: {'code': 0, 'data': {'items': [{'member_id': 'cli_aaa8550a26389cd2', 'member_type': 'appid', 'perm': 'full_access', 'perm_type': 'container'}, {'member_id': 'ou_36afdeb8f9f6a6a20782af93caa5ef55', 'member_type': 'openid', 'perm': 'full_access', 'perm_type': 'container'}]}, 'msg': 'Success'}

[4.8/5] 测试 Markdown → Block 官方转换接口
  OK    转换成功: 19 个块, 11 个顶层块
        first_level_block_ids = ['2e9a1a4b-9060-4e53-b3fe-b3e6c7a7f246', '3cf5199a-debc-4c6b-83c2-370562f510d3', 'ca31db36-3d6c-42ad-b974-4f4beb68bb30', '6376bf11-957d-460a-93e3-3ec297013521', '533d7429-ca44-482e-abd0-50176e50ad9e', 'cf58c17d-7142-4401-a56c-c9fea9b2c904', 'ba4356ba-ac6a-4363-850e-ef4dc7dbaf1c', '916190fb-b744-40aa-9399-9b9e725a5679', '92d59be3-5ba2-423f-a292-8b3fbeb45c90', '0ef3aa50-7f05-4038-a16b-bc0c4f144d63', '46b6524a-2716-4a13-ad28-b94db5c9c48c']
        块: id=2e9a1a4b-9060-4e53-b3fe-b3e6c7a7f246 type=4 children=None keys=['block_id', 'block_type', 'heading2', 'parent_id']
        块: id=3cf5199a-debc-4c6b-83c2-370562f510d3 type=5 children=None keys=['block_id', 'block_type', 'heading3', 'parent_id']
        块: id=ca31db36-3d6c-42ad-b974-4f4beb68bb30 type=6 children=None keys=['block_id', 'block_type', 'heading4', 'parent_id']
        块: id=6376bf11-957d-460a-93e3-3ec297013521 type=2 children=None keys=['block_id', 'block_type', 'parent_id', 'text']
        块: id=533d7429-ca44-482e-abd0-50176e50ad9e type=12 children=None keys=['block_id', 'block_type', 'bullet', 'parent_id']
        块: id=cf58c17d-7142-4401-a56c-c9fea9b2c904 type=12 children=None keys=['block_id', 'block_type', 'bullet', 'parent_id']
        原始首块: {"block_id": "2e9a1a4b-9060-4e53-b3fe-b3e6c7a7f246", "block_type": 4, "heading2": {"elements": [{"text_run": {"content": "二级标题", "text_element_style": {"bold": false, "inline_code": false, "italic": false, "strikethrough": false, "underline": false}}}], "style": {"align": 1, "folded": false}}, "parent_id": ""}
        行内样式已应用 6 处; 残留 Markdown 标记 0 处
  [飞书] 插入块失败(批 0): code=1770001 msg=invalid param
        children_id=['tmp_block_0', 'tmp_block_1', 'tmp_block_2', 'tmp_block_3', 'tmp_block_4'] 块数=19
        首块={"block_type": 4, "heading2": {"elements": [{"text_run": {"content": "二级标题", "text_element_style": {"bold": false, "inline_code": false, "italic": false, "strikethrough": false, "underline": false}}}], "style": {"align": 1, "folded": false}}, "block_id": "tmp_block_0", "children": []}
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
