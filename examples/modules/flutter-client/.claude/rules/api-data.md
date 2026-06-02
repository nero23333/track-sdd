# 规则:接口与数据层

> 何时加载:写 / 改 接口、模型、数据层时。
> 客户端**不直连数据库**(裁剪点):所有数据经后端 HTTP 接口取得,与后端**契约对齐**(源文档对齐原则)。

## 1. Dio 统一封装(services/api)

```dart
// services/api/dio_client.dart
Dio buildDio(Ref ref) {
  final dio = Dio(BaseOptions(
    baseUrl: AppConfig.apiBaseUrl,
    connectTimeout: const Duration(seconds: 10),
    receiveTimeout: const Duration(seconds: 10),
  ));
  dio.interceptors.add(InterceptorsWrapper(
    onRequest: (options, handler) {
      // 统一附加鉴权头
      final token = ref.read(tokenStoreProvider).current;
      if (token != null) options.headers['Authorization'] = 'Bearer $token';
      handler.next(options);
    },
    onError: (e, handler) {
      // 统一把 DioException 转成领域异常,上层不感知 Dio
      handler.reject(e.copyWith(error: ApiException.from(e)));
    },
  ));
  return dio;
}

@riverpod
Dio dio(DioRef ref) => buildDio(ref);
```

**为什么**:超时、token、错误归一集中一处;上层只面对领域异常,不依赖 Dio 细节。

## 2. UI 不直接调 Dio

```dart
// ❌ Widget / 状态层里直接 new Dio + 发请求
final res = await Dio().get('/users/1');

// ✅ 经 Repository,Widget 与 Dio 完全解耦
final user = await ref.read(userRepositoryProvider).fetchCurrent();
```

**铁律**:`Dio` 实例只出现在 `services/api` 与 repository 内,Widget / 状态层一律不见 Dio。

## 3. Repository 模式

```dart
// features/user/data/user_repository.dart
class UserRepository {
  UserRepository(this._dio);
  final Dio _dio;

  Future<User> fetchCurrent() async {
    final res = await _dio.get('/users/me');
    // 反序列化交给 freezed 生成的 fromJson
    return User.fromJson(res.data as Map<String, dynamic>);
  }

  Future<User> rename(String name) async {
    final res = await _dio.post('/users/me/rename', data: {'name': name});
    return User.fromJson(res.data as Map<String, dynamic>);
  }
}

@riverpod
UserRepository userRepository(UserRepositoryRef ref) =>
    UserRepository(ref.watch(dioProvider));
```

**为什么**:repository 是「接口契约」的唯一落点,换接口 / 加缓存只动这一层。
> 若后端用统一响应包裹,把「拆包」逻辑收敛在 repository(或一个解包拦截器)里完成,模型只承载业务字段——具体包裹结构以你对接的后端契约为准,本规则不预设字段。

## 4. 模型用 freezed + json_serializable

```dart
// features/user/models/user.dart
@freezed
class User with _$User {
  const factory User({
    required String id,
    required String name,
    @Default(false) bool isActive,
    String? avatarUrl,         // 可空字段显式标注
  }) = _User;

  factory User.fromJson(Map<String, dynamic> json) => _$UserFromJson(json);
}
```

- 字段名 / 类型 / 可空性**严格对齐后端接口契约**;不一致即视为缺陷。
- 模型不可变(`const factory` + `final` 字段),命名遵循 Effective Dart。
- 改模型后需 `dart run build_runner build`(代码生成),但**该命令属编码产物生成,不等于运行验证**。

## 5. 错误处理

```dart
// 状态层用 guard 把异常转成可渲染状态
state = await AsyncValue.guard(() => repo.fetchCurrent());
// repository 中只抛领域异常,由拦截器 / 上层统一兜底
```

## 裁剪点提醒(本规则相关)
- **不写 SQL、不建表、不造种子数据**;`db-query` / `snowflake-id` / `bcrypt-hash` Skill 在本模块**不适用**。
- 接口联通(真正发请求)**不在编码阶段做**;由用户验收时在真机 / 模拟器手动走查,或后端侧自行验证。

## 编码阶段自检(不运行)
- [ ] Dio 只在 services/api 与 repository 出现。
- [ ] 每个接口有对应 repository 方法,Widget / 状态层不见 Dio。
- [ ] 模型字段与后端契约逐字段对齐(名称 / 类型 / 可空)。
- [ ] 模型不可变,经 freezed + json_serializable 生成,无手写易错解析。
- [ ] 异常在 repository 收敛为领域异常,上层不感知 Dio。
