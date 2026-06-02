# 规则:Widget 结构

> 何时加载:写 / 改 Widget、页面、布局时。
> 本规则对齐 Effective Dart 与 Flutter 官方 `flutter_lints`。

## 1. Stateless 还是 Stateful?

- **优先 `StatelessWidget`**:无本地生命周期状态的展示组件(官方推荐)。
- **`StatefulWidget`**:**仅**当需要本地、与业务无关的 UI 态(动画、`TextEditingController`、`ScrollController`、焦点)。业务态**不**放 `State`。
- 读取应用状态时,用所选状态库提供的组件 / 订阅方式(详见 `state-management.md`),业务数据不进 `State`。

```dart
// ❌ 用 StatefulWidget + setState 管业务数据
class UserPage extends StatefulWidget { ... }
class _UserPageState extends State<UserPage> {
  User? user; // 业务态泄漏进 Widget
  void load() async { user = await api.fetch(); setState(() {}); } // 网络进了 Widget
}

// ✅ 业务态交给状态层,Widget 只渲染
class UserPage extends StatelessWidget {
  const UserPage({super.key});
  @override
  Widget build(BuildContext context) {
    // 通过所选状态库订阅(示例见 state-management.md)
    return const UserView();
  }
}
```

**为什么**:业务态留在 Widget 会导致逻辑无法测试、无法复用。本地 UI 态(动画 / 输入控制器)才是 `State` 的职责。

## 2. 组件拆分:抽组件而非抽方法

```dart
// ❌ 用 _buildXxx 方法切分(整棵子树仍随父级重建,无法标 const)
Widget _buildHeader() => Row(children: [ ... ]);

// ✅ 抽成独立 const 组件,边界清晰、可独立重建
class UserHeader extends StatelessWidget {
  const UserHeader({super.key, required this.name});
  final String name;
  @override
  Widget build(BuildContext context) => Row(children: [Text(name)]);
}
```

**do**:超过约 3 层嵌套或可复用片段 → 提取独立 Widget。
**don't**:用一长串 `_buildXxx()` 私有方法假装拆分——这种子树无法标 `const`,且随父级整体重建。

## 3. 优先 `const` 构造器

```dart
// ❌
return Padding(padding: EdgeInsets.all(16), child: SizedBox(height: 8));
// ✅ 常量子树标 const,跳过重建
return const Padding(padding: EdgeInsets.all(16), child: SizedBox(height: 8));
```

**为什么**:官方 lint `prefer_const_constructors`——`const` Widget 实例复用,跳过 rebuild。能 `const` 必 `const`。

## 4. 避免深层嵌套

- 抽组件、用 `Spacer` / 合理留白、用 `ListView.builder` 而非手堆超长 `Column`。
- 一个 `build` 方法理想控制在一屏内可读;过长即拆。

## 5. BuildContext 跨 async gap 安全

```dart
// ❌ await 后 context 可能已失效
onPressed: () async {
  await save();
  Navigator.of(context).pop(); // 危险
}

// ✅ 用前检查 mounted(官方 use_build_context_synchronously)
onPressed: () async {
  await save();
  if (!context.mounted) return;
  Navigator.of(context).pop();
}
```

**为什么**:官方 lint `use_build_context_synchronously`——异步返回后 Widget 可能已 unmount,使用旧 `context` 会抛异常或行为异常。

## 6. 命名与文案

- 命名遵循 Effective Dart:组件类型 `UpperCamelCase`、成员 `lowerCamelCase`、文件 `snake_case`(如 `user_header.dart`)。
- 用户可见文案走 l10n:

```dart
// ❌ Text('保存')
// ✅ Text(AppLocalizations.of(context)!.save)
```

## 编码阶段自检(不运行)
- [ ] 选对 Stateless / Stateful;业务态不进 `State`。
- [ ] 无业务逻辑、无网络调用进 Widget。
- [ ] 常量子树已加 `const`(满足 `prefer_const_constructors`)。
- [ ] 拆分用独立组件,而非 `_buildXxx` 方法。
- [ ] 每个 await 后的 context 使用前有 `context.mounted` 检查。
- [ ] 文件名 `snake_case`、类型 `UpperCamelCase`。
- [ ] 用户可见文案均走 l10n。
