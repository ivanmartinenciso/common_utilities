#!/usr/bin/env bash
set -euo pipefail

# ---------- OS detection ----------
OS="linux"
if [[ "${OSTYPE:-}" == "darwin"* ]]; then
  OS="mac"
elif [[ "${OSTYPE:-}" == "msys"* || "${OSTYPE:-}" == "cygwin"* ]]; then
  OS="git-bash"
elif grep -qi microsoft /proc/version 2>/dev/null; then
  OS="wsl"
fi

echo "Configuring Git Global Commands + Visual Interface (OS: $OS)"
echo

# ---------- Git global setup ----------
read -rp "Enter your name: " user_name
read -rp "Enter your email: " user_email

git config --global user.name "$user_name"
git config --global user.email "$user_email"

# Common aliases
git config --global alias.st status
git config --global alias.co checkout
git config --global alias.f 'fetch --prune'
git config --global alias.br 'branch -r'
git config --global alias.bl 'branch -l'
git config --global alias.ba 'branch --all'
git config --global alias.merged 'branch --merged'
git config --global alias.tree "log --graph --abbrev-commit --decorate --format=format:'%C(bold blue)%h%C(reset) - %C(bold green)(%ar)%C(reset) %C(white)%s%C(reset) %C(dim white)- %an%C(reset)%C(auto)%d%C(reset)' --all"

# ---------- Bash prompt ----------
git_configuration='
# Git configuration
force_color_prompt=yes
color_prompt=yes

parse_git_branch() {
  git branch 2>/dev/null | sed -e "/^[^*]/d" -e "s/* \(.*\)/(\1)/"
}

if [ "$color_prompt" = yes ]; then
  PS1="${debian_chroot:+(\$debian_chroot)}\[\033[01;32m\]\u@\h\[\033[00m\]:\[\033[01;34m\]\w\[\033[01;31m\]\$(parse_git_branch)\[\033[00m\]\$ "
else
  PS1="${debian_chroot:+(\$debian_chroot)}\u@\h:\w\$(parse_git_branch)\$ "
fi

unset color_prompt force_color_prompt

# Alias to check git status in all subdirectories
# This command scans all folders under the current directory that contain .git repositories.
# It prints a compact 'git status -s' output for each repo that has any changes.
alias gitcheck='\''for d in $(find . -name ".git" -type d 2>/dev/null); do (cd "${d%/.git}" && [ -n "$(git status -s)" ] && echo "=== $(pwd) ===" && git status -s && echo); done'\''

# Function to commit and push changes in all git repositories in subdirectories
gitpushall() {
  msg="$*"
  if [ -z "$msg" ]; then
    echo "❌ Please provide a commit message."
    echo "Usage: gitpushall \"Your commit message here\""
    return 1
  fi

  for d in */.git; do
    repo="${d%/.git}"
    cd "$repo" || continue

    if [ -n "$(git status --porcelain)" ]; then
      echo "🚀 Pushing changes in $repo..."
      git add -A
      git commit -am "$msg"
      git push
    else
      echo "✅ No changes in $repo"
    fi

    cd - >/dev/null || return
  done
}

# Function to fetch latest changes in all git repositories in subdirectories
gitfetchall() {
  for d in */.git; do
    repo="${d%/.git}"
    cd "$repo" || continue

    echo "📥 Fetching latest changes in $repo..."
    git fetch --prune

    cd - >/dev/null || return
  done
}

# Function to pull latest changes in all git repositories in subdirectories
gitpullall() {
  for d in */.git; do
    repo="${d%/.git}"
    cd "$repo" || continue

    echo "📥 Pulling latest changes in $repo..."
    git pull

    cd - >/dev/null || return
  done
}
'

rc_file="$HOME/.bashrc"
if ! grep -q "parse_git_branch()" "$rc_file" 2>/dev/null; then
  echo "$git_configuration" >> "$rc_file"
  echo "Appended Bash git prompt to $rc_file"
else
  echo "Bash git prompt already present in $rc_file — skipping."
fi

# ---------- PowerShell prompt ----------
if [[ "$OS" == "git-bash" || "$OS" == "wsl" ]]; then
  if command -v powershell.exe >/dev/null 2>&1; then
    echo "Configuring PowerShell git prompt…"
    powershell.exe -NoProfile -Command '
$p = $PROFILE.CurrentUserAllHosts
New-Item -ItemType Directory -Path (Split-Path -Parent $p) -Force | Out-Null
$exists = (Test-Path $p) -and ((Get-Content -Raw -ErrorAction SilentlyContinue $p) -match "function Get-GitBranch")
if (-not $exists) {
@"
# --- Git-enhanced prompt (no external modules) ---
function Get-GitBranch {
  try {
    $branch = git rev-parse --abbrev-ref HEAD 2>$null
    if ($LASTEXITCODE -ne 0 -or -not $branch) { return "" }
    return " ($branch)"
  } catch { return "" }
}
function prompt {
  $branch = Get-GitBranch
  $path = (Get-Location)
  $user = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
  $esc = [char]27
  "$esc[1;32m$user$esc[0m $esc[1;34m$path$esc[0m$esc[1;31m$branch$esc[0m`n> "
}
# ------------------------------------------------
"@ | Out-File -FilePath $p -Append -Encoding utf8
}
Write-Output ("PowerShell profile: " + $p + (if($exists){" (already configured)"}else{" (updated)"}))
' >/dev/null 2>&1 || true
    echo "PowerShell profile updated (or already configured)."
  else
    echo "powershell.exe not found on PATH — skipping PowerShell setup."
  fi
fi

# ---------- Show global config without pager ----------
echo
echo "DONE. Current Git global config:"
echo "--------------------------------"
GIT_PAGER= git config --global --list
echo
echo "Usage tip: try 'git tree' to see a pretty commit graph."
echo "You can also use 'gitcheck' to quickly see modified repos in subdirectories."
echo
echo "✔ Setup complete!"
exit 0
