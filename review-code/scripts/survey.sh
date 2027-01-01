#!/usr/bin/env bash
# 仓库指纹：review 开始前的勘察，一次输出规模、栈识别、配置、热点与体量异常文件。
# 只读，不写盘，不改仓库。用法：sh survey.sh [仓库路径]
set -u

root=${1:-.}
cd "$root" 2>/dev/null || { echo "路径不可访问: $root"; exit 1; }

EXCLUDES='-path */.git/* -o -path */node_modules/* -o -path */.build/* -o -path */dist/* -o -path */build/* -o -path */target/* -o -path */__pycache__/* -o -path */.venv/* -o -path */venv/* -o -path */vendor/* -o -path */.next/* -o -path */.nuxt/* -o -path */Pods/* -o -path */DerivedData/* -o -path */.pnpm-store/* -o -path */.yarn/* -o -path */.cache/* -o -path */coverage/* -o -path */.turbo/* -o -path */.gradle/* -o -path */bin/* -o -path */obj/*'

code_files() {
  find . -type f \( -name '*.ts' -o -name '*.tsx' -o -name '*.js' -o -name '*.jsx' \
    -o -name '*.swift' -o -name '*.java' -o -name '*.py' -o -name '*.go' -o -name '*.kt' \
    -o -name '*.rs' -o -name '*.c' -o -name '*.cc' -o -name '*.h' -o -name '*.cpp' \
    -o -name '*.rb' -o -name '*.php' -o -name '*.cs' -o -name '*.scala' -o -name '*.vue' \
    -o -name '*.m' -o -name '*.mm' \) \
    ! \( $EXCLUDES \) 2>/dev/null
}

echo "== 仓库 =="
echo "路径: $(pwd)"
if git rev-parse --git-dir >/dev/null 2>&1; then
  echo "分支: $(git rev-parse --abbrev-ref HEAD)  HEAD: $(git rev-parse --short HEAD)"
  dirty=$(git status --porcelain 2>/dev/null | wc -l | tr -d ' ')
  echo "未提交改动: ${dirty} 个文件"
else
  echo "非 git 仓库（无历史可参考，热点分析跳过）"
fi
if [ -f AGENTS.md ]; then echo "仓库约定: 存在 AGENTS.md（先读，项目规则优先于任何通用判据）"; fi
if [ -d docs ]; then echo "文档目录: docs/ ($(find docs -name '*.md' | wc -l | tr -d ' ') 篇)"; fi

echo
echo "== 规模（按扩展名）=="
code_files | sed 's/.*\.//' | sort | uniq -c | sort -rn | head -12
total=$(code_files | wc -l | tr -d ' ')
loc=$(code_files | xargs wc -l 2>/dev/null | tail -1 | awk '{print $1}')
echo "代码文件: $total  总行数: ${loc:-?}"
tests=$(code_files | grep -Eci '(test|spec|_test|Tests)\b' | tr -d ' ')
echo "疑似测试文件: $tests"

echo
echo "== 栈识别（命中即打标）=="
mark() { [ -e "$2" ] && echo "  $1 <- $2"; }
mark "react/vue/前端 SPA" package.json
  if [ -e package.json ]; then
    for k in react vue svelte next nuxt vite webpack typescript express fastify koa nestjs prisma; do
      grep -q "\"$k\"" package.json 2>/dev/null && echo "    依赖: $k"
    done
  fi
mark "swift/apple" Package.swift
mark "swift/apple" ./*.xcodeproj
mark "swift/apple" ./*.xcworkspace
mark "java/jvm-gradle" build.gradle
mark "java/jvm-gradle" build.gradle.kts
mark "java/jvm-maven" pom.xml
mark "kotlin" build.gradle.kts
mark "python" pyproject.toml
mark "python" setup.py
mark "python" requirements.txt
mark "python" Pipfile
mark "go" go.mod
mark "rust" Cargo.toml
mark "ruby" Gemfile
mark "php" composer.json
mark "c#" ./*.sln

echo
echo "== 构建 / 质量 / CI 配置 =="
for f in tsconfig.json .eslintrc .eslintrc.js .eslintrc.json eslint.config.js eslint.config.mjs .prettierrc \
         vitest.config.ts jest.config.js vite.config.ts next.config.js \
         .swift-format .swiftlint.yml Package.swift .xcodegen \
         pom.xml checkstyle.xml spotless.gradle .editorconfig \
         pyproject.toml ruff.toml .flake8 mypy.ini setup.cfg tox.ini \
         go.mod .golangci.yml Makefile Dockerfile docker-compose.yml \
         .github/workflows .gitlab-ci.yml Jenkinsfile \
         AGENTS.md CONTRIBUTING.md .pre-commit-config.yaml; do
  [ -e "$f" ] && echo "  有: $f"
done

echo
echo "== 入口候选（人工确认哪个是真的）=="
find . -maxdepth 3 -type f \( -name 'main.*' -o -name 'index.*' -o -name 'app.*' -o -name 'App.swift' \
  -o -name 'Application.java' -o -name '__main__.py' -o -name 'manage.py' -o -name 'server.*' \) \
  ! \( $EXCLUDES \) ! -path './.*' 2>/dev/null | head -15

echo
echo "== 最近改动的热点（近 180 天，按改动次数）=="
if git rev-parse --git-dir >/dev/null 2>&1; then
  git log --since='180 days ago' --pretty=format: --name-only --no-merges 2>/dev/null \
    | grep -v '^$' | sort | uniq -c | sort -rn | head -15
else
  echo "  跳过"
fi

echo
echo "== 体量异常文件（行数 top 12，通常意味着职责过载）=="
code_files | xargs wc -l 2>/dev/null | sort -rn | sed -n '2,13p'

echo
echo "== 依赖数量 =="
[ -e package.json ] && grep -c '":' package.json >/dev/null 2>&1 && {
  echo "  package.json 中 dependencies+devDependencies 条目: $(node -e 'const p=require("./package.json");console.log(Object.keys({...p.dependencies,...p.devDependencies}).length)' 2>/dev/null || echo '需人工统计')"
}
[ -e requirements.txt ] && echo "  requirements.txt 行数: $(wc -l < requirements.txt | tr -d ' ')"
[ -e go.mod ] && echo "  go.mod require 块: $(grep -c '^\s' go.mod | tr -d ' ') 行"
[ -e pom.xml ] && echo "  pom.xml <dependency> 数: $(grep -c '<dependency>' pom.xml | tr -d ' ')"
