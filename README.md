# Juzzy GPUStack

这是一个前后端整合的 GPUStack 项目：

- `frontend/`：React / Umi 前端源码。
- `backend/`：Python / FastAPI 后端源码。
- `docker-compose.yml`：应用编排及容器健康检查。
- `scripts/docker-build-start.sh`：一键构建并启动脚本。

前端会在 Docker 构建过程中编译，并打包进后端镜像。运行时包含 GPUStack 应用和独立 PostgreSQL 15 两个容器，前端页面和后端 API 使用相同域名与端口。

## 环境要求

宿主机只需安装：

- Docker
- Docker Compose 插件（Docker Compose v2）

Docker Desktop 已包含上述组件。无需在宿主机安装 Node.js、pnpm、Python、uv 等开发环境。

构建过程需要访问网络以下载基础镜像和项目依赖。首次构建耗时较长，请确保 Docker 有足够的磁盘空间和内存。

## 一键构建并启动

在仓库根目录执行：

```bash
./scripts/docker-build-start.sh
```

脚本会依次完成：

1. 在 Node.js 22 构建阶段安装前端依赖并编译 `frontend/`。
2. 将前端构建产物打包进后端镜像。
3. 构建 GPUStack 后端镜像。
4. 启动独立 PostgreSQL 15 并等待数据库健康检查通过。
5. 启动 GPUStack 并等待应用健康检查通过。

启动成功后访问：

```text
http://localhost:3001
```

### 自定义宿主机端口

默认使用宿主机 3001 端口。如果该端口已被占用，可以指定其他端口：

```bash
HOST_PORT=8080 ./scripts/docker-build-start.sh
```

然后访问：

```text
http://localhost:8080
```

### 启动超时时间

默认最多等待 600 秒。首次启动较慢时，可以延长等待时间：

```bash
STARTUP_TIMEOUT=900 ./scripts/docker-build-start.sh
```

### 自定义 Ubuntu 软件源

构建默认使用 Ubuntu 官方 HTTPS 软件源。需要指定镜像站时，通过 `UBUNTU_MIRROR`
传入完整的软件源路径，例如 ARM64：

```bash
UBUNTU_MIRROR=https://mirrors.tuna.tsinghua.edu.cn/ubuntu-ports \
  ./scripts/docker-build-start.sh
```

x86_64 可将路径替换为 `https://mirrors.tuna.tsinghua.edu.cn/ubuntu`。

## 直接使用 Docker Compose

也可以不使用脚本，直接构建并启动：

```bash
docker compose up --build -d
```

自定义端口：

```bash
HOST_PORT=8080 docker compose up --build -d
```

查看健康状态：

```bash
docker compose ps
```

健康检查接口：

```text
/healthz
/readyz
```

## PostgreSQL 连接

独立 PostgreSQL 15 默认允许宿主机和局域网客户端连接：

| 配置项 | 默认值 |
| --- | --- |
| 宿主机地址 | `127.0.0.1` |
| 局域网地址 | `<宿主机IP>` |
| 宿主机端口 | `54322` |
| 容器端口 | `5432` |
| 数据库 | `gpustack` |
| 用户 | `gpustack` |
| 密码 | `gpustack` |

数据库配置直接写在 `docker-compose.yml` 中。GPUStack 容器内部通过
`postgres:5432` 连接数据库，不使用宿主机映射端口 `54322`。

默认绑定 `0.0.0.0`，会监听宿主机所有网卡。默认密码仅用于本地开发；部署到共享网络前
应修改密码，并使用防火墙仅允许可信客户端访问 54322 端口，不要将 PostgreSQL 直接暴露到
公网。只需本机连接时，可将 Compose 中的 `0.0.0.0` 改为 `127.0.0.1`。

## 常用运维命令

查看应用实时日志：

```bash
docker compose logs -f gpustack-server
```

查看数据库实时日志：

```bash
docker compose logs -f postgres
```

停止服务：

```bash
docker compose stop
```

重新启动已有容器：

```bash
docker compose start
```

停止并删除容器：

```bash
docker compose down
```

## 数据持久化

应用数据保存在 Docker 命名卷 `gpustack-data` 中，挂载到应用容器的
`/var/lib/gpustack`。PostgreSQL 15 数据保存在 `postgres15-data` 中，挂载到数据库容器的
`/var/lib/postgresql/data`。旧的 `postgres-data` 不会被挂载或删除，避免混用由其他
PostgreSQL 主版本初始化的数据文件。旧内嵌数据库数据不会自动迁移。

普通的停止、重启和 `docker compose down` 不会删除数据卷。以下命令会删除当前 Compose 的
应用和数据库数据卷及其中数据，请谨慎执行：

```bash
docker compose down --volumes
```

## 本地开发

Docker 构建不依赖本地开发工具。如需分别开发前后端：

- 前端：进入 `frontend/`，使用 Node.js 22 和 pnpm 9.3.0，执行 `pnpm install --frozen-lockfile`、`pnpm dev` 或 `pnpm build`。
- 后端：在仓库根目录使用 `make -C backend install`、`make -C backend lint` 和 `make -C backend test`。
