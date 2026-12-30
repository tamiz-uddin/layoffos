if status is-interactive
    command -sq starship; and starship init fish | source
    command -sq zoxide; and zoxide init fish | source
    command -sq eza; and alias ls="eza --icons --group-directories-first"
    command -sq eza; and alias ll="eza -la --icons --group-directories-first"
    command -sq bat; and alias cat="bat --paging=never"
end
