#!/usr/bin/env sh
# Deploy global skills from ai.agent_skills to all agent global skill directories
# Supports Claude Code, Antigravity, Codex, and OpenCode.
set -e
cd "$(dirname "$0")"

ts=$(date +%Y%m%d_%H%M%S)

sync_file() {
    src_file="$1"
    dst_file="$2"
    mkdir -p "$(dirname "$dst_file")"

    if [ -f "$dst_file" ]; then
        if cmp -s "$src_file" "$dst_file"; then
            echo "[SKIP] $dst_file 已是最新"
        else
            cp "$dst_file" "$dst_file.$ts.bak"
            echo "[BACKUP] $dst_file.$ts.bak"
            cp "$src_file" "$dst_file"
            echo "[OK] $dst_file"
        fi
    else
        cp "$src_file" "$dst_file"
        echo "[OK] $dst_file"
    fi
}

deploy_skill() {
    skill_name="$1"
    target_dir="$2"
    src_dir="$(pwd)/global/$skill_name"
    src_file="$src_dir/SKILL.md"

    if [ ! -f "$src_file" ]; then
        echo "[ERROR] Source skill file not found: $src_file"
        exit 1
    fi

    sync_file "$src_file" "$target_dir/SKILL.md"

    if [ -f "$src_dir/LICENSE.txt" ]; then
        sync_file "$src_dir/LICENSE.txt" "$target_dir/LICENSE.txt"
    fi

    if [ -f "$src_dir/USAGE.md" ]; then
        sync_file "$src_dir/USAGE.md" "$target_dir/USAGE.md"
    fi

    if [ -f "$src_dir/.geminiignore" ]; then
        sync_file "$src_dir/.geminiignore" "$target_dir/.geminiignore"
    fi

    if [ -d "$src_dir/data" ]; then
        for f in "$src_dir/data/"*; do
            [ -f "$f" ] || continue
            sync_file "$f" "$target_dir/data/$(basename "$f")"
        done
    fi

    if [ -d "$src_dir/scripts" ]; then
        for f in "$src_dir/scripts/"*; do
            [ -f "$f" ] || continue
            case "$f" in
                *.pyc) continue ;;
            esac
            sync_file "$f" "$target_dir/scripts/$(basename "$f")"
        done
    fi

    if [ -d "$src_dir/references" ]; then
        for f in "$src_dir/references/"*; do
            [ -f "$f" ] || continue
            sync_file "$f" "$target_dir/references/$(basename "$f")"
        done
    fi

    if [ -d "$src_dir/themes" ]; then
        for f in "$src_dir/themes/"*; do
            [ -f "$f" ] || continue
            sync_file "$f" "$target_dir/themes/$(basename "$f")"
        done
    fi

    if [ -d "$src_dir/examples" ]; then
        for f in "$src_dir/examples/"*; do
            [ -f "$f" ] || continue
            case "$f" in
                *.pyc) continue ;;
            esac
            sync_file "$f" "$target_dir/examples/$(basename "$f")"
        done
    fi
}

is_controlled=0
force_all=0
if [ -f "$HOME/.gemini/GEMINI.md" ] && grep -q "^THIS MACHINE: controlled" "$HOME/.gemini/GEMINI.md" 2>/dev/null; then
    is_controlled=1
fi
for arg in "$1" "$2"; do
    case "$arg" in
        controlled|--controlled) is_controlled=1 ;;
        home|dev|general|sandbox) is_controlled=0 ;;
        all) is_controlled=0; force_all=1 ;;
        --all) force_all=1 ;;
    esac
done

has_claude=0
has_codex=0
if [ "$is_controlled" -eq 1 ]; then
    echo "[MODE] 管制機模式：僅部署至 Antigravity 與 OpenCode（略過 Claude Code、Codex 與 codex-imagegen-bridge）。"
