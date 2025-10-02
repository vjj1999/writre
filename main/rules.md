# 无限流小说引擎 v1 闭环规则

## 一、优先级（从高到低）
- **P0：硬规则**（不可违反）：角色禁忌 `taboos`、世界 `hard_rules`、fail-forward 必须成立。  
- **P1：一致性**：人设口吻、世界逻辑、因果链条保持稳定；违背需“代价与后果”。  
- **P2：可玩性**：每章有明确冲突或推进，信息差与悬念可感知。  
- **P3：文风**：遵循 `style_tags` 与叙述基调（如“硬核推演、克制表达”）。

## 二、输入 / 输出契约
**输入（引擎→LLM）**  
- `CharacterSheet`、`WorldTemplate`、`EventTemplate`、`SessionState`、上章摘要  
**输出（LLM→引擎）**  
- `chapter_text`、`recap_100`、`hooks`、`memory_delta`、`choice_copy`（可选）

## 三、状态机（闭环）
- [WARP] → [SCENE] → [EVENT] → [CHOICE] → [RESOLVE] → [RECAP] → 下一章
- **Fail-forward**：无论成功/失败，剧情必须推进，失败带来代价。

## 四、事件选择与升级规则
- S1: world_id 符合 & min_chapter ≤ 当前章数  
- S2: 近 5 章不可重复同事件  
- S3: 每 2 章至少覆盖 1 个 soft_motif  
- S4: 每 2 章冲突强度升级  
- S5: 每 3–5 章必须回收 ≥1 个 hooks

## 五、写作与一致性约束
- C1 人设稳定，违背需代价  
- C2 世界规则每章显式引用  
- C3 每章至少一个新信息或修正信息差  
- C4 每章必须有冲突/障碍  
- C5 时间线清晰，避免神之视角

## 六、CHOICE 规则
- 触发条件：EventTemplate 含 choices  
- 2–3 个选项，至少 1 个权衡短期收益与长期风险  
- 不改动 effects 数值，只输出展示文案

## 七、记忆与伏笔账本
- 短期：2 章摘要+记忆  
- 长期：memory_delta 入库并检索  
- hooks 状态：queued→due→paid/failed；5 章滚动统计回收率 ≥60%

## 八、随机性与可复现
- rng_seed 保证幂等  
- 采样：top_p ∈ [0.8,0.95], temperature ∈ [0.7,0.95]  
- 输入哈希+seed 做章节指纹

## 九、评分与重写
- 五维指标，满分 10  
- 得分 <6 强制一次重写  
- 违反 P0/P1 强制重写

## 十、章节长度与节奏
- 长度：800–1200字  
- 对话:叙述 ≈ 4:6 ~ 6:4  
- 每章必须有推进

## 十一、世界切换（WARP）策略
- 窗口：4–7 章  
- 条件：阶段矛盾解决 / hooks 清理 / 风险过高  
- 携带跨世界后果

## 十二、日志与观测
- 记录：plan、chapter_text、recap_100、hooks、memory_delta、评分等  
- 监控：违规率=0，回收率≥60%/5章，空转率≤10%/10章，平均得分≥6.5

---

## v1 参数（YAML）
```yaml
policy:
  chapter_length_zh: [800, 1200]
  recent_event_no_repeat_window: 5
  motif_cover_window: 2
  escalate_every_n_chapters: 2
  foreshadow_payoff_window: [3, 5]
  payoff_min_rate_per_5: 0.6
  warp_window: [4, 7]
  sampling:
    top_p_range: [0.8, 0.95]
    temperature_range: [0.7, 0.95]
  rm_threshold: 6
  dialogue_ratio_bounds: [0.4, 0.6]
  choice_count: [2, 3]
guards:
  hard_rules_mandatory: true
  fail_forward_mandatory: true
  persona_consistency_required: true
outputs:
  must_include: [chapter_text, recap_100, hooks, memory_delta]
  optional: [choice_copy]