if status is-interactive
    command -sq starship; and starship init fish | source
    command -sq zoxide; and zoxide init fish | source
    alias ls="eza --icons --group-directories-first"
    alias ll="eza -la --icons --group-directories-first"
    alias cat="bat --paging=never"
end