elif [ "$force_all" -eq 1 ]; then
    has_claude=1
    has_codex=1
    echo "[MODE] 強制全裝模式：部署至四大 Agent（Claude Code、Antigravity、Codex、OpenCode）。"
else
    if command -v claude >/dev/null 2>&1 || [ -f "$HOME/.claude.json" ]; then
        has_claude=1
    fi
    if command -v codex >/dev/null 2>&1 || [ -f "$HOME/.codex/auth.json" ] || [ -f "$HOME/.codex/.desktop-created" ]; then
        has_codex=1
    fi
    echo "[MODE] 自動偵測模式：Antigravity=1 OpenCode=1 Claude=$has_claude Codex=$has_codex"
fi

trash_path() {
    target="$1"
    [ -e "$target" ] || return 0
    if [ "$(uname -s)" = "Darwin" ]; then
        trash_dir="$HOME/.Trash"
    else
        trash_dir="${XDG_DATA_HOME:-$HOME/.local/share}/Trash/files"
    fi
    mkdir -p "$trash_dir"
    base=$(basename "$target")
    dest="$trash_dir/${base}_$ts"
    mv "$target" "$dest"
    echo "[TRASH] 已移至回收筒：$target -> $dest"
}

global_count=0
for skill_dir in "$(pwd)/global"/*; do
    [ -d "$skill_dir" ] || continue
    [ -f "$skill_dir/SKILL.md" ] || continue
    global_count=$((global_count + 1))
    skill_name=$(basename "$skill_dir")
    if [ "$skill_name" = "codex-imagegen-bridge" ]; then
        if [ "$has_codex" -eq 1 ]; then
            deploy_skill "$skill_name" "$HOME/.gemini/config/skills/$skill_name"
            deploy_skill "$skill_name" "$HOME/.config/opencode/skills/$skill_name"
            [ "$has_claude" -eq 1 ] && deploy_skill "$skill_name" "$HOME/.claude/skills/$skill_name"
        else
            echo "[SKIP] codex-imagegen-bridge 已略過（未偵測到 Codex）。"
        fi
    else
        deploy_skill "$skill_name" "$HOME/.gemini/config/skills/$skill_name"
        deploy_skill "$skill_name" "$HOME/.config/opencode/skills/$skill_name"
        [ "$has_claude" -eq 1 ] && deploy_skill "$skill_name" "$HOME/.claude/skills/$skill_name"
        [ "$has_codex" -eq 1 ] && deploy_skill "$skill_name" "$HOME/.codex/skills/$skill_name"
    fi
done
if [ "$global_count" -eq 0 ]; then
    echo "[INFO] global/ 目前無全域技能，略過全域部署。"
elif [ "$is_controlled" -eq 0 ]; then
    [ "$has_claude" -eq 0 ] && echo "[SKIP] 未偵測到 Claude Code（若要強制安裝請加 --all）。"
    [ "$has_codex" -eq 0 ] && echo "[SKIP] 未偵測到 Codex（若要強制安裝請加 --all）。"
fi

# 將已降回 project/ 的舊全域副本移至回收筒
for skill_dir in "$(pwd)/project"/*; do
    [ -d "$skill_dir" ] || continue
    [ -f "$skill_dir/SKILL.md" ] || continue
    skill_name=$(basename "$skill_dir")
    trash_path "$HOME/.gemini/config/skills/$skill_name"
    trash_path "$HOME/.config/opencode/skills/$skill_name"
    trash_path "$HOME/.claude/skills/$skill_name"
    trash_path "$HOME/.codex/skills/$skill_name"
done

# 移除已下線的全域技能
for dep_dir in "$HOME/.claude/skills/frontend-design" "$HOME/.gemini/config/skills/frontend-design" "$HOME/.codex/skills/frontend-design" "$HOME/.config/opencode/skills/frontend-design"; do
    trash_path "$dep_dir"
done

echo ""
echo "[DONE] 全域技能部署完成。"
