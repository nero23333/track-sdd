# 规则:状态管理

> 何时加载:写 / 改 状态层(notifier / bloc / controller)、状态时。
> **状态管理为选型示例,非铁律**:Riverpod / Bloc / Provider 均为社区主流方案。本模块只要求「**选定一种,全模块保持一致**」,不混用多套业务态方案。下文以 **Riverpod** 给出示例;若团队选 Bloc,组织方式对应替换,原则不变。

## 0. 通用原则(不依赖具体方案)

无论选哪套状态库,以下三条始终成立:

- **UI 与业务分离**:Widget 只「读状态 + 发意图」,不写校验 / 网络 / 数据转换。
- **状态尽量不可变**:用 freezed 模型或库提供的不可变状态承载。
- **资源按生命周期释放**:库内创建的订阅 / 定时器 / 控制器,用库的销毁钩子清理;Widget 本地控制器在 `dispose()` 释放。

## 1. 状态层组织(Riverpod 示例)

- 按 feature 放在 `features/<feature>/state/`。
- 异步业务流程用 `AsyncNotifier`(配 `riverpod_annotation` 代码生成)。
- 状态类型尽量是 freezed 不可变模型或 `AsyncValue<T>`。

```dart
// features/user/state/user_controller.dart
@riverpod
class UserController extends _$UserController {
  @override
  Future<User> build() async {
    // 首次读取从 repository 拉,不在 Widget 里拉
    return ref.watch(userRepositoryProvider).fetchCurrent();
  }

  Future<void> rename(String name) async {
    state = const AsyncLoading();
    state = await AsyncValue.guard(
      () => ref.read(userRepositoryProvider).rename(name),
    );
  }
}
```

**为什么**:业务流程集中在状态层,可单测、可复用,Widget 保持纯展示。
> Bloc 选型下,等价物是 `Bloc` / `Cubit`:事件 → 状态,业务同样不进 Widget。

## 2. UI 只读状态 + 发意图

```dart
// ✅ Widget 读状态、调意图方法,自己不含业务
class RenameButton extends ConsumerWidget {
  const RenameButton({super.key, required this.name});
  final String name;
  @override
  Widget build(BuildContext context, WidgetRef ref) {
    return ElevatedButton(
      // 发意图:把"做什么"交给状态层
      onPressed: () => ref.read(userControllerProvider.notifier).rename(name),
      child: Text(AppLocalizations.of(context)!.rename),
    );
  }
}
```

**do**:订阅读、调意图方法。
**don't**:在 `onPressed` 里写校验规则、拼请求、做数据转换——这些进状态层 / repository。

## 3. 订阅 / 取值 / 副作用的边界(Riverpod 示例)

| API | 场景 |
| --- | --- |
| `ref.watch` | build 内订阅,状态变了重建 |
| `ref.read` | 事件回调里一次性取值 / 发意图(不订阅) |
| `ref.listen` | 状态变化触发副作用(弹 SnackBar、导航) |

```dart
// ❌ 在 build 里 read 然后期待刷新(不会重建)
final user = ref.read(userControllerProvider);
// ✅ build 内订阅
final user = ref.watch(userControllerProvider);
```

## 4. 业务逻辑不进 Widget

```dart
// ❌ Widget 里做业务判断 + 网络
if (name.length < 2) { showError(); }
await dio.post('/users/me/rename', data: {'name': name});

// ✅ 校验与请求都在状态层 / repository,Widget 只触发
ref.read(userControllerProvider.notifier).rename(name);
```

## 5. 资源释放

```dart
// 状态库内创建的资源,用其销毁钩子清理(Riverpod 示例)
@riverpod
Stream<int> ticker(TickerRef ref) {
  final controller = StreamController<int>();
  final timer = Timer.periodic(const Duration(seconds: 1), (t) => controller.add(t.tick));
  ref.onDispose(() {
    timer.cancel();
    controller.close();
  });
  return controller.stream;
}
```

- Widget 本地的 `TextEditingController` / `ScrollController` / `AnimationController` 一律在 `dispose()` 释放(铁律 4)。
- 状态库内创建的订阅 / 定时器用库的销毁钩子(Riverpod `ref.onDispose`,Bloc `close()`)清理。

## 编码阶段自检(不运行)
- [ ] 全模块只用一套状态方案,无第二套业务态混入。
- [ ] Widget 只「读状态 + 发意图」,不含业务。
- [ ] 校验 / 网络 / 转换都在状态层或 repository。
- [ ] 异步态用不可变状态 / `AsyncValue` 承载错误。
- [ ] 所有自建资源在 `dispose()` 或库的销毁钩子中释放。
