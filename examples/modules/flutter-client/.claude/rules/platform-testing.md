# 规则:平台与测试(裁剪点重申)

> 何时加载:涉及测试、验证、提交前自检时。
> 本规则核心:讲清**本框架对 Flutter 客户端的裁剪点**,并界定测试边界。

## 1. 裁剪点(纯客户端不适用 / 需替换)

| 框架能力 | 对 Flutter 客户端 | 说明 |
| --- | --- | --- |
| `db-query` / `snowflake-id` / `bcrypt-hash` Skill | **不适用** | 客户端不直连 DB、不建表、不造 ID / 哈希 |
| DDL / 种子数据 / `test-data` SQL 约束 | **不适用** | 无数据库层,数据全经后端 HTTP |
| `api-test` Skill(HTTP 后端) | **替换** | 接口联通由用户在真机 / 模拟器手动走查 |
| 后端单测 + SQL 断言 | **替换** | 改用 Flutter widget / integration test |

> **仍然适用(不可裁剪)**:规格先行、人工门控、多 Agent 协同、编码与运行时验证分离、源文档对齐、提交规范、按业务方向横切拆 Task。

## 2. 测试体系:Flutter 自己的两层

- **widget test**(`test/`):验单个 / 组合 Widget 的渲染与交互,用 `WidgetTester` + `pumpWidget`,依赖用假实现 / override 注入,不发真实请求。
- **integration test**(`integration_test/`):端到端跑真实 App,验跨页流程。

```dart
// test/user_header_test.dart —— 仅"编写",编码阶段不执行
testWidgets('UserHeader 显示用户名', (tester) async {
  await tester.pumpWidget(
    const MaterialApp(home: UserHeader(name: 'Ada')),
  );
  expect(find.text('Ada'), findsOneWidget);
});
```

> 状态库各有测试注入方式(如 Riverpod 的 `ProviderScope.overrides`、Bloc 的 `blocTest`):用假 repository / 假状态注入,**不发真实请求**。

## 3. 编码与运行时验证分离(再次强调)

- **编码阶段**:可以**编写**测试代码,但**不** `flutter test`、**不** `flutter run`、**不**编译、**不**连真机 / 模拟器、**不**发请求。
- **验收阶段**:由**用户手动**在真机 / 模拟器执行:
  1. `flutter pub get` 拉依赖;
  2. `dart run build_runner build`(若改了 freezed / 注解模型);
  3. `flutter analyze`(以 `flutter_lints` 零告警为门槛);
  4. `flutter test` / `flutter test integration_test`;
  5. `flutter run` 实机走查关键流程与接口联通。

**为什么**:AI 编码阶段不持有真实环境 / token / 设备,运行类验证一律交人工门控,避免假绿。

## 4. 静态自检清单(编码阶段必过,纯静态)

- [ ] **import 正确**:所有引用的类 / 组件 / 状态对象均有对应 import,无遗漏、无多余。
- [ ] **引用真实存在**:调用的状态对象、repository 方法、Widget、路由名在代码库中真实定义,非臆造。
- [ ] **lint 友好**:符合 `flutter_lints`(const 用满、无未使用 import、命名合规),预期 `flutter analyze` 零告警。
- [ ] **模型与接口字段一致**:freezed 模型字段(名称 / 类型 / 可空)与后端契约逐项对齐。
- [ ] **状态方案统一**:全模块单一状态方案,无第二套业务态混入。
- [ ] **资源释放齐全**:controller / stream / animation 有 `dispose()` 或库的销毁钩子。
- [ ] **context 安全**:跨 async gap 前有 `context.mounted` 检查。
- [ ] **文案走 l10n**:无硬编码用户可见字符串。
- [ ] **代码生成产物声明**:若改了 freezed / 注解,已在交付说明里提示用户跑 `build_runner`。

## 5. 提交

- 遵循根目录 `.claude/CLAUDE.md` 的提交规范。
- 任务标签 `[APP]` / `[APP/<feature>]`;提交信息说明本次属编码产物,运行验证待用户验收。
