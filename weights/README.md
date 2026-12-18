# 权重（共享目录说明）

本方向不涉及模型权重：评测对象是远程沙盒服务，没有本地权重文件。

保留本目录仅为遵循 `sota_real` 系列的目录约定；如未来接入需要本地权重的方案（例如自建镜像构建产物），
优先放方案目录 `methods/<name>/weights/`（`paths.method_weights_dir(name)`，已 gitignore），
并在 `docs/upstream/README.md` 记录来源、大小与许可。`weights/` 默认不入库。
