#!/usr/bin/env bash

shopt -s expand_aliases

[[ -d /run/wrappers/bin ]] && [[ ":$PATH:" != *":/run/wrappers/bin:"* ]] && export PATH="/run/wrappers/bin:$PATH"
[[ ":$PATH:" != *":$HOME/.local/share/standin/bin:"* ]] && export PATH="$HOME/.local/share/standin/bin:$PATH"

# shellcheck source=/dev/null
. "$HOME/.dotfiles/machine-configuration/terminal/shell/bash/agent-tool-shell/command_duration.sh"

alias clebr='cd $HOME/.clebr'
alias bashrc='nvim ~/.bashrc'
alias b='btop'
alias ca='claude'
alias cl='claude'
alias cla='claude'
alias cal='claude'
alias clau='claude'
alias claud='claude'
alias lca='claude'
alias co='codex'
alias cod='codex'
alias cat='cat'
alias catt='bat'
alias cd.='cd ..'
alias cd..='cd ..'
alias code='codex'
alias disk='dust --limit-filesystem --depth 2'
alias disk-browse='dua interactive'
alias disks='duf'
alias dotfiles='cd ~/.dotfiles'
alias g='lazygit'
alias gc='nix-gc'
alias game-shift='sudo game-shift'
alias grep='grep --color=auto'
alias i='idea . > /dev/null 2>&1 & disown'
if [[ -t 0 ]]; then
	alias l='eza --classify'
	alias la='eza --all'
	alias al='eza --all'
	alias lc='eza --all --color=never'
	alias ll='eza --long --all --classify --git --icons'
	alias ls='eza --color=auto'
	alias lt='eza --tree --level=2 --icons'
fi
alias n='nvim'
alias o='opencode'
alias obsidian='obsidian >/dev/null 2>&1 & disown'
alias oo='cd $OBSIDIAN_HOME'
alias repo='cd $HOME/repo'
alias satc='cd $HOME/repo/satc'
alias source-shell='source ~/.bashrc'
alias todo='cd $HOME/vault'
alias vial='Vial'
alias workbench='cd $HOME/workbench || $EDITOR $HOME/workbench'
alias y='yazi'

PRIVATE_SHELL_ALIASES="$HOME/.dotfiles/private-configuration/shell/aliases.sh"
# shellcheck disable=SC1090
if [ -f "$PRIVATE_SHELL_ALIASES" ]; then
	. "$PRIVATE_SHELL_ALIASES"
fi
